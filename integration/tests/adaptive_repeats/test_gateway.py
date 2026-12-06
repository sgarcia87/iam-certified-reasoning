"""Check new operations and old-version binding in separate CLI replay chunks."""
from pathlib import Path
from copy import deepcopy
import sys,json
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));import iam

def new():
    n=mut=0
    for name in ('m01-adaptive-repeats.json','m01-adaptive-repeats-report.json','m08-prime-recursive-hints.json','m08-next-recursive-hints.json'):
        q=json.loads((ROOT/'examples'/name).read_text());r=iam.run(q);assert iam.verify_record(q,r),(name,r)
        c=r['result']['certificate'];n+=1
        if q['module']=='m01':assert c['minimum_worst']==17 and c['fixed_cost']==21
        if name=='m01-adaptive-repeats-report.json':assert c['progress']['value']==11 and c['progress']['excluded_sources']==[0]
        if q['module']=='m08':assert c['kind'] in ('prime','next')
        for mode in ('hash','version','certificate','request'):
            bad=deepcopy(r);p=deepcopy(q)
            if mode=='hash':bad['request_hash']='0'*64
            if mode=='version':bad['version']='0.2.3'
            if mode=='certificate':bad['result']['certificate']={}
            if mode=='request':p['problem']['unknown']=1
            assert not iam.verify_record(p,bad);mut+=1
    p=json.loads((ROOT/'examples/m01-adaptive-repeats.json').read_text());p['problem']['R'][1]=p['problem']['R'][0].copy();assert iam.run(p)['status']=='abstain'
    p=json.loads((ROOT/'examples/m08-prime-recursive-hints.json').read_text());p['problem']['children']={};assert iam.run(p)['status']=='abstain'
    print(json.dumps({'new_gateway':n,'mutations_rejected':mut,'unsupported_or_incomplete_abstains':2},indent=2))

def frozen(lo,hi):
    old=json.loads((ROOT/'examples.json').read_text());n=0
    for r in old[lo:hi]:
        q=r['request'];assert iam.verify_record(q,r['record'],timeout=20),q['module'];n+=1
    print(json.dumps({'frozen_start':lo,'frozen_stop':hi,'verified':n},indent=2))

def legacy():
    names=[('m01-scalable-plan.json','0.2.1'),('m01-linear-batch.json','0.2.2'),('m08-next-hints.json','0.2.2'),('m01-robust-plan.json','0.2.3'),('m01-robust-decode.json','0.2.3')];done=[]
    for name,ver in names:
        q=json.loads((ROOT/'examples'/name).read_text());r=iam.run(q,timeout=20);assert iam.verify_record(q,r),(name,r);r['version']=ver;assert iam.verify_record(q,r),name;done.append([name,ver])
    print(json.dumps({'legacy_examples':done},indent=2))
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'new'
    if mode=='new':new()
    elif mode=='frozen':frozen(int(sys.argv[2]),int(sys.argv[3]))
    elif mode=='legacy':legacy()
    else:raise ValueError('mode')
