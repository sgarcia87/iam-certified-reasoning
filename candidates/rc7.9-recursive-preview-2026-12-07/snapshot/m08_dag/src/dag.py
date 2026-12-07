"""Content-addressed exact prime proof DAG. All nodes are checked afresh per batch.
No primality oracle, no persisted trust, no generation in the verifier.
"""
import hashlib,json,math,re,sys,time,subprocess,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
if hasattr(sys,'set_int_max_str_digits'): sys.set_int_max_str_digits(6000)
VERSION='iamath-prime-dag-v1'
MAX_BITS=16384
MAX_BYTES=16_000_000
MAX_NODES=4096
MAX_CLAIMS=128
MAX_GAPS=50000
MAX_EDGES=20000
ID=re.compile(r'[0-9a-f]{64}\Z')
NAT=re.compile(r'(0|[1-9][0-9]*)\Z',re.ASCII)
class Invalid(ValueError): pass
class Unavailable(RuntimeError): pass
def require(ok,msg):
    if not ok: raise Invalid(msg)
def fields(x,k): require(type(x) is dict and set(x)==set(k.split()),'schema: '+k)
def canonical(o): return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def sha(o): return hashlib.sha256(canonical(o)).hexdigest()
def read_bytes(raw):
    require(len(raw)<=MAX_BYTES,'bundle byte limit')
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,'duplicate key');d[k]=v
        return d
    def bad(_): raise Invalid('noninteger JSON token')
    return json.loads(raw,object_pairs_hook=pairs,parse_float=bad,parse_constant=bad)
def read(p):
    with open(p,'rb') as f:return read_bytes(f.read(MAX_BYTES+1))
def nat(v,bound=False,bits=MAX_BITS):
    require(type(v) is str and 0<len(v)<=4933 and NAT.fullmatch(v) is not None,'natural syntax')
    n=int(v)
    require(n.bit_length()<=bits or (bound and n==1<<bits),'bit cap');return n
def ident(x): require(type(x) is str and ID.fullmatch(x) is not None,'invalid node hash');return x

def structural(bundle):
    fields(bundle,'format nodes claims');require(bundle['format']==VERSION,'format')
    nodes=bundle['nodes'];claims=bundle['claims']
    require(type(nodes) is dict and 0<len(nodes)<=MAX_NODES,'node limit')
    require(type(claims) is list and 0<len(claims)<=MAX_CLAIMS,'claim limit')
    nums={};kinds={};deps={};gaps={};work={'curve':[],'pock_factor':[],'gap':[]};edges=0;gapcount=0
    # Hashes bind contents, not validity. Every node is parsed and later checked.
    for key,v in nodes.items():
        ident(key);require(type(v) is dict and sha(v)==key,'node hash mismatch');kind=v.get('kind');require(type(kind) is str,'node kind');kinds[key]=kind
        if kind in ('prime2','pocklington','elliptic'): nums[key]=nat(v.get('n'))
        elif kind=='gap':
            fields(v,'kind lo hi witnesses');lo,hi=nat(v['lo'],True),nat(v['hi'],True)
            ws=v['witnesses'];require(0<=lo<=hi and hi-lo<=MAX_GAPS and type(ws) is list and len(ws)==hi-lo,'gap coverage')
            gapcount+=len(ws);require(gapcount<=MAX_GAPS,'total gap limit');gaps[key]=(lo,hi)
        else: raise Invalid('unknown node kind')
    def ref(h):
        ident(h);require(h in nums,'missing or nonprime dependency');return nums[h]
    for key,v in nodes.items():
        kind=kinds[key];d=[]
        if kind=='prime2':
            fields(v,'kind n');require(nums[key]==2,'terminal 2')
        elif kind=='pocklington':
            fields(v,'kind n factors');n=nums[key];f=v['factors'];require(n>2 and n%2==1 and type(f) is list and 0<len(f)<=2048,'Pocklington schema')
            F=1;seen=set()
            for w in f:
                fields(w,'prime e a');h=w['prime'];q=ref(h);e=w['e'];a=nat(w['a'])
                require(1<q<n and q not in seen and type(e) is int and 0<e<=MAX_BITS and e*(q.bit_length()-1)<=MAX_BITS and 1<a<n,'Pocklington factor contract')
                seen.add(q);d.append(h);F*=q**e;require(F<n and (n-1)%F==0,'Pocklington factorization');work['pock_factor'].append((key,[n,q,a]))
            require(F*F>n,'Pocklington insufficient known factors')
        elif kind=='elliptic':
            fields(v,'kind n q s a x y');n=nums[key];q=ref(v['q']);s,a,x,y=(nat(v[k]) for k in ('s','a','x','y'))
            require(n>2 and n%2==1 and 1<q<n and (q-1)**2>4*n and s>0 and all(0<=z<n for z in (a,x,y)),'elliptic bounds');d.append(v['q']);work['curve'].append((key,[n,q,s,a,x,y]))
        else:
            lo,hi=gaps[key]
            for i,w in enumerate(v['witnesses'],lo):
                require(type(w) is list and len(w)==2 and type(w[0]) is str and w[0] in ('divisor','MR','neither'),'gap witness contract')
                a=nat(w[1]);work['gap'].append((key,[i,w[0],a]))
        deps[key]=d;edges+=len(d);require(edges<=MAX_EDGES,'edge limit')
    # Strictly decreasing prime dependencies exclude cycles. An iterative closure avoids stack growth.
    def closure(roots):
        seen=set();todo=list(roots)
        while todo:
            h=todo.pop()
            if h in seen:continue
            seen.add(h);todo.extend(deps[h])
        return seen
    used=set();occurrences=0;claim_results=[]
    for c in claims:
        require(type(c) is dict,'claim schema');k=c.get('kind');roots=[];out={'kind':k,'claim_hash':sha(c)}
        if k in ('prime','next_prime','largest_below'):
            fields(c,{'prime':'kind prime','next_prime':'kind prime start gap','largest_below':'kind prime bound gap'}[k]);p=ref(c['prime']);roots.append(c['prime']);out.update(prime_node=c['prime'],bits=p.bit_length(),digits=len(str(p)))
            if k!='prime':
                h=ident(c['gap']);require(h in gaps,'missing gap dependency');roots.append(h);lo,hi=gaps[h]
                if k=='next_prime':s=nat(c['start']);require(s<p and (lo,hi)==(s+1,p),'next-prime interval mismatch')
                else:b=nat(c['bound'],True);require(p<b and (lo,hi)==(p+1,b),'largest-prime interval mismatch')
                out.update(gap_node=h,excluded=hi-lo)
        elif k=='no_primes':
            fields(c,'kind gap');h=ident(c['gap']);require(h in gaps,'missing gap dependency');roots.append(h);out.update(gap_node=h,excluded=gaps[h][1]-gaps[h][0])
        else:raise Invalid('unknown claim kind')
        z=closure(roots);used.update(z);occurrences+=len(z);claim_results.append(out)
    require(used==set(nodes),'unreferenced node(s)')
    return work,claim_results,{'unique_nodes':len(nodes),'prime_nodes':len(nums),'gap_nodes':len(gaps),'dependency_edges':edges,'nodes_if_claims_separate':occurrences,'reused_node_visits':occurrences-len(nodes),'local_checks':{k:len(v) for k,v in work.items()}}

def chunks(work,workers):
    # Equal-sized obligations can differ by orders of magnitude. Greedy balance by bit cost.
    out=[]
    for mode,rows in work.items():
        if not rows:continue
        k=min(workers,len(rows));bins=[[] for _ in range(k)];load=[0]*k
        def weight(row):
            n=row[1][0];b=max(1,n.bit_length())
            if mode=='gap' and row[1][1]!='MR':return max(1,b)
            return b**3
        for row in sorted(rows,key=weight,reverse=True):
            j=min(range(k),key=lambda j:load[j]);bins[j].append(row);load[j]+=weight(row)
        out.extend((mode,rows) for rows in bins if rows)
    return out

def native(exe,mode,rows,deadline):
    payload=mode+' '+str(len(rows))+'\n'+'\n'.join(' '.join(map(str,row)) for _,row in rows)+'\n'
    require(len(payload)<=32_000_000,'native wire limit')
    t=time.monotonic();left=deadline-t
    if left<=0:raise Unavailable('timeout')
    p=subprocess.run([str(exe)],input=payload,text=True,capture_output=True,timeout=left)
    if p.returncode==1:raise Invalid(f'{mode}: '+p.stderr.strip()[:160])
    if p.returncode!=0 or p.stdout.strip()!=f'{len(rows)} checked':raise Unavailable(f'{mode}: native unavailable or unexpected output ({p.returncode})')
    return {'mode':mode,'rows':len(rows),'seconds':round(time.monotonic()-t,6)}

def verify(bundle,exe,workers,deadline):
    t=time.monotonic();work,claims,stats=structural(bundle);prep=time.monotonic()-t
    if time.monotonic()>=deadline:raise Unavailable('timeout')
    exe=Path(exe).resolve()
    if not exe.is_file() or not os.access(exe,os.X_OK):raise Unavailable('native verifier not built')
    tasks=chunks(work,workers);t2=time.monotonic()
    # Local arithmetic may execute in parallel even before dependency checks finish:
    # no result is accepted unless every local obligation and the entire graph pass.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        fs=[pool.submit(native,exe,m,rows,deadline) for m,rows in tasks];done=[f.result() for f in fs]
    if time.monotonic()>=deadline:raise Unavailable('timeout')
    stats.update(workers=workers,native_calls=len(tasks),structure_s=round(prep,6),arithmetic_wall_s=round(time.monotonic()-t2,6),arithmetic_task_s=round(sum(x['seconds'] for x in done),6),tasks=done,verify_s=round(time.monotonic()-t,6))
    return {'status':'valid','reason':'all reachable local obligations and dependency bindings checked','bundle_hash':sha(bundle),'claims':claims,'stats':stats}
