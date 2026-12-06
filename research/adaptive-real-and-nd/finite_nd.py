"""Projective criterion for n=d+4 distinct evaluation probes over prime F_p.
Target is leading coefficient, errors supported in one allowed pair/singleton.
Exactly classifies budget n-1 for any such pair family; the mandatory disjoint
pairs yield the lower bound n-2 impossible for the configurations tested.
"""
from itertools import combinations,product
from functools import lru_cache
from collections import defaultdict
from math import prod

def flags_for(n,base,cross):
    M=1<<len(cross);ALL=(1<<M)-1
    flags={x:ALL for x in base}
    for i,x in enumerate(cross):
        block=1<<i
        # periodic pattern: blocks of zeros and ones. Geometric sum.
        flags[x]=((1<<block)-1)*(ALL//((1<<(2*block))-1))<<block
    return M,ALL,flags

def setup(p,slopes,d):
    n=len(slopes);assert n==d+4 and len(set(x%p for x in slopes))==n
    @lru_cache(None)
    def coeff(B,k):
        # Lagrange interpolation weights predicting y_k from the d basis reports.
        return tuple(prod((slopes[k]-slopes[j])%p for j in B if j!=i)*pow(prod((slopes[i]-slopes[j])%p for j in B if j!=i)%p,-1,p)%p for i in B)
    def residual(I,y):
        B=I[:d];r=tuple((y[k]-sum(c*y[i] for i,c in zip(B,coeff(B,k))))%p for k in I[d:]);return r
    def line(v):
        z=next((x for x in v if x),0)
        return tuple(x*pow(z,-1,p)%p for x in v) if z else None
    return residual,line

def geometry(p,s,d,base,cross):
    n=len(s);N=tuple(range(n));M,ALL,flags=flags_for(n,base,cross);res,line=setup(p,s,d)
    traps={};directions=0
    for I in combinations(N,n-2):
        B=[]
        for k in sorted(set(N)-set(I)):
            J=tuple(sorted(I+(k,)));D=defaultdict(int)
            for G in combinations(J,d-1):
                R=tuple(i for i in J if i not in G)
                for E in combinations(R,2):
                    F=tuple(i for i in R if i not in E)
                    if E>F:continue
                    flag=flags.get(E,0)&flags.get(F,0)
                    if not flag:continue
                    y={i:prod((s[i]-s[g])%p for g in G)%p if i in E else 0 for i in I}
                    L=line(res(I,y));assert L is not None
                    directions+=1;D[L]|=flag
            B.append(D)
        a,b=B;traps[I]={v:a[v]&b[v] for v in a.keys()&b.keys() if a[v]&b[v]}
    win=0;triples={}
    for T in combinations(N,d+1):
        w0=w1=0
        for k in sorted(set(N)-set(T)):
            I=tuple(sorted(T+(k,)));ker=line(res(I,{i:int(i==k) for i in I}));assert ker is not None
            A=traps[I];b0=A.get(ker,0);b1=0
            for v,w in A.items():
                if v!=ker:b1|=w
            w0|=ALL^b0;w1|=ALL^b1
        triples[T]=(w0,w1);win|=w0&w1
    return win,directions

def reference(p,s,d,base,cross):
    """Independent state enumeration and exact finite minimax on normalized reports."""
    n=len(s);N=tuple(range(n));M,ALL,flags=flags_for(n,base,cross)
    supports={0:ALL,**{1<<i:ALL for i in N}}
    supports.update({(1<<i)|(1<<j):b for (i,j),b in flags.items()})
    states=list(product(range(p),repeat=d));Y=[tuple(sum(a*pow(k,j,p) for j,a in enumerate(x))%p for k in s) for x in states];target=[x[-1] for x in states]
    # Independent canonicalization via a generic inverse Vandermonde matrix.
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
        opt=[0]*p
        for report,v in zip(Y,target):
            mask=sum(1<<i for i,a in zip(I,y) if report[i]!=a)
            opt[v]|=supports.get(mask,0)
        seen=amb=0
        for o in opt:amb|=seen&o;seen|=o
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
    v=win((),());return v,win.cache_info().currsize

def case(p,s,d,reference_check=True):
    n=len(s);base=tuple((i,i+1) for i in range(0,n-1,2));cross=tuple(x for x in combinations(range(6),2) if x not in base)
    a,dirs=geometry(p,s,d,base,cross)
    b,states=reference(p,s,d,base,cross) if reference_check else (None,None)
    if b is not None:assert a==b,(p,s,(a^b).bit_count())
    return dict(p=p,slopes=s,d=d,n=n,mandatory=base,optional=cross,families=1<<len(cross),saving_one=a.bit_count(),directions=dirs,reference_states=states,reference_checked=reference_check),a

if __name__=='__main__':
    import json,sys,time
    cases=[(7,tuple(range(7)),3,True),(7,(0,1,2,4,3,5,6),3,True),(11,tuple(range(7)),3,True),(11,tuple(range(8)),4,False),(11,(0,1,2,4,3,5,6,7),4,False)]
    out=[];bits=[]
    for p,s,d,test in cases:
        start=time.monotonic();rec,v=case(p,s,d,test);out.append(rec);bits.append(v);print(rec,'seconds',round(time.monotonic()-start,2),file=sys.stderr,flush=True)
    print(json.dumps(dict(cases=out,d3_reassignment_disagreements=(bits[0]^bits[1]).bit_count(),d4_reassignment_disagreements=(bits[3]^bits[4]).bit_count(),d3_witness=next((i for i in range(4096) if bits[0]>>i&1 and not(bits[1]>>i&1)),None)),indent=2))
