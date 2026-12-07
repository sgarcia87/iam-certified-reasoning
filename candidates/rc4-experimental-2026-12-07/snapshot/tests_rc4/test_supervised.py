"""Run with the rc3 tree extracted from the frozen ZIP. Linux only."""
import argparse,copy,hashlib,itertools,json,os,random,signal,statistics,sys,time,threading,concurrent.futures
from pathlib import Path
sys.dont_write_bytecode=True
from supervisor import Supervisor,root_integrity,FROZEN_ZIP_SHA
from contract import record_ok,check_certificate,strict_loads,digest,canonical,SCOPE,VERSION
HERE=Path(__file__).resolve().parent
def emit(x): print(json.dumps(x,ensure_ascii=False),flush=True)
def request(A,b,p,n,claims,backend='python'):
    return {'module':'m01','operation':'linear_batch','problem':{'A':A,'b':b,'p':p,'n':n,'claims':claims,'backend':backend}}
def statuses(q):
    P=q['problem'];p=P['p'];n=P['n']
    models=[x for x in itertools.product(range(p),repeat=n) if all(sum(a*v for a,v in zip(row,x))%p==b%p for row,b in zip(P['A'],P['b']))]
    out=[]
    for c in P['claims']:
        truth=[sum(a*v for a,v in zip(c['c'],x))%p==c['value']%p for x in models]
        out.append('inconsistente' if not truth else 'valido' if all(truth) else 'falso' if not any(truth) else 'indeterminado')
    return out
def actual(r):
    assert r['status']=='verified',r
    return [c['status'] for c in r['result']['certificate']['certificates']]
def clock():return time.perf_counter_ns()
def canonical_digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def run_math(root):
    # All affine systems with two rows/two variables over F2 and F3,
    # including dependent/incompatible/zero systems; all affine targets.
    count=0; claims=0; categories={};type_rejections=0;example={}
    with Supervisor(root,max_requests=128) as s:
        for p in (2,3):
            C=[{'c':list(c),'value':v} for c in itertools.product(range(p),repeat=2) for v in range(p)]
            cases=0
            for values in itertools.product(range(p),repeat=6):
                q=request([list(values[:2]),list(values[2:4])],list(values[4:]),p,2,C)
                expect=statuses(q)
                for backend in ('python','numpy'):
                    q['problem']['backend']=backend
                    r=s.run(q,timeout=10)
                    assert actual(r)==expect,(q,r,expect)
                    assert record_ok(q,r)
                    assert s.verify_record(q,r,timeout=10)
                    cases+=1;claims+=len(C)
                    for i,k in enumerate(expect):
                        categories[k]=categories.get(k,0)+1
                        if k not in example:
                            sq=copy.deepcopy(q);sq['problem']['claims']=[C[i]]
                            sr=s.run(sq,timeout=10)
                            assert actual(sr)==[k]
                            example[k]=(sq,sr)
            emit({'exhaustive_field':p,'requests':cases,'claims_per_request':len(C)})
            count+=cases
        # Independently generated small high-bit-length systems; exact oracle
        # enumerates assignments, not RREF or IA_m's certificate logic.
        rng=random.Random(921071)
        for i in range(120):
            p=rng.choice([2,3,5,7]);n=rng.choice([1,2,3]);m=rng.randrange(5)
            val=lambda:rng.choice([rng.randrange(-20,21),(1<<rng.randrange(54,128))+rng.randrange(-10,11),-(1<<100)+rng.randrange(5)])
            q=request([[val() for _ in range(n)] for _ in range(m)],[val() for _ in range(m)],p,n,[{'c':[val() for _ in range(n)],'value':val()} for _ in range(8)],rng.choice(['python','numpy']))
            r=s.run(q,timeout=10)
            assert actual(r)==statuses(q)
            assert s.verify_record(q,r,timeout=10)
        # Regression attack: old checker accepts; strict independent gate rejects.
        sys.path.insert(0,str(root/'core/modules/m01'))
        import linear_batch
        att=json.loads((HERE/'attack.json').read_text())
        q,cert=att['request'],att['certificate']
        assert linear_batch.verify(q['problem'],cert) is True
        bad={'version':VERSION,'request_hash':digest(q),'status':'verified','result':{'certificate':cert,'verified':True,'scope':SCOPE}}
        assert not check_certificate(q,cert) and not s.verify_record(q,bad)
        assert actual(s.run(q))==['indeterminado']
        # Mutate each integer leaf, across all four statuses, to values with
        # a non-integer type. Even exact-value float or bool must be rejected.
        def paths(o,at=()):
            if type(o)is int:yield at
            elif type(o)is list:
                for i,x in enumerate(o):yield from paths(x,at+(i,))
            elif type(o)is dict:
                for k,v in o.items():yield from paths(v,at+(k,))
        for k,(q,r) in example.items():
            for at in paths(r['result']['certificate']):
                for kind in (float,bool,str):
                    m=copy.deepcopy(r);x=m['result']['certificate']
                    for key in at[:-1]:x=x[key]
                    x[at[-1]]=kind(x[at[-1]])
                    assert not s.verify_record(q,m),(k,at,kind)
                    type_rejections+=1
            m=copy.deepcopy(r);m['request_hash']='0'*64
            assert not s.verify_record(q,m);type_rejections+=1
            m=copy.deepcopy(r);m['result']['certificate']['certificates'].pop()
            assert not s.verify_record(q,m);type_rejections+=1
        for raw in ('{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}'):
            try:strict_loads(raw)
            except ValueError:type_rejections+=1
            else:raise AssertionError(raw)
        q,r=example['valido']
        for field,v in [('p',True),('p',4),('n',1.0),('backend','invalid')]:
            bad=copy.deepcopy(q);bad['problem'][field]=v
            assert s.run(bad)['status']=='abstain';type_rejections+=1
        assert s.verify_record(q,r)
        st=s.stats()
    emit({'math':{'exhaustive_requests':count,'exhaustive_claims':claims,'categories':categories,'large_integer_requests':120,'large_integer_claims':960,'typed_mutations_and_invalid_inputs':type_rejections,'historical_attack_original_accepts':True,'strict_gate_rejects':True,'stats_before_close':st}})
def run_transport(root):
    q=request([[1,1]],[0],2,2,[{'c':[1,0],'value':0}])
    with Supervisor(root,max_requests=128) as s:
        good=s.run(q,timeout=10);assert s.verify_record(q,good)
        pid=s.slots['python','produce'].pid
        # Stop real producer, then force deadline; next run must use fresh PID.
        os.kill(pid,signal.SIGSTOP)
        t=time.monotonic();r=s.run(q,timeout=.25);dt=time.monotonic()-t
        assert r['status']=='abstain' and r['result']['reason']=='timeout' and dt<3
        assert s.slots['python','produce'].pid is None
        assert s.run(q,timeout=10)==good
        emit({'transport':'producer_timeout_recovery','seconds':dt})
        # Same for verifier.
        pid=s.slots['python','verify'].pid;os.kill(pid,signal.SIGSTOP)
        t=time.monotonic();r=s.run(q,timeout=.25);dt=time.monotonic()-t
        assert r['status']=='abstain' and r['result']['reason']=='timeout' and dt<3
        assert s.run(q,timeout=10)==good
        emit({'transport':'verifier_timeout_recovery','seconds':dt})
        # Cancellation in flight, plus independent cancellation while queued.
        slot=s.slots['python','produce'];pid=slot.pid;os.kill(pid,signal.SIGSTOP)
        event=threading.Event()
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            f=ex.submit(s.run,q,5,event)
            end=time.monotonic()+2
            while not slot.lock.locked() and time.monotonic()<end:time.sleep(.005)
            assert slot.lock.locked()
            queued=threading.Event();queued.set()
            rr=ex.submit(s.run,q,2,queued).result(timeout=3)
            assert rr['status']=='abstain' and rr['result']['reason']=='cancelled'
            assert slot.pid==pid and not f.done()
            event.set();r=f.result(timeout=3)
            assert r['status']=='abstain' and r['result']['reason']=='cancelled'
        assert s.run(q,timeout=10)==good
        emit({'transport':'active_and_queued_cancellation_recovery'})
        # Check actual child resource limits (Linux procfs).
        pid=s.slots['python','produce'].pid
        limits=Path(f'/proc/{pid}/limits').read_text()
        assert '1073741824' in limits
        emit({'transport':'actual_child_limits','limits':limits})
        # Kill child between requests; recover without reusing stale state.
        os.kill(pid,signal.SIGKILL)
        s.slots['python','produce'].p.wait(timeout=2)
        assert s.run(q,timeout=10)==good
        emit({'transport':'unexpected_child_exit_recovery'})
        # Simultaneous requests with varying primes, contradictory rows,
        # empty systems, both backends. Compare with exact enumeration.
        rng=random.Random(1073);qs=[]
        for i in range(96):
            p=rng.choice([2,3,5,7]);n=3;m=rng.randrange(5)
            qs.append(request([[rng.randrange(p) for _ in range(n)] for _ in range(m)],[rng.randrange(p) for _ in range(m)],p,n,[{'c':[rng.randrange(p) for _ in range(n)],'value':rng.randrange(p)} for _ in range(6)],['python','numpy'][i%2]))
        def one(q):
            r=s.run(q,timeout=30)
            return actual(r)==statuses(q) and s.verify_record(q,r,timeout=30)
        with concurrent.futures.ThreadPoolExecutor(8) as ex:
            assert all(ex.map(one,qs))
        emit({'transport':'concurrent_interleaved','requests':len(qs),'threads':8,'claims':576})
        # Check process tree retirement at close.
        children=[v['pid'] for v in s.stats().values() if v['pid']]
    assert all(not Path(f'/proc/{pid}').exists() for pid in children)
    emit({'transport':'close_reaps_children','count':len(children)})
    with Supervisor(root,max_requests=2) as s:
        for _ in range(7):assert actual(s.run(q,timeout=10))==['indeterminado']
        assert s.stats()['python/produce']['starts']==4
        assert s.stats()['python/produce']['retirements']==3
        emit({'transport':'lifetime_recycling','stats':s.stats()})
    class FaultSupervisor(Supervisor):
        def __init__(self,*a,mode,**kw):
            super().__init__(*a,**kw);self.mode=mode
        def command(self,b,r):
            if self.mode and r=='produce':
                return [sys.executable,'-I','-u',str(HERE/'fault_child.py'),b,r,self.mode,str(self.memory_bytes)]
            return super().command(b,r)
    for mode in ('malformed','wrong_id','oversize','eof','memory','cpu','hang'):
        with FaultSupervisor(root,mode=mode,memory_bytes=512*1024**2) as s:
            t=time.monotonic();r=s.run(q,timeout=3);dt=time.monotonic()-t
            assert r['status']=='abstain',(mode,r)
            assert s.slots['python','produce'].pid is None
            s.mode=None
            assert actual(s.run(q,timeout=10))==['indeterminado']
            emit({'transport':'injected_'+mode,'seconds':dt,'reason':r['result']['reason'],'recovered':True})
def run_bench(root):
    bank=json.loads((HERE/'bank_historical.json').read_text())
    hashes={}
    for l in (HERE/'baseline_dot.jsonl').read_text().splitlines():
        r=json.loads(l)
        if 'd'in r:
            key=r['d'],r['case']
            assert hashes.setdefault(key,r['rc3']['certificate'])==r['rc3']['certificate']==r['v022']['certificate']
    rows=[];rng=random.Random(1192)
    jobs=[(d,j,p,b) for d,j,p in bank for b in ('python','numpy')];rng.shuffle(jobs)
    with Supervisor(root,max_requests=256) as warm,Supervisor(root,max_requests=1) as isolated:
        # Warm each role/backend; matched hardened control, not historical CLI.
        for b in ('python','numpy'):
            q={'module':'m01','operation':'linear_batch','problem':dict(bank[0][2],backend=b)}
            assert warm.verify_record(q,warm.run(q,timeout=10),timeout=10)
        for d,j,p,b in jobs:
            q={'module':'m01','operation':'linear_batch','problem':dict(p,backend=b)}
            row={'d':d,'case':j,'backend':b}
            order=[('warm',warm),('isolated',isolated)];rng.shuffle(order);records={}
            for name,s in order:
                t=clock();rec=s.run(q,timeout=15);t1=clock()
                assert actual(rec)
                assert s.verify_record(q,rec,timeout=15);t2=clock()
                assert canonical_digest(rec['result']['certificate'])==hashes[d,j]
                records[name]=rec
                row[name]={'run_ns':t1-t,'recheck_ns':t2-t1,'total_ns':t2-t}
            assert records['warm']==records['isolated']
            row['certificate_hash']=hashes[d,j]
            emit({'benchmark_row':row});rows.append(row)
    summary=[]
    for d in (16,32,64):
        for b in ('python','numpy'):
            group=[r for r in rows if r['d']==d and r['backend']==b]
            summary.append({'d':d,'backend':b,'cases':len(group),'warm_ms':statistics.median(r['warm']['total_ns'] for r in group)/1e6,'isolated_ms':statistics.median(r['isolated']['total_ns'] for r in group)/1e6,'paired_speedup':statistics.median(r['isolated']['total_ns']/r['warm']['total_ns'] for r in group)})
    emit({'benchmark':{'pairs':len(rows),'distinct_claims':36*32,'summary':summary}})
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('root',type=Path);a.add_argument('mode',choices=['math','transport','bench']);args=a.parse_args()
    root=root_integrity(args.root)
    emit({'environment':{'python':sys.version,'platform':sys.platform,'mode':args.mode}})
    {'math':run_math,'transport':run_transport,'bench':run_bench}[args.mode](root)
    root_integrity(root)
    emit({'complete':args.mode,'manifest_ok':True})
