"""Experimental fixed-plan observability under adversarial symbol substitutions."""
from itertools import combinations
from math import isqrt

def validate(p,A,b,c,R,t):
    if type(p) is not int or p<2 or any(p%i==0 for i in range(2,isqrt(p)+1)):
        raise ValueError('p debe ser primo')
    if type(t) is not int or not 0<=t<=2 or len(R)>12:
        raise ValueError('prototipo: 0–2 fallos y hasta 12 lecturas')
    if len(A)!=len(b) or not c or any(len(r)!=len(c) for r in A+R):
        raise ValueError('dimensiones')
    if any(type(x) is not int for x in b+c+[v for r in A+R for v in r]):
        raise ValueError('entradas enteras')

def dot(a,b,p):
    return sum(x*y for x,y in zip(a,b))%p

def solve(rows,b,n,p):
    """One particular solution of a finite-field system, or None."""
    M=[[v%p for v in a]+[y%p] for a,y in zip(rows,b)]
    piv=[]
    for j in range(n):
        k=next((k for k in range(len(piv),len(M)) if M[k][j]),None)
        if k is None:continue
        i=len(piv);M[i],M[k]=M[k],M[i]
        u=pow(M[i][j],-1,p);M[i]=[u*v%p for v in M[i]]
        for k,r in enumerate(M):
            if k!=i and r[j]:
                a=r[j];M[k]=[(x-a*y)%p for x,y in zip(r,M[i])]
        piv.append(j)
    if any(r[-1] for r in M[len(piv):]):return None
    x=[0]*n
    for i,j in enumerate(piv):x[j]=M[i][-1]
    return x

def rowcomb(rows,c,p):
    return solve([[a[j] for a in rows] for j in range(len(c))],c,len(rows),p)

def deletions(S,k):
    for D in combinations(S,min(k,len(S))):
        yield D, [i for i in S if i not in D]

def plan(p,A,b,c,R,t,cost=None):
    validate(p,A,b,c,R,t)
    w=[1]*len(R) if cost is None else cost
    if len(w)!=len(R) or any(type(x) is not int or x<0 for x in w):raise ValueError('costes inválidos')
    x=solve(A,b,len(c),p)
    if x is None:return dict(status='inconsistente')
    def assess(S):
        witnesses=[]
        for D,K in deletions(S,2*t):
            B=A+[R[i] for i in K];l=rowcomb(B,c,p)
            if l is None:
                h=solve(B+[c],[0]*len(B)+[1],len(c),p)
                return None,dict(omitted=list(D),x=x,x2=[(a+u)%p for a,u in zip(x,h)])
            witnesses.append(dict(omitted=list(D),coefficients=l))
        return witnesses,None
    for k in range(len(R)+1):
        for S in sorted(combinations(range(len(R)),k),key=lambda S:(sum(w[i] for i in S),S)):
            W,H=assess(S)
            if W is not None:return dict(status='plan',indices=list(S),cost=sum(w[i] for i in S),witnesses=W)
    return dict(status='imposible',collision=H)

def compatible(p,A,b,c,R,y,t):
    validate(p,A,b,c,R,t)
    if len(y)!=len(R) or any(type(x) is not int for x in y):raise ValueError('lectura')
    reps={}
    for D,K in deletions(list(range(len(R))),t):
        B=A+[R[i] for i in K]; values=b+[y[i] for i in K]
        x=solve(B,values,len(c),p)
        if x is None:continue
        v=dot(c,x,p);reps[v]=x
        h=solve(B+[c],[0]*len(B)+[1],len(c),p)
        if h is not None:
            reps[(v+1)%p]=[(a+u)%p for a,u in zip(x,h)]
        if len(reps)>1:return dict(status='ambiguo',models=reps)
    if not reps:return dict(status='incompatible')
    v,x=next(iter(reps.items()))
    return dict(status='identificado',value=v,model=x)
