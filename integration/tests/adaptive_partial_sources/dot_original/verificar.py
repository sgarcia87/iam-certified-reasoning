"""Exact minimax on finite reports, and full replay for the lemniscatic F19 pair."""
from functools import lru_cache
from itertools import product,combinations
import json

def weighted(w,f):
    w=sorted(w,reverse=True)
    return (f+1)*sum(w)+f*max(v-sum(w[i+1:]) for i,v in enumerate(w))

def exact(q,m,w,f):
    """Two independent routes: fixed-support collisions and report minimax."""
    k=len(w);N=k*m
    states=list(product(range(q),repeat=k))
    pairs=[tuple(a!=b for a,b in zip(x,y)) for x,y in combinations(states,2) if sum(x)%q!=sum(y)%q]
    fixed=min(sum(w[i//m] for i in S)
              for j in range(N+1) for S in combinations(range(N),j)
              if all(len({i%m for i in S if h[i//m]})>2*f for h in pairs))
    @lru_cache(None)
    def visit(hist):
        positions=[(i,y) for i,y in enumerate(hist) if y<q]
        options=set()
        for x in states:
            D={i%m for i,y in positions if y!=x[i//m]}
            if len(D)<=f: options.add(sum(x)%q)
            if len(options)>1:break
        if len(options)<2:return 0
        return min(w[i//m]+max(visit(hist[:i]+(a,)+hist[i+1:]) for a in range(q))
                   for i in range(N) if hist[i]==q)
    value=visit((q,)*N)
    return fixed,value,visit.cache_info().currsize

def policy(table,w,f):
    k=len(w);m=len(table);E=f;remaining=set(range(m));total=0
    values=[None]*k; log=[]
    for i in sorted(range(k),key=lambda j:-w[j]):
        seen={};T=[]
        for s in sorted(remaining):
            a=table[s][i];T.append((s,a));total+=w[i];seen[a]=seen.get(a,0)+1
            if seen[a]==E+1:break
        else: raise AssertionError('budget/model inconsistent')
        bad={s for s,b in T if b!=a}
        log.append((i,E,a,tuple(T),tuple(sorted(bad))))
        E-=len(bad);remaining-=bad;values[i]=a
    return values,total,log

cases=[]
for q,m,k,f in [(2,3,2,1),(3,3,2,1),(2,3,3,1),(2,5,2,2),(2,4,2,1),(3,3,1,1),(2,5,1,2),(2,2,3,0)]:
    wcases=[[1]*k,[1+2*i for i in range(k)]]
    for w in wcases:
        fixed,adaptive,num=exact(q,m,w,f)
        assert fixed==(2*f+1)*sum(w) and adaptive==weighted(w,f)
        cases.append(dict(q=q,m=m,k=k,f=f,w=w,fixed=fixed,adaptive=adaptive,states=num))

worst=0;worst2=0;n=0
for u,v in product(range(19),repeat=2):
    a,b=(10*u-v)%19,(-u)%19
    # Clean world, plus all reports from a chosen faulty source.
    for source,pair in [(-1,None)]+[(s,t) for s in range(3) for t in product(range(19),repeat=2) if t!=(a,b)]:
        T=[(a,b)]*3
        if source!=-1:T[source]=pair
        values,cost,log=policy(T,[5,2],1)
        assert (-values[0]-10*values[1])%19==v
        worst=max(worst,cost)
        _,cost,_=policy(T,[1,1],1);worst2=max(worst2,cost)
        n+=1
assert (worst,worst2)==(17,5)
x,cost,trace=policy([(8,3),(9,17),(9,17)],[5,2],1)
assert x==[9,17] and (-x[0]-10*x[1])%19==11
print(json.dumps(dict(minimax_cases=len(cases),memoized_states=sum(r['states'] for r in cases),
mod19=dict(full_fault_scenarios=n,fixed_cost=21,adaptive_cost=worst,fixed_reads=6,adaptive_reads=worst2,example_cost=cost,trace=trace),cases=cases),indent=2))
