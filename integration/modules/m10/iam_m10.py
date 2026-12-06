"""CLI: python iam_m10.py input.json. Bounds with exact certificates and early stopping.
Not a general optimal continuous adaptive planner; prefers finishing a contrast.
"""
from histogram_model import certify, q
import json,sys

def assess(data):
    m=data.get('m',3);reports={int(k):v for k,v in data['reports'].items()};all_causes=data['causes'];budget=data['budget']
    if type(budget) is not int or not 0<=budget<=len(all_causes):raise ValueError('invalid budget')
    if any(not c or len(set(c))!=len(c) or any(type(i) is not int or not 0<=i<2*m for i in c) for c in all_causes):raise ValueError('invalid cause')
    # Projection preserves all possible unions of active faults on observed probes.
    projected=sorted(set(tuple(sorted(set(c)&set(reports))) for c in all_causes)-{()})
    causes=list(map(list,projected));k=min(budget,len(causes))
    model,cert,ends=certify(reports,causes,k,m)
    result={'model':model,'certificate':cert,'verified_global_endpoints':ends}
    status=cert['status']
    if status=='uncertified':result['decision']='uncertified';return result
    ranges=cert['ranges']
    if not ranges:result['decision']='incompatible';return result
    if status=='identified':result.update(decision='identified',answer=ranges[0][0]);return result
    if data.get('goal')=='sign':
        if all(q(a)>0 for a,b in ranges):result.update(decision='sign_identified',answer='positive');return result
        if all(q(b)<0 for a,b in ranges):result.update(decision='sign_identified',answer='negative');return result
    remaining=[i for i in range(2*m) if i not in reports]
    if not remaining:result['decision']='ambiguous';return result
    i=min(remaining,key=lambda j:((j^1) not in reports,j))
    result.update(decision='request_measurement',probe={'id':i,'indices':[0,1,2+i//2],'signs':[1,1,(-1)**i]})
    return result
if __name__=='__main__':print(json.dumps(assess(json.load(open(sys.argv[1]))),indent=2,sort_keys=True))
