"""Combined experimental gateway regression. Run one suite per invocation."""
import copy,json,sys,time,os,signal,threading,concurrent.futures,hashlib,random,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent));sys.path.insert(0,str(HERE.parent/"experimental"))
sys.dont_write_bytecode=True
from iam_rc4 import Gateway,VERSION,DEFAULT_RC3,canonical,digest,prepare_request,input_loads
from supervisor import root_integrity
from contract import VERSION as OLD,SCOPE
from independent_m09 import reference,verify,map_check
from test_supervised import request,statuses
def emit(o):print(json.dumps(o,sort_keys=True,separators=(",",":")),flush=True)
def cert(r):
    return r["result"]["proof"]["result"]["certificate"] if r["result"]["family"]=="m01" else r["result"]["proof"]["certificate"]
def answer(r):
    if r["status"]!="certificate_checked":return ["abstain",None]
    c=cert(r)
    if r["result"]["family"]=="m01":return [x["status"] for x in c["certificates"]]
    return [c["status"],[c["lo"],c["hi"]] if "lo" in c else None]
def check_case(g,q,expected,label,mutate=True):
    t=time.perf_counter_ns();r=g.run(q,timeout=15);t1=time.perf_counter_ns();ans=answer(r)
    ok=r["status"]=="certificate_checked"
    if ok:
        assert ans==expected,(label,ans,expected)
        before=g.stats();assert g.verify_record(q,r,15),(label,"recheck")
        after=g.stats()
        for k in before:
            if k.endswith("/produce"):assert before[k]==after[k],(label,"producer called in verify")
    t2=time.perf_counter_ns()
    mutations=0
    if ok and mutate:
        for i in range(3):
            bad=copy.deepcopy(r)
            if i==0:bad["request_hash"]="0"*64
            elif q["module"]=="m01":
                c=cert(bad)["certificates"][0]
                if i==1:
                    key="lambda_" if "lambda_" in c else "true_model";c[key]=[False]+c[key][1:] if c[key] else [False]
                else:c["status"]="invalid"
            elif i==1:
                c=cert(bad);sub=c["certificate"] if c["status"]=="infeasible" else c["minimum"];sub["digest"]="0"*64
            else:
                c=cert(bad);sub=c["certificate"] if c["status"]=="infeasible" else c["minimum"];sub["dual"][0]=1.0
            assert not g.verify_record(q,bad,15),(label,"mutation",i)
            mutations+=1
    return {"label":label,"request":q,"expected":expected,"actual":ans,"record":r,"verified":ok,"mutations":mutations,"run_ns":t1-t,"verify_ns":t2-t1}
def bank(name):
    with Gateway(mode="persistent") as g:
        for i,x in enumerate(map(json.loads,(HERE/name).read_text().splitlines())):
            q={"module":"m09","operation":"bounds_exact","problem":x["problem"]}
            expect=x["reference"]
            # Earlier references are preserved, not re-labelled as fresh cases.
            row=check_case(g,q,expect,[name,i])
            emit(row)
        emit({"complete":name,"stats":g.stats()})
def history(backend,mode):
    with Gateway(mode=mode) as g:
        for d,j,p in json.loads((HERE/"bank_historical.json").read_text()):
            q={"module":"m01","operation":"linear_batch","problem":dict(p,backend=backend)}
            r=g.run(q,15);assert r["status"]=="certificate_checked",(d,j,r)
            assert g.verify_record(q,r,15)
            emit({"historical":[d,j,backend,mode],"request":q,"record":r,"hash":digest(cert(r))})
        emit({"complete":"history","mode":mode,"backend":backend})
def mixed():
    rows=list(map(json.loads,(HERE/"holdout_96.jsonl").read_text().splitlines()))
    random.Random(72).shuffle(rows)
    with Gateway(mode="persistent",max_requests=64) as g:
        # Other requests can legitimately change producer counters while a
        # verification is in progress, so use direct check here.
        def one(x):
            q=x["request"];t=time.perf_counter_ns();r=g.run(q,30);ans=answer(r)
            ok=r["status"]=="certificate_checked"
            if ok:assert ans==x["expected"] and g.verify_record(q,r,30),(x,r)
            return {"label":x["id"],"family":x["family"],"request":q,"expected":x["expected"],"actual":ans,"record":r,"verified":ok,"elapsed_ns":time.perf_counter_ns()-t}
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            for x in pool.map(one,rows):emit(x)
        emit({"complete":"mixed","stats":g.stats()})
def attacks():
    att=json.loads((HERE/"attack.json").read_text());q=att["request"]
    p={"module":"m09","operation":"bounds_exact","problem":{"semantics":"exact","target":[0,1],"equalities":[{"row":[0,1],"value":"3/8"}],"intervals":[]}}
    num={"module":"m09","operation":"bounds_exact","problem":json.loads((HERE/"banco_dimensiones_4_6_8.jsonl").read_text().splitlines()[0])["problem"]}
    with Gateway(mode="persistent") as g:
        a=g.run(q,10);assert answer(a)==["indeterminado"]
        forged=copy.deepcopy(a);forged["result"]["proof"]["result"]["certificate"]=att["certificate"]
        assert not g.verify_record(q,forged);emit({"attack":"original float falsification","pass":True})
        single={"module":"m01","operation":"linear","problem":{"A":q["problem"]["A"],"b":[0],"p":2,"c":[1,0],"value":0}}
        rr=g.run(single,10);assert answer(rr)==["indeterminado"] and g.verify_record(single,rr);emit({"attack":"single linear protected","pass":True})
        b=g.run(p,10);assert answer(b)==["identified",["3/8","3/8"]]
        for label,field,val in [("undeclared","semantics","unknown"),("float","target",[0,1.0]),("bool","target",[False,1]),("missing precision","semantics",None),("interval exact","intervals",[{"row":[0,1],"lo":"0","hi":"1"}])]:
            bad=copy.deepcopy(p)
            if val is None:del bad["problem"][field]
            else:bad["problem"][field]=val
            assert g.run(bad,5)["status"]=="abstain";emit({"attack":label,"pass":True})
        # Complete M09 map tampering, retaining the original valid LP proof.
        rr=g.run(num,10);assert rr["status"]=="certificate_checked" and rr["result"]["proof"]["route"]=="rescaled_numeric",rr
        for label,mutate in [
          ("singular map",lambda x:x["T"].__setitem__(1,["0"]*len(x["T"]))),
          ("negative scale",lambda x:x["S"].__setitem__(-1,"-1")),
          ("changed objective",lambda x:x["normalized"]["target"].__setitem__(0,"999")),
          ("changed interval",lambda x:x["normalized"]["intervals"][0].__setitem__("lo","-999"))]:
            bad=copy.deepcopy(rr);mutate(bad["result"]["proof"]["translation"])
            assert not g.verify_record(num,bad,10);emit({"attack":label,"pass":True})
        bad=copy.deepcopy(b);bad["result"]["original"]["equalities"][0]["value"]="1/2"
        assert not g.verify_record(p,bad);emit({"attack":"detached original","pass":True})
        z=json.loads((HERE/"contraejemplo_mapa_singular.json").read_text())
        assert not map_check(z["raw"],z["normalized"],z["T"],z["S"]);emit({"attack":"audit singular counterexample","pass":True})
        # Explicit timeout of producer and verifier, then recovery.
        for family,role,req in [("python","produce",q),("python","verify",q),("m09","produce",p),("m09","verify",p)]:
            good=g.run(req,10);slot=g.engine.slots[family,role];pid=slot.pid;assert pid
            os.kill(pid,signal.SIGSTOP)
            res=g.run(req,.35) if role=="produce" else g.verify_record(req,good,.35)
            assert (res["status"]=="abstain" if role=="produce" else res is False) and slot.pid is None
            good2=g.run(req,10);assert answer(good2)==answer(good) and g.verify_record(req,good2)
            emit({"transport":family+"/"+role+" timeout recovery","pass":True})
        e=threading.Event();e.set()
        assert g.run(q,10,e)["status"]=="abstain" and g.run(p,10,e)["status"]=="abstain"
        emit({"transport":"cancelled before submission","pass":True})
        pids=[x["pid"] for x in g.stats().values() if x["pid"]]
    assert all(not Path(f"/proc/{pid}").exists() for pid in pids);emit({"transport":"close reaps children","pass":True})
    # Request lexical preservation from actual stdin.
    raw=b'{"module":"m09","operation":"bounds_exact","problem":{"semantics":"exact","target":[0,1],"equalities":[{"row":[1,1],"value":1},{"row":[1,1.0000000000000000000001],"value":1.0000000000000000000000375}],"intervals":[]}}'
    q=prepare_request(input_loads(raw));assert q["problem"]["equalities"][1]["row"][1]=="1.0000000000000000000001"
    with Gateway(mode="isolated") as g:
        assert answer(g.run(q,10))==["identified",["3/8","3/8"]]
    out=subprocess.run([sys.executable,str(HERE.parent/"iam_rc4.py"),"--serve","--mode","persistent"],input=b'{"request":'+raw+b'}\n',capture_output=True,timeout=20,check=True)
    rr=json.loads(out.stdout);assert answer(rr)==["identified",["3/8","3/8"]]
    emit({"transport":"CLI exact lexical decimal","pass":True,"request":q,"record":rr})
    emit({"complete":"attacks"})
if __name__=="__main__":
    root_integrity(DEFAULT_RC3)
    mode=sys.argv[1]
    if mode=="bank":bank(sys.argv[2])
    elif mode=="history":history(*sys.argv[2:])
    elif mode=="mixed":mixed()
    elif mode=="attacks":attacks()
    else:raise ValueError("suite")
    root_integrity(DEFAULT_RC3)
