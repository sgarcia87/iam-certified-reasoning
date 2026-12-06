"""Independent minimax on complete transcripts; direct finite-state report checks."""
from pathlib import Path
from itertools import product,combinations
from functools import lru_cache
from copy import deepcopy
import random,json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'modules/m01'))
import adaptive_repeats as a


def reports(k,p,e,model):
    K=2*e+1;N=k*K
    # Enumerate maximal masks, allowing unchanged values inside each mask.
    if model=='individual_substitutions':masks=list(combinations(range(N),e))
    else:masks=[tuple(i*K+s for i in range(k) for s in ss) for ss in combinations(range(K),e)]
    out={}
    for x in product(range(p),repeat=k):
        truth=[x[i] for i in range(k) for _ in range(K)];label=sum(x)%p
        for mask in masks:
            for z in product(range(p),repeat=len(mask)):
                r=truth.copy()
                for i,v in zip(mask,z):r[i]=v
                r=tuple(r)
                if r in out:assert out[r]==label
                out[r]=label
    return out


def minimax(k,p,e,model,weights):
    K=2*e+1;N=k*K;rr=reports(k,p,e,model);words=list(rr);cost=[weights[i//K] for i in range(N)]
    groups=[0]*p;branches=[[0]*p for _ in range(N)]
    for l,r in enumerate(words):
        bit=1<<l;groups[rr[r]]|=bit
        for j,v in enumerate(r):branches[j][v]|=bit
    full=(1<<len(words))-1
    def terminal(s):return sum(bool(s&g) for g in groups)<=1
    @lru_cache(None)
    def visit(s,mask):
        if terminal(s):return 0
        vals=[]
        for j in range(N):
            if mask>>j&1:
                kids=[s&g for g in branches[j] if s&g]
                vals.append(cost[j]+max(visit(x,mask^(1<<j)) for x in kids))
        assert vals;return min(vals)
    w=visit(full,(1<<N)-1)
    # Fixed optimum independently: all projections of full valid transcripts.
    fixed=None
    for mask in range(1<<N):
        cols=[j for j in range(N) if mask>>j&1];c=sum(cost[j] for j in cols)
        if fixed is not None and c>=fixed:continue
        labels={}
        for r,v in rr.items():
            q=tuple(r[j] for j in cols)
            if q in labels and labels[q]!=v:break
            labels[q]=v
        else:fixed=c
    return fixed,w,visit.cache_info().currsize,len(words)


def problem(k,p,e,model,w):
    return dict(p=p,A=[],b=[],c=[1]*k,R=[[int(i==j) for j in range(k)] for i in range(k)],cost=w,errors=e,fault_model=model)


def direct_cost(H,x,model):
    mismatches=[s for i,s,v in H if x[i]!=v]
    return len(mismatches) if model=='individual_substitutions' else len(set(mismatches))


def finite_checks():
    rng=random.Random(6061942);results=[]
    patterns=[(k,2,e) for k in range(1,5) for e in range(2) if k*(2*e+1)<=9]
    patterns += [(k,2,2) for k in (1,2)]+[(k,3,e) for k in (1,2) for e in (0,1)]+[(1,3,2),(1,2,3)]
    for model in a.MODELS:
        for k,p,e in patterns:
            for _ in range(2):
                w=[rng.randint(1,11) for _ in range(k)];q=problem(k,p,e,model,w)
                C=a.plan(q);assert a.verify(q,C)
                f,v,n,full=minimax(k,p,e,model,w)
                assert (C['fixed_cost'],C['minimum_worst'])==(f,v),(q,f,v,C)
                results.append(dict(model=model,k=k,p=p,e=e,costs=w,fixed=f,adaptive=v,states=n,full_reports=full))
    return results


def replay_checks():
    rng=random.Random(6061943);nr=nprefix=mut=0;worst={};exclusions=0
    for model in a.MODELS:
        for k,p,e in [(2,2,1),(3,2,1),(2,2,2),(2,3,1),(3,3,1),(2,5,1)]:
            q=problem(k,p,e,model,[5+i*2 for i in range(k)]);K=2*e+1;states=list(product(range(p),repeat=k));C=a.plan(q);maxcost=0
            # Each distinct admissible COMPLETE report, not only reports on a chosen path.
            for r,label in reports(k,p,e,model).items():
                H=[]
                while True:
                    P={**q,'history':H};Z=a.plan(P);assert a.verify(P,Z);pr=Z['progress'];nprefix+=1
                    ds=[(direct_cost(H,x,model),x) for x in states];mn=min(d for d,x in ds);compat=[x for d,x in ds if d<=e]
                    assert mn==pr['mismatch_lower'] and compat and all(all(x[i]==v for i,v in pr['confirmed']) for x in compat)
                    if pr['status']=='identified':
                        assert pr['value']==label and {sum(x)%p for x in compat}=={label}
                        nr+=1;exclusions+=bool(pr['excluded_sources']);maxcost=max(maxcost,pr['spent']);assert pr['spent']<=C['minimum_worst'];break
                    assert pr['status']=='awaiting';i,s=pr['next_slot'];H=H+[[i,s,r[i*K+s]]]
                if rng.randrange(4)==0:
                    Z=deepcopy(Z);Z['progress']['value']=(label+1)%p;assert not a.verify(P,Z);mut+=1
            assert maxcost==C['minimum_worst'],(q,maxcost,C)
            worst[f'{model}:{k}:{p}:{e}']=maxcost
    return nr,nprefix,mut,worst,exclusions


def affine_checks():
    rng=random.Random(6061944);n=mut=0
    for _ in range(300):
        p=rng.choice([2,3,5,7,19]);k=rng.randint(1,4);m=rng.randint(0,2);dim=k+m+1
        # Triangular independent rows, plus one unobserved nuisance dimension.
        rows=[[0]*i+[1]+[rng.randrange(p) for _ in range(dim-i-1)] for i in range(k+m)]
        A=rows[:m];R=rows[m:];x=[rng.randrange(p) for _ in range(dim)];b=[sum(v*u for v,u in zip(r,x))%p for r in A];lam=[rng.randrange(p) for _ in A];mu=[rng.randrange(1,p) for _ in R];c=[sum(t*r[j] for t,r in zip(lam+mu,A+R))%p for j in range(dim)]
        e=rng.randint(0,3);model=rng.choice(a.MODELS);w=[rng.randint(1,11) for _ in R]
        q=dict(p=p,A=A,b=b,c=c,R=R,cost=w,errors=e,fault_model=model)
        K=2*e+1;truth=[sum(v*u for v,u in zip(r,x))%p for r in R];bad=rng.sample(list(range(k*K if model==a.MODELS[0] else K)),e);H=[]
        while True:
            P={**q,'history':H};C=a.plan(P);assert a.verify(P,C);pr=C['progress']
            if pr['status']=='identified':break
            assert pr['status']=='awaiting';i,s=pr['next_slot'];y=truth[i];index=i*K+s if model==a.MODELS[0] else s
            if index in bad:y=(y+rng.randrange(1,p))%p
            H=H+[[i,s,y]]
        assert pr['value']==sum(v*u for v,u in zip(c,x))%p and pr['spent']<=C['minimum_worst'];n+=1
        for field in ('minimum_worst','fixed_cost','offset'):
            D=deepcopy(C);D[field]+=1;assert not a.verify(P,D);mut+=1
        D=deepcopy(C);D['directions'][0][0]+=p;assert not a.verify(P,D);mut+=1
        D=deepcopy(C);D['progress']['spent']+=1;assert not a.verify(P,D);mut+=1
    q=problem(1,3,1,'individual_substitutions',[1]);q['history']=[[0,0,0],[0,1,1],[0,2,2]];C=a.plan(q);assert a.verify(q,C) and C['progress']['status']=='incompatible' and C['progress']['mismatch_lower']==2
    rejected=0
    for q in [dict(problem(2,2,1,a.MODELS[0],[1,1]),R=[[1,0],[1,0]]),dict(problem(2,2,1,a.MODELS[0],[1,1]),c=[1,0]),dict(problem(2,2,1,a.MODELS[0],[1,1]),A=[[1,0]],b=[1]),dict(problem(2,2,1,a.MODELS[0],[1,1]),history=[[1,0,0]]),dict(problem(2,2,1,a.MODELS[0],[1,1]),fault_model='overlap')]:
        try:a.plan(q)
        except ValueError:rejected+=1
        else:raise AssertionError(q)
    return n,mut,rejected

if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'all'
    result={}
    if mode in ('all','minimax'):
        cases=finite_checks();result.update(minimax_cases=len(cases),minimax_states=sum(c['states'] for c in cases),cases=cases)
    if mode in ('all','replay'):
        n,p,m,w,e=replay_checks();result.update(full_reports=n,verified_prefixes=p,mutations=m,worst_costs=w,source_exclusion_runs=e)
    if mode in ('all','affine'):
        n,m,r=affine_checks();result.update(affine_cases=n,affine_mutations=m,invalid_scope_rejected=r,incompatible_control=True)
    print(json.dumps(result,indent=2))
