"""Exercise the two new operations through the same M1-M12 gateway."""
from pathlib import Path
from copy import deepcopy
import sys,json
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import iam

def main():
    p=dict(p=19,A=[],b=[],c=[0,1],R=[[10,-1],[-1,0],[1,1],[1,2],[1,3],[1,4]],fail=[[0,1],[2,3],[4,5]])
    r=lambda op,q:dict(module='m01',operation=op,problem=q)
    q=[(r('robust_plan',p),'optimal'),(r('robust_plan',dict(p,R=p['R'][:4],fail=[[0,1],[2,3]])),'impossible'),(r('robust_plan',dict(p,fail=p['fail']+[[0,1,2,3]])),'impossible'),(r('robust_decode',dict(problem=p,indices=list(range(6)),y=[4,5,13,5,16,8])),'identified'),(r('robust_decode',dict(problem=p,indices=[0,1,2,3],y=[18,0,0,0])),'ambiguous'),(r('robust_plan',dict(p,A=[[0,0]],b=[1])),'inconsistent'),(r('robust_decode',dict(problem=dict(p,A=[[0,0]],b=[1]),indices=[],y=[])),'incompatible')]
    part=sys.argv[1] if len(sys.argv)>1 else 'all'
    mut=0
    for req,expected in (q if part in ('all','new') else []):
        print('new',req['operation'],expected,file=sys.stderr,flush=True)
        z=iam.run(req);assert iam.verify_record(req,z),(req,z)
        assert z['result']['certificate']['status']==expected
        if expected=='identified':assert z['result']['certificate']['value']==11
        if expected=='optimal':assert z['result']['certificate']['upper']==6
        for m in ('version','hash','proof'):
            bad=deepcopy(z)
            if m=='version':bad['version']='0.2.2'
            if m=='hash':bad['request_hash']='0'*64
            if m=='proof':bad['result']['certificate']={}
            assert not iam.verify_record(req,bad);mut+=1
    if part=='new':
        print(json.dumps({'new_gateway_cases':len(q),'mutations_rejected':mut},indent=2));return
    old=json.loads((ROOT/'examples.json').read_text())
    for e in (old if part in ('all','frozen') else []):
        print('legacy',e['request']['module'],e['request']['operation'],file=sys.stderr,flush=True);assert iam.verify_record(e['request'],e['record'],timeout=20)
    if part=='frozen':
        print(json.dumps({'legacy_v020_records':len(old)},indent=2));return
    # Explicitly verify backwards-compatible records from the last two releases.
    legacy=[]
    for fn,ver in [('m01-scalable-plan.json','0.2.1'),('m01-linear-batch.json','0.2.2'),('m08-next-hints.json','0.2.2')]:
        print('legacy',fn,file=sys.stderr,flush=True);req=json.loads((ROOT/'examples'/fn).read_text());z=iam.run(req,timeout=20);assert z['status']=='verified',(fn,z);z['version']=ver
        assert iam.verify_record(req,z);legacy.append(fn)
    print(json.dumps({'new_gateway_cases':len(q) if part=='all' else 0,'mutations_rejected':mut,'legacy_v020_records':len(old) if part=='all' else 0,'v021_v022_examples':legacy},indent=2))
if __name__=='__main__':main()
