"""M2: local algebraic observability certificates. Standard library only.
All polynomial claims refer to the difference of two candidate polynomials
in the specified class. Equality of observations is assumed, not inferred.
"""
from itertools import combinations
from math import comb, gcd, isqrt, lcm


def prime(p):
    return type(p) is int and p >= 2 and all(p%d for d in range(2,isqrt(p)+1))


def validate(s):
    p,n,D,g=(s[k] for k in ('p','n','D','g'))
    if not prime(p) or p>100000 or not 1<=n<=4 or not 0<=D<=200 or not 1<=g<=200:
        raise ValueError('unsupported domain')
    if comb(D+n,n)>250000: raise ValueError('basis limit')
    if not isinstance(s['constant_fixed'],bool): raise ValueError('constant flag')
    if len(set(s['axes']))!=len(s['axes']) or any(not 0<=i<n for i in s['axes']): raise ValueError('axes')
    for i,k in s['derivatives']:
        if not 0<=i<n or not 1<=k<=D+1: raise ValueError('derivative order')
    for a in s.get('coefficients',[]):
        if len(a)!=n or any(type(x) is not int or x<0 for x in a): raise ValueError('coefficient')
    q=s.get('query')
    if q is not None and (len(q)!=n or any(type(x) is not int or x<0 for x in q)): raise ValueError('query')


def compositions(t,n):
    if n==1: yield (t,);return
    for a in range(t+1):
        for b in compositions(t-a,n-1): yield (a,)+b


def basis(s):
    fixed=set(map(tuple,s.get('coefficients',[])))
    for t in range(0,s['D']+1,s['g']):
        if t==0 and s['constant_fixed']: continue
        for a in compositions(t,s['n']):
            if all(a[i]>0 for i in s['axes']) and a not in fixed: yield a


def hasse(a,k,p):
    # Lucas' theorem; avoids constructing large binomial coefficients.
    v=1
    while k:
        x,y=a%p,k%p
        if y>x:return 0
        v=v*comb(x,y)%p
        a//=p;k//=p
    return v


def kernel(s):
    return [a for a in basis(s) if all(hasse(a[i],k,s['p'])==0 for i,k in s['derivatives'])]


def closed_dimension(s,r=1):
    """For all pure Hasse observations p^j, 0<=j<r, all axes.
    Also assumes no separately fixed coefficient. r=1 means ordinary partials.
    """
    if s.get('coefficients'): raise ValueError('extra coefficient observations')
    p,n,D,g=(s[k] for k in ('p','n','D','g'))
    if set(map(tuple,s['derivatives']))!={(i,p**j) for i in range(n) for j in range(r)}:
        raise ValueError('observation pattern')
    m=len(s['axes']);q=p**r;step=g//gcd(q,g)
    lower=max(m,int(s['constant_fixed']))
    return sum(comb(t-m+n-1,n-1) for t in range(((lower+step-1)//step)*step,D//q+1,step))


def repair(s,K):
    """Minimum number of additional operators among pure digit Hasse derivatives.
    Cost is per full polynomial operator, NOT per scalar or runtime.
    A constant ambiguity requires a coefficient observation instead.
    """
    p,n,D=(s[k] for k in ('p','n','D'));q=s.get('query')
    need=K if q is None else [a for a in K if a==tuple(q)]
    if not need:return dict(operators=[],count=0,constant_needed=False)
    if (0,)*n in need: return dict(operators=None,count=None,constant_needed=True)
    cand=[];known=set(map(tuple,s['derivatives']));full=(1<<len(need))-1
    order=1
    while order<=D:
        for i in range(n):
            if (i,order) in known:continue
            mask=sum(1<<j for j,a in enumerate(need) if hasse(a[i],order,p))
            if mask:cand.append(((i,order),mask))
        order*=p
    # Enumeration is bounded for computational safety, not a claim of optimality
    # when the limit is reached.
    if len(cand)>20:return dict(operators=None,count=None,constant_needed=False,reason='search_limit')
    for r in range(1,len(cand)+1):
        for chosen in combinations(cand,r):
            covered=0
            for _,mask in chosen:covered|=mask
            if covered==full:return dict(operators=[list(x) for x,_ in chosen],count=r,constant_needed=False)
    return dict(operators=None,count=None,constant_needed=False,reason='no_cover')


def audit(s):
    validate(s);K=kernel(s);q=s.get('query');unknown=bool(K) if q is None else tuple(q) in K
    W=(K[0] if q is None else tuple(q)) if unknown else None
    # dim counts the entire class, even when only one coefficient is requested.
    return dict(status='refutado' if unknown else 'paso_local_valido',dimension=len(K),
        kernel_basis=[list(x) for x in K],witness=list(W) if W is not None else None,
        coefficient_observations_needed=len(K) if q is None else int(unknown),
        repair=repair(s,K),scope='identifiability, not the numerical value or global proof')


def congruence(premises,target):
    if not premises or any(m<=0 for c,m in premises) or target<=0:raise ValueError('modulus')
    factors=[m//gcd(c,m) for c,m in premises];L=lcm(*factors)
    return dict(status='paso_local_valido' if L%target==0 else 'refutado',divisors=factors,
        guaranteed_modulus=L,witness=None if L%target==0 else [L,0],target=target)
