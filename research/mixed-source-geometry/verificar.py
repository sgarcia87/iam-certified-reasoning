"""All 4096 intermediate pair-fault families; exact finite minimax, prime fields.
The 3 within-source pairs and all singleton faults are mandatory. Each of the
12 cross-source pairs is independently optional. No probability assumptions.
"""
from itertools import combinations, product
from functools import lru_cache
from collections import Counter, defaultdict
import json, sys
N=6
PAIRS=list(combinations(range(N),2))
BASE=[(0,1),(2,3),(4,5)]
CROSS=[x for x in PAIRS if x not in BASE]
M=1<<len(CROSS)
ALL=(1<<M)-1
FLAGS=[sum(1<<j for j in range(M) if j>>i&1) for i in range(len(CROSS))]
SUPPORT={0:ALL,**{1<<i:ALL for i in range(N)}}
SUPPORT.update({(1<<a)|(1<<b):ALL for a,b in BASE})
SUPPORT.update({(1<<a)|(1<<b):flag for (a,b),flag in zip(CROSS,FLAGS)})

def solve(p,rows,target):
    assert len(rows)==N and all((a*d-b*c)%p for (a,b),(c,d) in combinations(rows+[target],2))
    states=list(product(range(p),repeat=2))
    truth=[tuple((a*x+b*y)%p for a,b in rows) for x,y in states]
    objectives=[(target[0]*x+target[1]*y)%p for x,y in states]
    @lru_cache(None)
    def basis(I):
        a,b=rows[I[0]];c,d=rows[I[1]];inv=pow((a*d-b*c)%p,-1,p)
        return d*inv,-b*inv,-c*inv,a*inv
    def canon(I,Y):
        if len(I)<3:return (0,)*len(I)
        a,b,c,d=basis(I);x=(a*Y[0]+b*Y[1])%p;y=(c*Y[0]+d*Y[1])%p
        z=tuple((v-rows[i][0]*x-rows[i][1]*y)%p for i,v in zip(I,Y))
        first=next((v for v in z if v),0)
        if first:
            inv=pow(first,-1,p);z=tuple(v*inv%p for v in z)
        return z
    @lru_cache(None)
    def terminal(I,Y):
        # bit j means that family j has at least two distinct possible target values.
        options=[0]*p
        for y,v in zip(truth,objectives):
            mask=sum(1<<i for i,a in zip(I,Y) if y[i]!=a)
            options[v]|=SUPPORT.get(mask,0)
        seen=amb=0
        for opt in options:
            amb|=seen&opt;seen|=opt
        return ALL^amb
    @lru_cache(None)
    def win(I,Y):
        # Winning family bitset within a total of 5 queries.
        ok=terminal(I,Y)
        if len(I)==5:return ok
        for i in range(N):
            if i in I:continue
            J=tuple(sorted(I+(i,))); j=J.index(i); valid=ALL
            for a in range(p):
                Z=Y[:j]+(a,)+Y[j:];valid&=win(J,canon(J,Z))
                if not valid:break
            ok|=valid
            if ok==ALL:break
        return ok
    wins=win((),())
    # All families need >=5 (contain within-source pairs), and <=6 (distance 5).
    assert wins&1 and not (wins>>(M-1)&1)
    assert all(not(wins>>j&1) or all(wins>>(j^(1<<i))&1 for i in range(len(CROSS)) if j>>i&1) for j in range(M))
    winning=[j for j in range(M) if wins>>j&1]
    maximal=[j for j in winning if all(not(wins>>(j|(1<<i))&1) for i in range(len(CROSS)) if not j>>i&1)]
    minimal=[j for j in range(M) if not(wins>>j&1) and all(wins>>(j^(1<<i))&1 for i in range(len(CROSS)) if j>>i&1)]
    return wins,dict(p=p,rows=rows,target=target,winning=len(winning),losing=M-len(winning),winning_by_added=dict(sorted(Counter(j.bit_count() for j in winning).items())),maximal_winning=maximal,minimal_losing=minimal,states=win.cache_info().currsize,terminal_states=terminal.cache_info().currsize)

def direct(p,rows,target,family,depth=5):
    """Independent unquotiented minimax over (state, allowed maximal fault mask) worlds."""
    X=list(product(range(p),repeat=2)); masks=[sum(1<<i for i in pair) for pair in BASE+[x for i,x in enumerate(CROSS) if family>>i&1]]
    Y=[tuple((a*x+b*y)%p for a,b in rows) for x,y in X];T=[(target[0]*x+target[1]*y)%p for x,y in X]
    worlds=[(j,m) for j in range(len(X)) for m in masks]; allworlds=(1<<len(worlds))-1
    obs=[[0]*p for _ in range(N)]; goal=[0]*p
    for w,(j,m) in enumerate(worlds):
        b=1<<w;goal[T[j]]|=b
        for i in range(N):
            for a in range(p):
                if (m>>i&1) or Y[j][i]==a:obs[i][a]|=b
    @lru_cache(None)
    def can(remaining,W,depth):
        if sum(bool(W&g) for g in goal)<=1:return True
        if not depth:return False
        return any(all(can(remaining^(1<<i),W&O,depth-1) for O in obs[i]) for i in range(N) if remaining>>i&1)
    result=can((1<<N)-1,allworlds,depth)
    return result,can.cache_info().currsize

def main():
    cases=[(7,[(1,i) for i in range(6)],(0,1)),(11,[(1,i) for i in range(6)],(0,1)),(13,[(1,i) for i in range(6)],(0,1)),(19,[(10,-1),(-1,0),(1,1),(1,2),(1,3),(1,4)],(0,1))]
    out=[]; bits=[]
    for p,r,t in cases:
        w,o=solve(p,r,t);bits.append(w);out.append(o); print('field',p,'winning',o['winning'],'states',o['states'],file=sys.stderr)
    # cross-check all boundary models, plus extremes, without symmetry for F7.
    check=sorted(set(out[0]['maximal_winning']+out[0]['minimal_losing']+[0,M-1])); independent=[]
    for j in check:
        w,n=direct(*cases[0],j);assert w==bool(bits[0]>>j&1),(j,w);independent.append((j,w,n))
    extra=(11,[(1,i) for i in (0,1,2,3,5,7)],(0,1))
    b,extra_out=solve(*extra); print('field 11 alternate winning',extra_out['winning'],file=sys.stderr)
    witness=2364
    assert bits[1]>>witness&1 and not(b>>witness&1)
    da=direct(*cases[1],witness);db=direct(*extra,witness)
    assert da[0] and not db[0]
    baseline=[]
    for case in cases+[extra]:
        d=direct(*case,0,depth=4);assert not d[0]
        baseline.append((case[0],d[1]))
    print(json.dumps(dict(cross_pairs=CROSS,models=M,cases=out,disagreements_vs_F7=[(bits[0]^b).bit_count() for b in bits],independent=independent,extra_case=extra_out,same_field_disagreements=(bits[1]^b).bit_count(),same_field_witness=dict(family=witness,A=da,B=db),baseline_four_query_lower=baseline),indent=2))
if __name__=='__main__':main()
