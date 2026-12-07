"""Exercise every historical v0.2.5 operation via explicit --legacy route."""
from pathlib import Path
import sys,subprocess,json,os,tempfile,concurrent.futures,copy
ROOT=Path(__file__).resolve().parents[1];CORE=ROOT/'IA_m_v0.3.0-rc5-m09-preview/IA_m_v0.3.0-rc4-experimental/IA_m_v0.3.0-rc3/core';ENV={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
def run(q,rec=None):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'q.json';p.write_text(json.dumps(q));cmd=[sys.executable,'-B',str(ROOT/'iam_observation.py'),'--legacy',str(p),'--timeout','90']
        if rec is not None:
            f=Path(d)/'r.json';f.write_text(json.dumps(rec));cmd+=['--verify',str(f)]
        x=subprocess.run(cmd,env=ENV,capture_output=True,timeout=100);return json.loads(x.stdout)
def one(item):
    n,q=item;r=run(q);assert r['status']=='verified',(n,r);assert run(q,r) is True,(n,r)
    b=copy.deepcopy(r);b['request_hash']='0'*64;assert run(q,b) is False,n
    print(n,flush=True);return {'name':n,'module':q['module'],'operation':q['operation'],'status':r['status']}
def main():
    items=[(f.stem,json.loads(f.read_text())) for f in sorted((CORE/'examples').glob('*.json'))]
    items += [('extra-reflection',{'module':'m01','operation':'reflection','problem':{'p':7,'exponent':2,'n':1}}),('extra-prime-hints',{'module':'m08','operation':'prime_with_hints','problem':{'n':'1009','factors':{'2':4,'3':2,'7':1}}})]
    p={'p':19,'A':[],'b':[],'c':[0,1],'R':[[-1,0],[10,-1]],'cost':[1,1]};q={'module':'m01','operation':'scalable_plan','problem':p};r=run(q);assert r['status']=='verified';items.append(('extra-observe',{'module':'m01','operation':'observe_exact','problem':{'problem':p,'previous':r['result']['certificate'],'observations':[[1,9]]}}))
    with concurrent.futures.ThreadPoolExecutor(4) as ex:rows=list(ex.map(one,items))
    ops={(x['module'],x['operation']) for x in rows};sys.path.insert(0,str(CORE));# Import the frozen core only here, after subprocess tests.
    import iam
    want={(m,o) for m,v in iam.OPS.items() for o in v};assert ops==want,(want-ops,ops-want)
    out={'examples':len(rows),'operations':len(ops),'modules':len({m for m,o in ops}),'mutations_rejected':len(rows),'records':rows};print(json.dumps(out,indent=2));(ROOT/'tests/legacy_gateway_results.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
