"""Numerical LP proposes; exact rational witnesses decide. No claim from LP status alone."""
from fractions import Fraction as F
from scipy.optimize import linprog
from certify import *

def solve(P):
    A,b,c=P
    r=linprog([-float(x) for x in c], A_ub=[[float(x) for x in a] for a in A],b_ub=list(map(float,b)),bounds=(0,None),method='highs')
    if not r.success:return None
    for limit in (1000,10**6,10**9,10**12):
        x=tuple(F(float(v)).limit_denominator(limit) for v in r.x)
        y=tuple(F(float(-v)).limit_denominator(limit) for v in r.ineqlin.marginals)
        try:
            w=lower(P,x)
            if w==upper(P,y):return w,x,y
        except ValueError:pass
    return None

def wire(v):return [str(x) for x in v]

def produce(q):
    p=parse(q); tol=p[6]; m=len(p[5]); full=tuple(range(m)); cache={}
    base={'version':VERSION,'request_hash':digest(q)}
    def abstain(reason):return {**base,'status':'abstain','reason':reason}
    def result(s):
        if s not in cache:cache[s]=solve(problem(p,s))
        return cache[s]
    try:
        r=result(full)
        if r is None:return abstain('no exact primal-dual witness for full menu (possibly incompatible prior/error set)')
        if r[0]>tol:
            cert={**base,'status':'infeasible','collision':wire(r[1])}
        else:
            cert=None
            for s in sorted(all_plans(p),key=lambda s:(cost(p,s),s)):
                r=result(s)
                if r is None:return abstain('uncertified candidate could affect optimum')
                if r[0]<=tol:
                    w,x,y=r;c=cost(p,s);cheaper=[]
                    for t in maximal_cheaper(p,c):
                        rt=result(t)
                        if rt is None or rt[0]<=tol:return abstain('missing collision for cheaper maximal plan')
                        cheaper.append({'plan':list(t),'collision':wire(rt[1])})
                    cert={**base,'status':'optimal','selected':list(s),'cost':c,'width':str(w),'primal':wire(x),'dual':wire(y),'cheaper':cheaper}
                    break
            if cert is None:return abstain('no certified plan')
        return cert if verify(q,cert) else abstain('exact verification failed')
    except (ValueError,ArithmeticError,RuntimeError,MemoryError) as e:return abstain(type(e).__name__+': '+str(e)[:160])
