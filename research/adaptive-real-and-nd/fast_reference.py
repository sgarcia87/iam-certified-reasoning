"""State-bitset control; exact enumeration of polynomial states, not collisions.
The report normalization uses the generic inverse from the existing reference,
not the projective criterion. Supports are allowed supersets of discrepancies.
"""
from finite_nd import *
import json,time,sys

def fast_reference(p,s,d,base,cross):
    n=len(s);N=tuple(range(n));M,ALL,flags=flags_for(n,base,cross)
    supports=[((),ALL)]+[((i,),ALL) for i in N]+list(flags.items())
    # Generate all p^d states and exact healthy-read/target bitsets.
    observations=[[0]*p for i in N];goal=[0]*p;states=0
    for z in product(range(p),repeat=d):
        v=1<<states;states+=1;goal[z[-1]]|=v
        for i,k in enumerate(s):observations[i][sum(a*pow(k,j,p) for j,a in enumerate(z))%p]|=v
    universe=(1<<states)-1
    @lru_cache(None)
    def inv(B):
        A=[[pow(s[i],j,p) for j in range(d)]+[int(k==j) for j in range(d)] for k,i in enumerate(B)]
        for j in range(d):
            k=next(k for k in range(j,d) if A[k][j]);A[j],A[k]=A[k],A[j];z=pow(A[j][j],-1,p);A[j]=[z*x%p for x in A[j]]
            for k in range(d):
                if k!=j:
                    z=A[k][j];A[k]=[(x-z*y)%p for x,y in zip(A[k],A[j])]
        return [r[d:] for r in A]
    def canon(I,y):
        if len(I)<=d:return (0,)*len(I)
        x=[sum(a*b for a,b in zip(row,y[:d]))%p for row in inv(I[:d])]
        z=tuple((a-sum(b*pow(s[i],j,p) for j,b in enumerate(x)))%p for i,a in zip(I,y));k=next((x for x in z if x),0)
        return tuple(v*pow(k,-1,p)%p for v in z) if k else z
    @lru_cache(None)
    def terminal(I,y):
        opts=[0]*p
        # All states consistent with the healthy measurements for each support.
        for E,F in supports:
            W=universe
            for i,a in zip(I,y):
                if i not in E:W&=observations[i][a]
                if not W:break
            if W:
                for v,g in enumerate(goal):
                    if W&g:opts[v]|=F
        seen=amb=0
        for o in opts:amb|=seen&o;seen|=o
        return ALL^amb
    @lru_cache(None)
    def win(I,y):
        result=terminal(I,y)
        if len(I)==n-1:return result
        for k in set(N)-set(I):
            J=tuple(sorted(I+(k,)));j=J.index(k);w=ALL
            for a in range(p) if len(J)>d else (0,):
                w&=win(J,canon(J,y[:j]+(a,)+y[j:]))
                if not w:break
            result|=w
            if result==ALL:break
        return result
    v=win((),());return v,win.cache_info().currsize,states

if __name__=='__main__':
    out=[];bits=[]
    cases=[(7,tuple(range(7)),3,True),(7,(0,1,2,4,3,5,6),3,True),(11,tuple(range(8)),4,False),(11,(0,1,2,4,3,5,6,7),4,False)]
    for p,s,d,full in cases:
        n=len(s);base=tuple((i,i+1) for i in range(0,n-1,2));cross=tuple(x for x in combinations(range(n if full else 6),2) if x not in base)
        start=time.monotonic();a,dirs=geometry(p,s,d,base,cross);b,states,num=fast_reference(p,s,d,base,cross);assert a==b
        rec=dict(p=p,slopes=s,d=d,n=n,mandatory=base,optional=cross,families=1<<len(cross),saving_one=a.bit_count(),directions=dirs,reference_histories=states,enumerated_states=num);out.append(rec);bits.append(a);print(rec,'seconds',round(time.monotonic()-start,3),file=sys.stderr,flush=True)
    print(json.dumps(dict(cases=out,disagreements_d3=(bits[0]^bits[1]).bit_count(),disagreements_d4=(bits[2]^bits[3]).bit_count()),indent=2))
