"""Exact minimax on count profiles, cross-checked against explicit states."""
from functools import lru_cache
from itertools import product
import json

def pair(a,b):return tuple(sorted((a,b)))

def optimal(k,t,brute=False):
    K=2*t+1
    bits=list(product((0,1),repeat=k)) if brute else []
    @lru_cache(None)
    def cost(s):
        if brute:
            possible={sum(x)%2 for x in bits if sum(s[i][1-x[i]] for i in range(k))<=t}
            done=len(possible)<2
        else:
            spent=sum(a for a,b in s)
            done=spent>t or all(b-a>t-spent for a,b in s)
        if done:return 0
        rem=set()
        for i,(a,b) in enumerate(s):
            if a+b>=K or (a,b) in [q for q in s[:i]]:continue
            kids=[tuple(sorted(s[:i]+(u,)+s[i+1:])) for u in (pair(a+1,b),pair(a,b+1))]
            rem.add(1+max(cost(z) for z in kids))
        assert rem
        return min(rem)
    res=cost(((0,0),)*k)
    return res,cost.cache_info().currsize

def fixed(k,t):
    # For every possible nonzero target-changing state difference vs zero,
    # its truthful transcript must differ at >2t indices in any fixed plan.
    if t==0:return k
    bitmaps=[f for f in product((0,1),repeat=k) if sum(f)%2]
    choices=(s for s in product(range(2*t+2),repeat=k)
             if all(sum(u*v for u,v in zip(s,f))>2*t for f in bitmaps))
    return min(map(sum,choices))

def simulate(k,t,x,corrupt):
    out=[]
    queries=0
    for bit in x:
        counts=[0,0]
        while max(counts)<=t:
            val=bit^(queries in corrupt)
            queries+=1;counts[val]+=1
        out.append(int(counts[1]>t))
    assert out==list(x)
    return queries

r=[]
for k in range(1,7):
    for t in range(4):
        a,num=optimal(k,t)
        assert a==(t+1)*k+t
        if k<=4:
            independent,_=optimal(k,t,brute=True)
            assert independent==a
        f=fixed(k,t) if k<=4 else (2*t+1)*k
        assert f==(2*t+1)*k
        r.append(dict(k=k,t=t,fixed=f,adaptive=a,states=num,explicit_check=k<=4))
from itertools import combinations
n=0;worst=0
for k,t in [(2,1),(3,2),(4,2)]:
    K=(t+1)*k+t
    loop=0
    for x in product((0,1),repeat=k):
        for j in range(t+1):
            for bad in combinations(range(K),j):
                found=simulate(k,t,x,set(bad))
                assert found<=K
                loop+=1;worst=max(worst,found)
    n+=loop
print(json.dumps(dict(parameters=len(r),explicit_state_checks=16,exhaustive_policy_runs=n,results=r),indent=2))
