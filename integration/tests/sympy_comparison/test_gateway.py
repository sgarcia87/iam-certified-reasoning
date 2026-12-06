"""End-to-end binding and backward compatibility for v0.2.2."""
from pathlib import Path
from copy import deepcopy
import json,sys,time
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import iam
from benchmark import fresh

def main():
    q={'module':'m01','operation':'linear_batch','problem':{'n':2,'p':7,'A':[[1,1]],'b':[2],'claims':[{'c':[1,1],'value':2},{'c':[1,1],'value':3},{'c':[1,0],'value':1}]}}
    old=q['problem'];runs=[];mut=0
    for backend in ('python','numpy'):
        req={**q,'problem':dict(old,backend=backend)};r=iam.run(req);assert iam.verify_record(req,r);runs.append(r)
        assert [x['status'] for x in r['result']['certificate']['certificates']]==['valido','falso','indeterminado']
        for mode in ('remove','change','legacy','bind'):
            bad=deepcopy(r);other=deepcopy(req)
            if mode=='remove':bad['result']['certificate']['certificates'].pop()
            if mode=='change':bad['result']['certificate']['certificates'][0]['value']=3
            if mode=='legacy':bad['version']='0.2.1'
            if mode=='bind':other['problem']['claims'][0]['value']=3
            assert not iam.verify_record(other,bad);mut+=1
    assert runs[0]['result']['certificate']==runs[1]['result']['certificate']
    n='6942279637065511043';hints={'2':1,'37001339':1,'93811194739':1}
    q={'module':'m08','operation':'next_with_hints','problem':{'start':'6942279637065511024','candidate':n,'max_steps':1000,'factors':hints}}
    r=iam.run(q);assert iam.verify_record(q,r);assert r['result']['certificate']['prime']['n']==n and len(r['result']['certificate']['skipped'])==18
    for mode in ('skip','root','bind','legacy'):
        bad=deepcopy(r);other=deepcopy(q)
        if mode=='skip':bad['result']['certificate']['skipped'].pop()
        if mode=='root':bad['result']['certificate']['prime']['n']='6942279637065511045'
        if mode=='bind':other['problem']['start']='6942279637065511025'
        if mode=='legacy':bad['version']='0.2.0'
        assert not iam.verify_record(other,bad);mut+=1
    qp={'module':'m08','operation':'prime_with_hints','problem':{'n':n,'factors':hints}};rp=iam.run(qp);assert iam.verify_record(qp,rp)
    for problem in ({**q['problem'],'start':'6942279637065511000','max_steps':1},{**q['problem'],'factors':{'3':1}},{'start':'1000','candidate':'1013','max_steps':20,'factors':{'2':2,'11':1,'23':1}}):
        assert iam.run({**q,'problem':problem})['status']=='abstain'
    old=json.loads((ROOT/'examples.json').read_text());assert all(iam.verify_record(c['request'],c['record']) for c in old)
    # A v0.2.1 record from a former operation is accepted, but not a new operation.
    q0={'module':'m01','operation':'scalable_plan','problem':{'p':7,'A':[],'b':[],'c':[1],'R':[[1]],'cost':[1]}};r0=iam.run(q0);r0['version']='0.2.1';assert iam.verify_record(q0,r0)
    print(json.dumps({'new_verified_requests':4,'mutations_rejected':mut,'invalid_requests_abstain':3,'legacy_v020_records':len(old),'v021_compatibility':True,'rescued_next':n,'skipped_composites':18},indent=2))
if __name__=='__main__':main()
