"""Fixed plans for explicitly enumerated, possibly overlapping failure masks."""
from itertools import combinations, combinations_with_replacement
from math import isqrt
from robusto import solve, rowcomb, dot

def maximal(sets):
    top=[]
    for s in sorted(set(sets),key=lambda s:(-len(s),tuple(sorted(s)))):
        if not any(s<=t for t in top):top.append(s)
    return top

def masks(n,fail):
    if not fail or len(fail)>64:
        raise ValueError('indicar entre 1 y 64 escenarios permitidos')
    if any(type(i) is not int or not 0<=i<n for s in fail for i in s):
        raise ValueError('índice de escenario inválido')
    return maximal(frozenset(s) for s in fail)

def validate(p,A,b,c,R):
    if type(p) is not int or not 2<=p<=65521 or any(p%i==0 for i in range(2,isqrt(p)+1)):
        raise ValueError('cuerpo primo fuera del alcance')
    if len(A)!=len(b) or not c or len(R)>512 or any(len(r)!=len(c) for r in A+R):
        raise ValueError('dimensiones')
    if any(type(x) is not int for x in b+c+[v for r in A+R for v in r]):
        raise ValueError('datos no enteros')

def analyze(p,A,b,c,R,fail,cost=None):
    """Test full catalog; if feasible, optimize exactly only until 12 rows."""
    validate(p,A,b,c,R)
    F=masks(len(R),fail)
    w=[1]*len(R) if cost is None else cost
    if len(w)!=len(R) or any(type(x) is not int or x<0 for x in w):raise ValueError('costes inválidos')
    x=solve(A,b,len(c),p)
    if x is None:
        l=solve([[row[j] for row in A] for j in range(len(c))]+[b],[0]*len(c)+[1],len(A),p)
        return dict(status='inconsistente',coefficients=l)
    U= {s|t:(s,t) for s,t in combinations_with_replacement(F,2)}
    D=maximal(U)
    def fixed(S):
        Q=frozenset(S)
        local=maximal(Q&u for u in D)
        W=[]
        for u in local:
            K=sorted(Q-u);B=A+[R[j] for j in K]
            l=rowcomb(B,c,p)
            if l is None:
                h=solve(B+[c],[0]*len(B)+[1],len(c),p)
                s,t=next(pair for union,pair in U.items() if u<=union)
                x2=[(a+v)%p for a,v in zip(x,h)]
                y=[dot(R[i],x2 if i in s else x,p) for i in S]
                return dict(status='imposible',indices=list(S),models=[x,x2],report=y,allowed_masks=[sorted(s),sorted(t)])
            W.append(dict(removed=sorted(u),coefficients=l))
        return dict(status='factible',indices=list(S),cost=sum(w[i] for i in S),witnesses=W)
    full=fixed(tuple(range(len(R))))
    if full['status']=='imposible':return full
    if len(R)>12:return full
    for k in range(len(R)+1):
        for S in sorted(combinations(range(len(R)),k),key=lambda S:(sum(w[i] for i in S),S)):
            z=fixed(S)
            if z['status']=='factible':return dict(z,status='optimo')
    raise AssertionError('unreachable')

def decode(p,A,b,c,R,fail,indices,y):
    validate(p,A,b,c,R)
    if len(y)!=len(indices) or len(set(indices))!=len(indices) or any(type(i) is not int or not 0<=i<len(R) for i in indices) or any(type(i) is not int for i in y):
        raise ValueError('lectura')
    reps={}
    F=maximal(s&frozenset(indices) for s in masks(len(R),fail))
    branches=[]
    for s in F:
        K=[(i,r) for i,r in zip(indices,y) if i not in s]
        B=A+[R[i] for i,r in K];b2=b+[r for i,r in K]
        x=solve(B,b2,len(c),p)
        if x is None:
            l=solve([[row[j] for row in B] for j in range(len(c))]+[b2],[0]*len(c)+[1],len(B),p)
            branches.append(dict(mask=sorted(s),kind='conflict',coefficients=l))
            continue
        v=dot(c,x,p);reps[v]=x
        l=rowcomb(B,c,p)
        if l is None:
            h=solve(B+[c],[0]*len(B)+[1],len(c),p)
            reps[(v+1)%p]=[(a+u)%p for a,u in zip(x,h)]
        else:
            branches.append(dict(mask=sorted(s),kind='value',coefficients=l))
        if len(reps)>1:return dict(status='ambiguo',models=dict(list(reps.items())[:2]))
    if not reps:return dict(status='incompatible',branches=branches)
    v,x=next(iter(reps.items()))
    return dict(status='identificado',value=v,model=x,branches=branches)
