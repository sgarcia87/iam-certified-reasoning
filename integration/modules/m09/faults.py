"""Finite union of moment polytopes with shared failure causes (M6-type model)."""
from itertools import combinations
from certificates import fault_cases,retained,union_intervals,verify_faults,q
from moments import bounds

def solve_faults(model):
    fault_cases(model)  # schema and limits
    # Use combinations here; verifier uses bit masks.
    causes=model['causes'];k=model['budget'];drops=set()
    for j in range(k+1):
        for ids in combinations(range(len(causes)),j):
            drops.add(tuple(sorted({x for i in ids for x in causes[i]})))
    branches=[];intervals=[]
    for d in sorted(drops):
        c=bounds(retained(model,d))
        if c['status']=='uncertified':return {'status':'uncertified','reason':'branch not certified','dropped':list(d)}
        branches.append({'dropped':list(d),'bounds':c})
        if c['status']!='infeasible':intervals.append((q(c['lo']),q(c['hi'])))
    U=union_intervals(intervals)
    status='infeasible' if not U else 'identified' if len(U)==1 and U[0][0]==U[0][1] else 'set'
    cert={'status':status,'branches':branches,'ranges':U}
    assert verify_faults(model,cert)
    return cert
