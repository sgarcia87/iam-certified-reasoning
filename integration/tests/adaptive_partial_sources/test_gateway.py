"""Gateway scope/version compatibility and mixed-catalogue M6 checks."""
from pathlib import Path
from copy import deepcopy
import json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));import iam


def new():
    n=mut=0;summary={}
    for name in ('m01-adaptive-partial.json','m01-adaptive-partial-report.json','m01-adaptive-partial-impossible.json','m06-mixed-sources.json','m06-mixed-common-cause.json'):
        q=json.loads((ROOT/'examples'/name).read_text());r=iam.run(q);assert iam.verify_record(q,r),(name,r)
        n+=1;C=r['result']['certificate']
        if 'partial' in name:
            if 'impossible' in name:assert C['kind']=='impossible_partial_coverage';summary[name]=C['kind']
            else:
                assert (C['fixed_cost'],C['minimum_worst'])==(21,17)
                if 'report' in name:assert C['progress']['value']==11 and C['progress']['excluded_sources']==[0]
                summary[name]=C['progress']['status']
            bad=deepcopy(r);bad['version']='0.2.4';assert not iam.verify_record(q,bad);mut+=1
        else:
            assert C['minimum_worst']==(None if 'common' in name else 5)
            summary[name]=C['minimum_worst']
        for mode in ('hash','certificate','request'):
            bad=deepcopy(r);p=deepcopy(q)
            if mode=='hash':bad['request_hash']='0'*64
            if mode=='certificate':bad['result']['certificate']={}
            if mode=='request':p['problem']['unknown']=1
            assert not iam.verify_record(p,bad);mut+=1
    p=json.loads((ROOT/'examples/m01-adaptive-partial.json').read_text());p['problem']['R'][1]=p['problem']['R'][0].copy();assert iam.run(p)['status']=='abstain'
    print(json.dumps({'new_gateway':n,'mutations_rejected':mut,'unsupported_abstained':1,'summary':summary},indent=2))


def old(lo,hi):
    records=json.loads((ROOT/'examples.json').read_text());n=0
    for r in records[lo:hi]:
        assert iam.verify_record(r['request'],r['record'],timeout=20);n+=1
    print(json.dumps({'start':lo,'stop':hi,'verified':n},indent=2))


def legacy():
    # The complete legacy batch timed out. This focused replay covers only M1.
    names=[('m01-scalable-plan.json','0.2.1'),('m01-linear-batch.json','0.2.2'),('m01-robust-plan.json','0.2.3'),('m01-robust-decode.json','0.2.3'),('m01-adaptive-repeats.json','0.2.4'),('m01-adaptive-repeats-report.json','0.2.4')]
    for name,v in names:
        q=json.loads((ROOT/'examples'/name).read_text());r=iam.run(q,timeout=8);assert iam.verify_record(q,r,timeout=8);r['version']=v;assert iam.verify_record(q,r,timeout=8)
    print(json.dumps({'legacy_examples':names},indent=2))

if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'new'
    if mode=='new':new()
    elif mode=='frozen':old(int(sys.argv[2]),int(sys.argv[3]))
    elif mode=='legacy':legacy()
    else:raise ValueError('mode')
