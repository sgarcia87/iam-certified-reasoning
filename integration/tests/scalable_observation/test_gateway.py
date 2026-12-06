"""Integration-level checks of the observation loop and legacy record compatibility."""
from pathlib import Path
from copy import deepcopy
import json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from iam import run,verify_record


def main():
    p={'p':19,'A':[],'b':[],'c':[0,1],'R':[[-1,0],[10,-1]],'cost':[1,1]}
    q={'module':'m01','operation':'scalable_plan','problem':p}
    r=run(q);assert r['status']=='verified' and verify_record(q,r)
    prev=r['result']['certificate'];assert prev['indices']==[0,1]
    q1={'module':'m01','operation':'observe_exact','problem':{'problem':p,'previous':prev,'observations':[[1,9]]}}
    r1=run(q1);assert r1['status']=='verified' and verify_record(q1,r1)
    after=r1['result']['certificate'];assert after['indices']==[0]
    p1={**p,'A':[p['R'][1]],'b':[9]}
    q2={'module':'m01','operation':'observe_exact','problem':{'problem':p1,'previous':after,'observations':[[0,17]]}}
    r2=run(q2);assert r2['status']=='verified' and verify_record(q2,r2)
    assert r2['result']['certificate']['upper']==0 and r2['result']['certificate']['offset']==11
    bad=deepcopy(q2);bad['problem']['observations'][0][1]=16
    assert not verify_record(bad,r2)
    q3=deepcopy(q2);q3['problem']['observations']=[[1,8]]
    r3=run(q3);assert r3['status']=='verified' and verify_record(q3,r3) and r3['result']['certificate']['status']=='inconsistent'
    q4=deepcopy(q);q4['problem']={'p':7,'A':[],'b':[],'c':[1,1,1],'R':[[1,0,0],[0,1,0],[0,0,1]],'work_limit':0}
    r4=run(q4);assert r4['status']=='verified' and verify_record(q4,r4) and r4['result']['certificate']['status']=='bounded'
    assert r4['result']['certificate']['lower']==3
    bad=deepcopy(r4);bad['result']['certificate']['status']='optimal';assert not verify_record(q4,bad)
    bad=deepcopy(r);bad['version']='0.2.0';assert not verify_record(q,bad)
    old=json.loads((ROOT/'examples.json').read_text());count=0
    for case in old:
        assert case['record']['version']=='0.2.0'
        assert verify_record(case['request'],case['record']),(case['request']['module'],case['request']['operation'])
        count+=1
    print(json.dumps({'new_gateway_cases':5,'legacy_records_verified':count,'gateway_mutations_rejected':3},indent=2))

if __name__=='__main__':main()
