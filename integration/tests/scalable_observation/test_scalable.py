"""Finite independent state enumeration, larger projective tests, mutations."""
from itertools import product,combinations
from collections import Counter
from copy import deepcopy
from random import Random
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"modules"/"m01"))
from scalable import plan,verify,evaluate,advance,verify_advance


def dot(a,x,p):return sum(u*v for u,v in zip(a,x))%p


def exhaustive(o):
    p,A,b,c,R,cost=(o[k] for k in ('p','A','b','c','R','cost'))
    states=[x for x in product(range(p),repeat=len(c)) if all(dot(r,x,p)==v%p for r,v in zip(A,b))]
    if not states:return 'inconsistent',None,states
    ys=[dot(c,x,p) for x in states]
    def determines(S):
        z={}
        for x,y in zip(states,ys):
            v=tuple(dot(R[i],x,p) for i in S)
            if z.setdefault(v,y)!=y:return False
        return True
    if not determines(range(len(R))):return 'impossible',None,states
    for k in range(len(R)+1):
        a=[(sum(cost[i] for i in S),S) for S in combinations(range(len(R)),k) if determines(S)]
        if a:return 'optimal',min(a),states
    raise AssertionError('missing plan')


def run():
    rng=Random(20261206);counts=Counter();sizes=Counter();bounded=Counter();mutations=0
    for j in range(1600):
        p=rng.choice([2,3,5,7]);d=rng.randrange(1,5)
        def v():return [rng.randrange(-p,2*p) for _ in range(d)]
        A=[v() for _ in range(rng.randrange(5))];R=[v() for _ in range(rng.randrange(10))];c=v();x=v()
        b=[dot(a,x,p) for a in A] if j%4 else [rng.randrange(p) for _ in A]
        cost=[rng.randrange(8) for _ in R];o=dict(p=p,A=A,b=b,c=c,R=R,cost=cost,max_size=6)
        typ,w,states=exhaustive(o);z=plan(**o);assert verify(o,z),(o,z)
        assert z['status']==typ,(o,z,typ,w)
        counts[typ]+=1
        if typ=='optimal':
            assert (z['cost'],tuple(z['indices']))==w,(o,z,w)
            sizes[z['upper']]+=1
            for x in states:assert (z['offset']+sum(a*dot(R[i],x,p) for i,a in zip(z['indices'],z['reading_multipliers'])))%p==dot(c,x,p)
            # Check a second run with a possibly exhausted search budget.
            q={**o,'work_limit':rng.choice([0,5,20,100])};r=plan(**q);assert verify(q,r)
            assert r['lower']<=len(w[1])<=r['upper']
            if r['status']=='optimal':assert (r['cost'],tuple(r['indices']))==w
            bounded[r['status']]+=1
            bad=deepcopy(z);bad['offset']=(bad['offset']+1)%p
        elif typ=='impossible':
            bad=deepcopy(z);bad['direction']=[0]*d
        else:
            bad=deepcopy(z);bad['premise_multipliers']=[0]*len(A)
        assert not verify(o,bad);mutations+=1
    # Cases requiring exactly k directions, with distractors, zero costs, scaling,
    # shuffled indices and nonzero affine offsets; no smaller support possible.
    structured=[]
    for k in range(3,9):
        for j in range(30):
            p=rng.choice([2,3,5,19]);d=k+1
            A=[[0]*k+[1]];b=[rng.randrange(p)];c=[1]*d
            R=[];cost=[]
            for i in range(k):
                for _ in range(3):
                    row=[0]*d;row[i]=rng.randrange(1,p);row[-1]=rng.randrange(p)
                    R.append(row);cost.append(rng.randrange(8))
            R.append([0]*k+[1]);cost.append(0)
            z0=list(zip(R,cost));rng.shuffle(z0);R,cost=map(list,zip(*z0))
            o=dict(p=p,A=A,b=b,c=c,R=R,cost=cost,max_size=8,work_limit=500000)
            z=plan(**o);assert verify(o,z) and z['status']=='optimal' and z['upper']==k
            want=sorted(min((cost[i],i) for i,r in enumerate(R) if r[h])[1] for h in range(k))
            assert z['indices']==want
            structured.append(k)
    # Large *distinct* projective directions. Original Dot benchmark had repeats.
    n=20000;p=149
    o=dict(p=p,A=[],b=[],c=[1,0,0,0],R=[[0,1,i%p,i//p] for i in range(n-1)]+[[1,1,0,0]])
    z=plan(**o);assert verify(o,z) and z['directions']==n and z['indices']==[0,n-1]
    large_pair={'catalogue':n,'directions':z['directions'],'plan':z['indices'],'pairs':n*(n-1)//2}
    # A large redundant catalogue needing three directions, no pair suffices.
    p=19;R=[[0,1,j//p,j%p] for j in range(200)]+[[1,0,1,0]]
    o=dict(p=p,A=[],b=[],c=[1,0,0,0],R=[R[j%len(R)] for j in range(n)],max_size=3,work_limit=100000)
    z=plan(**o);assert verify(o,z) and z['status']=='optimal' and z['upper']==3
    large_triple={'catalogue':n,'directions':z['directions'],'plan':z['indices'],'triple_combinations':n*(n-1)*(n-2)//6,'work':z['search_work']}
    # The original lemniscatic model, after receiving an actual degree-13 reading.
    original=dict(p=19,A=[[10,-1]],b=[9],c=[0,1],R=[[-1,0]],cost=[1])
    z=plan(**original);assert verify(original,z) and z['indices']==[0] and evaluate(original,z,[17])==11
    # Actual reports update the affine problem and the next plan.
    init=dict(p=19,A=[],b=[],c=[0,1],R=[[-1,0],[10,-1]],cost=[1,1])
    before=plan(**init);assert before['indices']==[0,1]
    after=advance(init,before,[[1,9]])
    assert verify_advance(init,before,[[1,9]],after) and after['indices']==[0]
    updated={**init,'A':[init['R'][1]],'b':[9]}
    done=advance(updated,after,[[0,17]])
    assert verify_advance(updated,after,[[0,17]],done) and done['upper']==0 and done['offset']==11
    conflict=advance(updated,after,[[1,8]])
    assert conflict['status']=='inconsistent' and verify_advance(updated,after,[[1,8]],conflict)
    assert not verify_advance(updated,after,[[0,16]],done)
    # Deliberately fail to establish cost optimality even if a feasible triple is known.
    o=dict(p=7,A=[],b=[],c=[1,1,1],R=[[1,0,0],[0,1,0],[0,0,1]],work_limit=0)
    z=plan(**o);assert verify(o,z) and z['status']=='bounded' and z['lower']==z['upper']==3
    bad=deepcopy(z);bad['status']='optimal';assert not verify(o,bad);mutations+=1
    # Exact negative results and no overstated optimum for budget-limited record.
    return dict(observation_pipeline_cases=4,state_enumeration=1600,states=dict(counts),minimum_sizes=dict(sorted(sizes.items())),budget_tests=dict(bounded),constructed_cases=len(structured),constructed_sizes=dict(sorted(Counter(structured).items())),mutations_rejected=mutations,large_pair=large_pair,large_triple=large_triple)


if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
