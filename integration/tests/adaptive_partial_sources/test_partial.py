"""Independent transcript enumeration/minimax and mixed-source witness."""
from pathlib import Path
from itertools import product,combinations
from functools import lru_cache
from collections import defaultdict
from copy import deepcopy
import random,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'modules/m01'))
import adaptive_partial as a


def bank(p,rows,src,c,f,extra=()):
    """All (truth, full report) pairs, via enumeration of faulty-source sets."""
    X=list(product(range(p),repeat=len(c))); out=defaultdict(set)
    sources=sorted(set(src)); n=len(rows)
    masks=[tuple(i for i,s in enumerate(src) if s in F) for F in combinations(sources,min(f,len(sources)))]
    masks += list(extra)
    for x in X:
        truth=[sum(u*v for u,v in zip(r,x))%p for r in rows]
        for mask in masks:
            for y in product(range(p),repeat=len(mask)):
                z=truth.copy()
                for i,v in zip(mask,y):z[i]=v
                out[tuple(z)].add(x)
    return out


def opt(B,cost,c,p):
    """Explicit report projections for fixed cost, report-bitset minimax for adaptive."""
    label=lambda x:sum(u*v for u,v in zip(c,x))%p
    rr={r:{label(x) for x in X} for r,X in B.items()}
    if any(len(v)>1 for v in rr.values()):return None,None,0,None
    G=[0]*p;P=[[0]*p for _ in cost];n=len(cost)
    for i,(r,y) in enumerate(rr.items()):
        G[next(iter(y))]|=1<<i
        for j,v in enumerate(r):P[j][v]|=1<<i
    @lru_cache(None)
    def visit(s,mask):
        if sum(bool(s&g) for g in G)<=1:return 0
        return min(cost[j]+max(visit(s&t,mask^(1<<j)) for t in P[j] if s&t) for j in range(n) if mask>>j&1)
    v=visit((1<<len(rr))-1,(1<<n)-1);fixed=None;winner=None
    for mask in range(1<<n):
        I=[i for i in range(n) if mask>>i&1];w=sum(cost[i] for i in I)
        if fixed is not None and w>=fixed:continue
        labels={}
        for r,y in rr.items():
            h=tuple(r[i] for i in I);yy=next(iter(y))
            if h in labels and labels[h]!=yy:break
            labels[h]=yy
        else:fixed=w;winner=I
    return fixed,v,visit.cache_info().currsize,winner


def partial_cases():
    rng=random.Random(6062019);cases=[]
    # Explicit disjoint, overlapping, over-covered, and deficient catalogues.
    configs=[(2,1,[[0,1,2],[3,4,5]]),(2,1,[[0,1,2],[1,3,4]]),(2,1,[[0,1,2,3],[2,4,5]]),
             (2,1,[[0,1],[1,3,4]]),(2,1,[[],[0,1,2]]),(2,0,[[],[0]]),(2,0,[[10],[11],[12]]),
             (2,2,[[0,1,2,3,4],[0,1,2,5,6]]),(2,2,[[0,1,2,3,4],[5,6,7,8,9]]),
             (2,2,[[0,1,2,3],[4,5,6,7,8]]),(3,1,[[0,1,2],[1,3,4]]),(3,1,[[0,1],[3,4,5]])]
    for j in range(66):
        p,e,k=rng.choice([(2,0,3),(2,1,2),(2,1,3),(3,1,2),(2,2,1),(2,2,2)])
        n=2*e+1
        S=[sorted(rng.sample(range(3*n+1),rng.choice([max(0,n-1),n,n,n+1]))) for _ in range(k)]
        if sum(map(len,S))>10:S=[s[:n] for s in S]
        configs.append((p,e,S))
    mutations=prefixes=transcripts=impossible=feasible=states=0;worst=0; coverage_kinds=set()
    for p,e,S in configs:
        k=len(S);w=[rng.randint(1,9) for _ in range(k)];c=[rng.randrange(1,p) for _ in S]
        R=[[int(i==j) for j in range(k)] for i in range(k)]
        slots=[(i,s) for i,ss in enumerate(S) for s in sorted(ss)];rs=[R[i] for i,s in slots];src=[s for i,s in slots]
        q=dict(p=p,A=[],b=[],c=c,R=R,cost=w,errors=e,sources=S)
        C=a.plan(q);assert a.verify(q,C)
        B=bank(p,rs,src,c,e);f,v,nn,_=opt(B,[w[i] for i,s in slots],c,p);states+=nn
        if f is None:
            impossible+=1;assert C['kind']=='impossible_partial_coverage'
            bad=deepcopy(C);bad['models'][1]=bad['models'][0];assert not a.verify(q,bad);mutations+=1
            bad=deepcopy(C);bad['report']=bad['report'][:-1]
            if C['report']:assert not a.verify(q,bad);mutations+=1
        else:
            feasible+=1;assert C['kind']=='optimal_partial_source_policy'
            assert (C['fixed_cost'],C['minimum_worst'])==(f,v)
            if len(S)>1:
                coverage_kinds.add('disjoint' if all(not(set(x)&set(y)) for x,y in combinations(S,2)) else 'identical' if all(x==S[0] for x in S) else 'partial')
            bad=deepcopy(C);bad['minimum_worst']-=1;assert not a.verify(q,bad);mutations+=1
            bad=deepcopy(C);bad['coverage'][0]+=1;assert not a.verify(q,bad);mutations+=1
            # Index all independent admissible partial reports for the on-policy paths.
            seen={};maxspent=0
            for report,X in B.items():
                H=[];label={sum(i*j for i,j in zip(c,x))%p for x in X};assert len(label)==1
                while True:
                    key=tuple(tuple(r) for r in H)
                    if key not in seen:
                        qq={**q,'history':H};cc=a.plan(qq);assert a.verify(qq,cc)
                        P=cc['progress'];live=[x for x in product(range(p),repeat=k) if len({s for i,s,v in H if x[i]!=v})<=e]
                        assert live and P['mismatch_lower']==min(len({s for i,s,v in H if x[i]!=v}) for x in live)
                        assert all(all(x[i]==v for x in live) for i,v in P['confirmed'])
                        assert all(all(s in {s1 for i,s1,v in H if x[i]!=v} for x in live) for s in P['excluded_sources'])
                        if P['status']=='identified':assert {sum(i*j for i,j in zip(c,x))%p for x in live}=={P['value']}
                        else:assert P['status']=='awaiting'
                        bad=deepcopy(cc);bad['progress']['spent']+=1;assert not a.verify(qq,bad);mutations+=1
                        seen[key]=P;prefixes+=1
                    P=seen[key]
                    if P['status']=='identified':assert P['value']==next(iter(label));maxspent=max(maxspent,P['spent']);break
                    i,s=P['next_slot'];H=H+[[i,s,report[slots.index((i,s))]]]
                transcripts+=1
            assert maxspent==v;worst=max(worst,maxspent)
        cases.append(dict(p=p,t=e,sources=S,cost=w,fixed=f,adaptive=v,full_reports=len(B)))
    assert coverage_kinds>={'disjoint','partial'}
    return dict(cases=len(cases),feasible=feasible,impossible=impossible,minimax_states=states,admissible_reports=transcripts,prefixes=prefixes,invalid_mutations_rejected=mutations,coverage_kinds=sorted(coverage_kinds),details=cases)


def mixed():
    # Seven slots; no direction occurs more than twice, five sources, F2^3.
    R=[[0,0,1],[1,0,0],[1,1,1],[1,1,0],[1,1,0],[1,1,1],[0,1,1]]
    src=['A','B','A','B','C','D','E'];c=[0,0,1];B=bank(2,R,src,c,1)
    f,v,n,I=opt(B,[1]*7,c,2);assert (f,v)==(6,5)
    histcost=defaultdict(int)
    # Simple explicit optimal policy, independently derived from source logic.
    for r,X in B.items():
        # Query q2, q3, q5; use q0/q4 when A and D agree, else q1/q6.
        t=r[2];u=r[3];s=r[5]
        if t==s:
            z=r[0];k=4
            if z!=(t^u):z=t^r[4];k+=1
        else:z=r[1]^u^r[6];k=5
        assert {x[2] for x in X}=={z};histcost[k]+=1
    assert max(histcost)==v
    # One common cause (A and D) is now additionally admissible.
    B2=bank(2,R,src,c,1,extra=[(0,2,5)])
    assert opt(B2,[1]*7,c,2)[:2]==(None,None)
    collision=(1,0,1,0,0,1,0); assert B2[collision]>={(0,0,0),(0,0,1)}
    return dict(rows=R,sources=src,target=c,fixed=f,adaptive=v,minimax_states=n,winning_fixed=I,full_reports=len(B),explicit_policy_report_counts=dict(sorted(histcost.items())),common_cause=dict(affected=['A','D'],report=list(collision),states=[[0,0,0],[0,0,1]],full_reports=len(B2),guaranteed_plan=False))


def boundary():
    q=dict(p=3,A=[],b=[],c=[1,1],R=[[1,0],[0,1]],cost=[5,2],errors=1,sources=[[0,1,2],[1,3,4]])
    bad=[{'R':[[1,0],[1,0]]},{'c':[1,0]},{'sources':[[0,0,2],[1,3,4]]},{'history':[[0,1,1]]},{'history':[[0,0,1],[0,0,2]]}]
    for d in bad:
        try:a.plan({**q,**d})
        except (ValueError,AssertionError):pass
        else:raise AssertionError(d)
    r={**q,'history':[[0,0,0],[0,1,1],[0,2,2]]};C=a.plan(r);assert a.verify(r,C) and C['progress']['status']=='incompatible' and C['progress']['mismatch_lower']==2
    return dict(unsupported_rejected=len(bad),incompatible_report_checked=1)

if __name__=='__main__':
    print(json.dumps({'partial':partial_cases(),'mixed':mixed(),'boundary':boundary()},indent=2))
