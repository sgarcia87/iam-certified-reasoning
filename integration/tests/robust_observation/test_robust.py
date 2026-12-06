"""Independent finite-state enumeration, not rank/row-span replay."""
from itertools import product,combinations
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys,random,json
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'modules/m01'))
import robust_observation as r

def dot(x,y,p):return sum(a*b for a,b in zip(x,y))%p

def reference(q):
    p=q['p'];states=[x for x in product(range(p),repeat=len(q['c'])) if all(dot(a,x,p)==v%p for a,v in zip(q['A'],q['b']))]
    F=[set(s) for s in q['fail']];U=set(frozenset(s|t) for s in F for t in F)
    reps={(dot(q['c'],x,p),tuple(dot(v,x,p) for v in q['R'])) for x in states}
    diffs={frozenset(i for i,(a,b) in enumerate(zip(X,Y)) if a!=b) for (a,X),(b,Y) in combinations(reps,2) if a!=b}
    # Use integer bit masks only for enumerating all subsets; no algebra solver.
    full=(1<<len(q['R']))-1
    mask=lambda s:sum(1<<i for i in s)
    H={mask(d-u) for d in diffs for u in U}
    H={h for h in H if not any(j!=h and j&h==j for j in H)}
    w=q.get('cost',[1]*len(q['R']))
    if not states:return states,'inconsistent',None
    for k in range(len(q['R'])+1):
        found=[(sum(w[i] for i in S),S) for S in combinations(range(len(w)),k) if all(mask(S)&h for h in H)]
        if found:return states,'optimal',min(found)
    return states,'impossible',None

def check_plan(q,st,opt):
    z=r.plan(q);assert r.verify_plan(q,z),(q,z)
    if st!='optimal':assert z['status']==st,(q,z,st)
    else:
        assert z['status'] in ('optimal','bounded')
        assert z['lower']<=len(opt[1])<=z['upper'],(q,z,opt)
        if z['status']=='optimal':assert (z['cost'],tuple(z['indices']))==opt,(q,z,opt)
    return z

def check_decode(q,states,I,Y):
    p=q['p'];F=[set(s) for s in q['fail']]
    values={dot(q['c'],x,p) for x in states if any({i for i,y in zip(I,Y) if dot(q['R'][i],x,p)!=y%p}<=s for s in F)}
    z=r.decode(dict(problem=q,indices=I,y=Y));assert r.verify_decode(dict(problem=q,indices=I,y=Y),z)
    assert z['status']==('incompatible' if not values else 'identified' if len(values)==1 else 'ambiguous'),(q,I,Y,z,values)
    if len(values)==1:assert z['value']==next(iter(values))
    return z

def main():
    rng=random.Random(6062319);counts=Counter();dec=Counter();mut=0;bounded=Counter();methods=Counter()
    for j in range(1000):
        p=rng.choice((2,3,5));n=rng.randrange(1,4);N=rng.randrange(0,10)
        vec=lambda:[rng.randrange(-p,p+1) for _ in range(n)]
        x=vec();A=[vec() for _ in range(rng.randrange(4))];b=[dot(a,x,p) for a in A]
        if A and j%11==0:A.append(A[0][:]);b.append((b[0]+1)%p)
        R=[vec() for _ in range(N)];cost=[rng.randrange(6) for _ in R];c=vec()
        mode=j%5
        if mode==0:F=[[]]
        elif mode==1:F=[[]]+[[i] for i in range(N)]
        elif mode==2:F=[[]]+[list(range(a,N,3)) for a in range(3)]
        elif mode==3:F=[[]]+[[i for i in range(N) if rng.random()<.30] for _ in range(rng.randrange(1,6))]
        else:F=[[]]+[list(s) for s in combinations(range(N),min(N,2))]
        q=dict(p=p,A=A,b=b,c=c,R=R,cost=cost,fail=F,work_limit=20000)
        states,st,opt=reference(q);z=check_plan(q,st,opt);counts[z['status']]+=1
        if 'method' in z:methods[z['method']]+=1
        assert z['status']!='bounded',(q,z)
        bad=deepcopy(z)
        if st=='optimal':bad['cost']+=1
        elif st=='inconsistent':bad['coefficients']=[0]*len(A)
        else:bad['models'][1]=bad['models'][0]
        assert not r.verify_plan(q,bad);mut+=1
        if st=='optimal' and j%3==0:
            qb=dict(q,work_limit=0);zz=check_plan(qb,st,opt);bounded[zz['status']]+=1
        for k in range(3):
            I=[i for i in range(N) if rng.random()<.75];rng.shuffle(I)
            Y=[rng.randrange(-p,p+1) for i in I]
            if states and k:
                x=rng.choice(states);s=rng.choice(F);Y=[rng.randrange(p) if k==2 and i in s else dot(R[i],x,p) for i in I]
            z=check_decode(q,states,I,Y);dec[z['status']]+=1
            bad=deepcopy(z)
            if z['status']=='identified':bad['value']=(z['value']+1)%p
            elif z['status']=='ambiguous':bad['models'][1]=bad['models'][0]
            else:bad['branches']=[]
            assert not r.verify_decode(dict(problem=q,indices=I,y=Y),bad);mut+=1
    # Same row directions: independent sources must survive compression.
    R=[[10,-1],[-1,0],[1,1],[1,2],[1,3],[1,4]];q=dict(p=19,A=[],b=[],c=[0,1],R=R,fail=[[0,1],[2,3],[4,5]])
    z=r.plan(q);assert r.verify_plan(q,z) and z['status']=='optimal' and z['indices']==list(range(6))
    z=r.decode(dict(problem=q,indices=list(range(6)),y=[4,5,13,5,16,8]));assert z['status']=='identified' and z['value']==11 and r.verify_decode(dict(problem=q,indices=list(range(6)),y=[4,5,13,5,16,8]),z)
    for fail,rows in (([[0,1],[2,3]],R[:4]),(q['fail']+[[0,1,2,3]],R)):
        q1=dict(q,R=rows,fail=fail);z=r.plan(q1);assert z['status']=='impossible' and r.verify_plan(q1,z)
    single=dict(q,R=R[:4],fail=[[i] for i in range(4)]);z=r.plan(single);assert z['status']=='optimal' and z['upper']==4 and r.verify_plan(single,z)
    # Catalogue 96 identical-direction rows spread across three sources.
    large=dict(p=19,A=[],b=[],c=[1,0],R=[[1,0],[0,1]]*48,fail=[list(range(i,96,3)) for i in range(3)])
    z=r.plan(large);assert r.verify_plan(large,z) and z['status']=='optimal' and z['upper']==3
    l96=z['indices'];assert len(z['representatives'])==6
    # 480 probes: 160 per source, redundant pairs in each source. Exact optimum 6.
    R=[[1,0],[0,1]]*240;large2=dict(p=19,A=[],b=[],c=[1,1],R=R,fail=[list(range(i*160,(i+1)*160)) for i in range(3)],cost=[i%17 for i in range(480)])
    z=r.plan(large2);assert r.verify_plan(large2,z) and z['status']=='optimal' and z['upper']==6 and len(z['representatives'])==6
    # Corrupted exclusion tree, not simply wrong cost. The single-fault case
    # uses overlapping survivor constraints, hence the cut proof.
    z=r.plan(single);assert z['method']=='cuts' and z['exclusion'] is not None
    bad=deepcopy(z);bad['exclusion']=['bound',[]];assert not r.verify_plan(single,bad);mut+=1
    bad=deepcopy(z);bad['cuts'][0]['direction']=[0,0];assert not r.verify_plan(single,bad);mut+=1
    print(json.dumps(dict(plan_tests=1000,plan_status=dict(counts),methods=dict(methods),report_tests=3000,report_status=dict(dec),mutations_rejected=mut,zero_budget_cases=dict(bounded),single_fault_minimum=4,group_fault_minimum=6,shared_calibration_impossible=True,large_96_plan=l96,large_480_plan=z480(large2)),indent=2))

def z480(q):return r.plan(q)['indices']
if __name__=='__main__':main()
