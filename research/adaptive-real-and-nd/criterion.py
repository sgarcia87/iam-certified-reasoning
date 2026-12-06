"""Exact rational decision: six distinct real slopes, three pair sources,
heterogeneous nonnegative errors, at most one wholly faulty source.
A policy of at most five observations at radius r >= full-plan optimum?
Fourier-Motzkin elimination, strict inequalities preserved. Standard library.
"""
from fractions import Fraction as Q
from itertools import combinations, product
from math import gcd,lcm
from functools import reduce
N=tuple(range(6))
SOURCES=((0,1),(2,3),(4,5))

def clean(rows):
    # row: coefficients, RHS, strict. Normalise positive scale of LHS.
    best={}
    for a,b,strict in rows:
        a=tuple(map(Q,a));b=Q(b)
        if not any(a):
            if b<0 or (b==0 and strict):return None
            continue
        d=lcm(*(x.denominator for x in a));ai=tuple(int(x*d) for x in a)
        g=abs(reduce(gcd,ai));a=tuple(x//g for x in ai);b=b*d/g
        old=best.get(a)
        if old is None or b<old[0] or (b==old[0] and strict):best[a]=(b,strict)
    return [(a,b,s) for a,(b,s) in best.items()]

def eliminate(rows,j):
    if rows is None:return None
    P=[];M=[];Z=[]
    for a,b,s in rows:
        (P if a[j]>0 else M if a[j]<0 else Z).append((a,b,s))
    def remove(a):return a[:j]+a[j+1:]
    result=[(remove(a),b,s) for a,b,s in Z]
    for a,b,s in P:
        for c,d,t in M:
            h=-c[j];k=a[j]
            result.append((remove(tuple(h*x+k*y for x,y in zip(a,c))),h*b+k*d,s or t))
    return clean(result)

def project(rows,nkeep):
    rows=clean(rows)
    if rows is None:return None
    n=len(rows[0][0]) if rows else nkeep
    while n>nkeep:
        # choose elimination order minimizing cross product
        j=min(range(nkeep,n),key=lambda j:sum(a[j]>0 for a,b,s in rows)*sum(a[j]<0 for a,b,s in rows))
        rows=eliminate(rows,j);n-=1
        if rows is None:return None
    return rows

def interval(rows):
    if rows is None:return None
    lo=hi=None;lopen=hopen=False
    for a,b,s in rows:
        x=a[0]
        if x>0:
            z=b/x
            if hi is None or z<hi:hi,hopen=z,s
            elif z==hi:hopen|=s
        elif x<0:
            z=b/x
            if lo is None or z>lo:lo,lopen=z,s
            elif z==lo:lopen|=s
        else:raise AssertionError('zero row not cleaned')
    if lo is not None and hi is not None and (lo>hi or (lo==hi and (lopen or hopen))):return None
    return (lo,hi,lopen,hopen)

def intersect(a,b):
    if a is None or b is None:return None
    l,h,ls,hs=a;L,H,LS,HS=b
    if L is not None and (l is None or L>l):l,ls=L,LS
    elif l is not None and l==L:ls|=LS
    if H is not None and (h is None or H<h):h,hs=H,HS
    elif h is not None and h==H:hs|=HS
    if l is not None and h is not None and (l>h or (l==h and (ls or hs))):return None
    return (l,h,ls,hs)

def inside(t,intervals):
    return any((l is None or t>l or t==l and not ls) and (h is None or t<h or t==h and not hs) for l,h,ls,hs in intervals)

def full_radius(slopes,eps):
    return max((eps[i]+eps[j])/abs(slopes[i]-slopes[j]) for i,j in SOURCES)

def bad_poly(s,e,r,T,k,last,sign):
    # Variables [t,w,u,v,U,V]. First two reports in T are zero, third t, fourth w.
    I=tuple(T)+(k,);m=next(i for i in N if i not in I and i!=last);g=m^1
    bad=[i for i in range(3) if i!=g//2]
    rows=[]
    def band(a,b):rows.extend([(a,b,False),(tuple(-x for x in a),b,False)])
    for i in I:
        for j,source in enumerate(bad):
            if i//2==source:continue
            a=[0]*6
            if i==T[2]:a[0]=-1
            if i==k:a[1]=-1
            a[2+2*j]=1;a[3+2*j]=s[i]
            band(tuple(a),e[i])
    if last==g:band((0,0,1,s[g],-1,-s[g]),2*e[g])
    # sign*(V-v)>2r
    rows.append(((0,0,0,sign,0,-sign),-2*r,True))
    return project(rows,2)

def classify(slopes,eps,r,early_exit=True):
    s=tuple(map(Q,slopes));e=tuple(map(Q,eps));r=Q(r)
    assert len(s)==len(e)==6 and len(set(s))==6 and min(e)>=0 and r>=full_radius(s,e)
    ledger={}
    for T in combinations(N,3):
        choices={}
        for k in N:
            if k in T:continue
            last=[i for i in N if i not in T and i!=k];assert len(last)==2
            polys=[[bad_poly(s,e,r,T,k,l,sg) for sg in (-1,1)] for l in last]
            intervals=[]
            for a,b in product(*polys):
                if a is None or b is None:continue
                iv=interval(project(a+b,1))
                if iv is not None and iv not in intervals:intervals.append(iv)
            choices[k]=intervals
        common=[]
        for a,b,c in product(*choices.values()):
            iv=intersect(intersect(a,b),c)
            if iv is not None and iv not in common:common.append(iv)
        ledger[T]=(choices,common)
        if not common and early_exit:return True,T,ledger
    winning=[T for T,(choices,common) in ledger.items() if not common]
    return bool(winning),(winning[0] if winning else None),ledger

def sym_radius(slopes,eps):
    a=[abs(slopes[2*j]) for j in range(3)];ee=[eps[2*j] for j in range(3)]
    tau=full_radius(slopes,eps)
    return min(max(tau,(sum(ee)+ee[j])/(2*a[j])) for j in range(3))

if __name__=='__main__':
    import time
    for a in [(1,2,3),(3,4,5),(4,5,6),(5,6,7),(9,10,11),(2,3,4),(1,3,8)]:
        s=tuple(Q(i) for j in a for i in (-j,j));e=(Q(1),)*6;t=full_radius(s,e);upper=sym_radius(s,e)
        start=time.monotonic();win,T,L=classify(s,e,t,False)
        print(a,'tau',t,'block',upper,'at tau',win,'triple',T,'time',round(time.monotonic()-start,3),flush=True)
        if not win:
            assert classify(s,e,upper)[0]
            for r in [(t+upper)/2,upper-Q(1,1000)]:print(' ',r,classify(s,e,r)[0],flush=True)
