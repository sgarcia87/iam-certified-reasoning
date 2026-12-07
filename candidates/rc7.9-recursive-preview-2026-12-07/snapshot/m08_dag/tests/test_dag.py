"""Independent trial-division controls, graph attacks and supervised interface tests."""
import copy,math,sys,tempfile,subprocess,time,json,hashlib,random,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from dag import *
from import_bundle import Builder,subset,merge,extend,write
EXE=ROOT/'build/gmp_dag';CLI=ROOT/'iam_m08_dag.py'
def isprime(n):return n>=2 and all(n%d for d in range(2,math.isqrt(n)+1))
def factor(n):
    z=[]
    for p in range(2,math.isqrt(n)+2):
        if n%p==0:
            e=0
            while n%p==0:n//=p;e+=1
            z.append((p,e))
        if n==1:break
    if n>1:z.append((n,1))
    return z
b=Builder();roots={}
def prove(n):
    if n in roots:return roots[n]
    if n==2:h=b.add({'kind':'prime2','n':'2'})
    else:
        f=[]
        for q,e in factor(n-1):
            a=next((a for a in range(2,n) if pow(a,n-1,n)==1 and math.gcd(pow(a,(n-1)//q,n)-1,n)==1),2)
            f.append({'prime':prove(q),'e':e,'a':str(a)})
        h=b.add({'kind':'pocklington','n':str(n),'factors':f})
    roots[n]=h;return h
def one(n):
    h=prove(n);b.claims=[{'kind':'prime','prime':h}];return subset(b.bundle(),[0])
def check(bundle):return verify(bundle,EXE,1,time.monotonic()+15)
# Every prime through 701 checked in a single batch (<=128 claims).
primes=[n for n in range(2,702) if isprime(n)]
for n in primes:prove(n)
b.claims=[{'kind':'prime','prime':roots[n]} for n in primes];B=b.bundle();r=check(B);assert r['status']=='valid';assert len(r['claims'])==len(primes);write(ROOT/'examples/small_batch.json',B)
# Deliberately give composite odd n a complete factorization of n-1, with genuine proofs of all factor primes.
comps=0
for n in range(9,502,2):
    if isprime(n):continue
    C=one(n)
    try:check(C)
    except Invalid:comps+=1
    else:raise AssertionError(('accepted composite',n))
# Complete next/largest/interval claims for small known values.
# 29 is next after 23 and largest strictly below 31; 24..28 have divisors.
A=one(29);root=A['claims'][0]['prime'];G=Builder();G.nodes=dict(A['nodes']);g=G.gap(24,29,[['divisor',next(d for d in range(2,n) if n%d==0)] for n in range(24,29)]);t=G.gap(30,31,[['divisor',2]]);G.claims=[{'kind':'prime','prime':root},{'kind':'next_prime','prime':root,'start':'23','gap':g},{'kind':'largest_below','prime':root,'bound':'31','gap':t},{'kind':'no_primes','gap':g}];A=G.bundle();check(A)
assert check(subset(A,[1],prime_only=True))['stats']['gap_nodes']==0
assert check(subset(A,[1],interval_only=True))['stats']['prime_nodes']==0
M=merge([subset(A,[0,1]),subset(A,[1,2,3])]);assert M==A;check(M)
D=subset(A,[1]);old=sha(A);D['nodes'][D['claims'][0]['gap']]['witnesses'].pop();assert sha(A)==old
# Add another proof using the existing node, then verify the entire graph afresh.
q=29;n=2*q+1;a=next(a for a in range(2,n) if pow(a,n-1,n)==1 and math.gcd(pow(a,2,n)-1,n)==1)
E=extend(A,root,{'n':str(n),'q':str(q),'a':str(a)});check(E)
# Attacks are rehashed where applicable so that hash checking is not the only barrier.
# use simple direct root edits for attacks on leaf-rooted proof, propagate gap hashes by direct replacement.
def root_edit(bundle,fn):
    C=copy.deepcopy(bundle);h=C['claims'][0]['prime'];node=C['nodes'].pop(h);fn(node);hh=sha(node);C['nodes'][hh]=node;C['claims'][0]['prime']=hh;return C
def gap_edit(bundle,fn):
    C=copy.deepcopy(bundle);h=C['claims'][0]['gap'];node=C['nodes'].pop(h);fn(node);hh=sha(node);C['nodes'][hh]=node;C['claims'][0]['gap']=hh;return C
attacks=[]
P=one(31);bad=copy.deepcopy(P);bad['nodes'][bad['claims'][0]['prime']]['n']='33';attacks.append(('hash mismatch',bad));
attacks += [('false root',root_edit(P,lambda n:n.update(n='33'))),('wrong factor witness',root_edit(P,lambda n:n['factors'][0].update(a='1'))),('boolean exponent',root_edit(P,lambda n:n['factors'][0].update(e=True))),('duplicate factor',root_edit(P,lambda n:n['factors'].append(copy.deepcopy(n['factors'][0])))),('unknown dependency',root_edit(P,lambda n:n['factors'][0].update(prime='0'*64))),('insufficient factors',root_edit(P,lambda n:n.update(factors=n['factors'][:1])))]
# A structurally legal but false exact witness, not merely a bounds error.
rootnode=P['nodes'][P['claims'][0]['prime']];q0=int(P['nodes'][rootnode['factors'][0]['prime']]['n']);a0=next(a for a in range(2,31) if not (pow(a,30,31)==1 and math.gcd(pow(a,30//q0,31)-1,31)==1));attacks.append(('arithmetically false witness',root_edit(P,lambda n:n['factors'][0].update(a=str(a0)))))
N=subset(A,[1]);attacks.extend([('gap missing row',gap_edit(N,lambda n:n['witnesses'].pop())),('gap false divisor',gap_edit(N,lambda n:n['witnesses'].__setitem__(0,['divisor','5']))),('gap shifted',gap_edit(N,lambda n:n.update(lo='25',hi='30'))),('gap float',gap_edit(N,lambda n:n['witnesses'].__setitem__(0,['divisor',2.0])))])
bad=copy.deepcopy(N);bad['claims'][0]['start']='22';attacks.append(('wrong start',bad));bad=copy.deepcopy(N);bad['claims'][0].pop('gap');attacks.append(('missing gap reference',bad));bad=copy.deepcopy(N);bad['claims'][0]['kind']='largest_below';attacks.append(('scope substitution',bad));bad=copy.deepcopy(P);unused={'kind':'gap','lo':'0','hi':'0','witnesses':[]};bad['nodes'][sha(unused)]=unused;attacks.append(('unused node',bad));bad=root_edit(P,lambda n:n.update(n=str(1<<MAX_BITS)));attacks.append(('bit cap',bad));bad=copy.deepcopy(P);bad['format']='v0';attacks.append(('format',bad));bad=copy.deepcopy(P);bad['claims'][0]['prime']='0'*64;attacks.append(('wrong root',bad));bad=copy.deepcopy(P);bad['nodes'].pop(next(h for h,n in bad['nodes'].items() if n['kind']=='prime2'));attacks.append(('missing terminal',bad))
passed=[]
for name,C in attacks:
    try:check(C)
    except Invalid as e:passed.append({'name':name,'reason':str(e)})
    else:raise AssertionError(('attack accepted',name))
# CLI statuses and identifiers, raw JSON errors, timeout and missing native backend.
with tempfile.TemporaryDirectory() as td:
    f=Path(td)/'b.json';tests=[]
    def run(name,raw,code,**kw):
        f.write_bytes(raw);cmd=[sys.executable,'-B',str(CLI),str(f),'--timeout',str(kw.get('timeout',10))];x=subprocess.run(cmd,capture_output=True,text=True,timeout=15);d=json.loads(x.stdout);assert x.returncode==code,(name,x.returncode,x.stdout,x.stderr);assert d['input_sha256']==hashlib.sha256(raw).hexdigest();tests.append({'name':name,'exit':x.returncode,'status':d['status'],'reason':d['reason']});return d
    raw=canonical(P);d=run('valid',raw,0);assert d['bundle_hash']==sha(P)
    bad=canonical(attacks[-1][1]);d=run('invalid',bad,1);assert d['bundle_hash']==sha(attacks[-1][1])
    run('duplicate JSON key',b'{"format":"a","format":"b"}',1)
    run('float JSON',b'{"x":0.5}',1)
    run('timeout',raw,3,timeout=0.0001)
    # Temporarily move trusted binary in isolated copy used for this test only.
    import shutil
    isolated=Path(td)/'isolated';shutil.copytree(ROOT/'src',isolated/'src');shutil.copy(CLI,isolated/CLI.name)
    f.write_bytes(raw);x=subprocess.run([sys.executable,'-B',str(isolated/CLI.name),str(f)],capture_output=True,text=True,timeout=15);d=json.loads(x.stdout);assert x.returncode==3 and d['status']=='inconclusive';tests.append({'name':'missing native binary','exit':x.returncode,'status':d['status'],'reason':d['reason']})
    x=subprocess.run([sys.executable,'-B',str(CLI),str(f),'--list'],capture_output=True,text=True);assert x.returncode==2 and not x.stdout;tests.append({'name':'list with input','exit':2})
    run('recovery after interruption',raw,0)
print(json.dumps({'primes_through_701':len(primes),'odd_composites_through_501_rejected':comps,'small_batch_local_checks':r['stats']['local_checks'],'separation_merge_extend_controls':6,'attacks':passed,'cli':tests},indent=2))
