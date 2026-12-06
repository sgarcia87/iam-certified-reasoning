"""Certified finite moment bounds. SciPy proposes; exact Fraction verifier decides."""
from fractions import Fraction as Q
from itertools import combinations
import numpy as np
from scipy.optimize import linprog
from certificates import canonical, digest, dot, verify_lp, verify_bounds, q, verify_support

def reconstruct(A,b,c,r):
    key=digest(A,b,c)
    for den in (1000,10**6,10**9):
        x=[Q(float(v)).limit_denominator(den) for v in r.x]
        y=[Q(float(v)).limit_denominator(den) for v in r.eqlin.marginals]
        cert={'status':'optimal','digest':key,'primal':list(map(str,x)),
              'dual':list(map(str,y)),'value':str(dot(x,c))}
        if verify_lp(A,b,c,cert):return cert
    return {'status':'uncertified','reason':'rational reconstruction failed'}

def lp(A,b,c):
    try:
        af=np.array(A,dtype=float);bf=np.array(b,dtype=float);cf=np.array(c,dtype=float)
    except (OverflowError, ValueError):
        return {'status':'uncertified','reason':'numerical range'}
    if not (np.isfinite(af).all() and np.isfinite(bf).all() and np.isfinite(cf).all()):
        return {'status':'uncertified','reason':'numerical range'}
    try:
        r=linprog(cf,A_eq=af,b_eq=bf,bounds=(0,None),method='highs')
    except (OverflowError, ValueError):
        return {'status':'uncertified','reason':'numerical solver refused problem'}
    if r.success:return reconstruct(A,b,c,r)
    if r.status==2:
        # Bounded auxiliary dual search for a separating Farkas vector.
        z=linprog(bf,A_ub=-af.T,b_ub=np.zeros(len(c)),bounds=(-1,1),method='highs')
        if z.success:
            for den in (1000,10**6,10**9):
                y=[Q(float(v)).limit_denominator(den) for v in z.x]
                cert={'status':'infeasible','digest':digest(A,b,c),'dual':list(map(str,y))}
                if verify_lp(A,b,c,cert):return cert
    return {'status':'uncertified','reason':'no exact certificate from numerical search'}

def bounds(problem):
    A,b,g,n=canonical(problem)
    L=lp(A,b,g)
    if L['status']=='infeasible':return {'status':'infeasible','certificate':L}
    if L['status']!='optimal':return L
    U=lp(A,b,[-v for v in g])
    if U['status']!='optimal':return {'status':'uncertified','reason':'upper bound not certified'}
    lo,hi=q(L['value']),-q(U['value'])
    cert={'status':'identified' if lo==hi else 'interval','lo':str(lo),'hi':str(hi),'minimum':L,'maximum':U}
    assert verify_bounds(problem,cert)
    return cert

def support(A,b,c):
    """Find union of supports including slack variables, via exact LP certificates.
    The final maximization proves zero on every omitted coordinate.
    """
    zero=[Q(0)]*len(c)
    r=lp(A,b,zero)
    if r['status']!='optimal':return r
    witnesses=[r];S={i for i,v in enumerate(r['primal']) if q(v)>0}
    while True:
        obj=[-Q(i not in S) for i in range(len(c))]
        r=lp(A,b,obj)
        if r['status']!='optimal':return r
        if q(r['value'])==0:
            return {'status':'support','indices':sorted(S),'witnesses':witnesses,'zeros':r}
        T={i for i,v in enumerate(r['primal']) if q(v)>0}
        assert T-S
        S |= T;witnesses.append(r)

def basis(rows,n):
    B={}
    for row in rows:
        r=list(row)
        for i,b in sorted(B.items()):
            if r[i]:
                v=r[i];r=[x-v*y for x,y in zip(r,b)]
        i=next((i for i in range(n) if r[i]),None)
        if i is not None:
            v=r[i];B[i]=[x/v for x in r]
    return B

def choose(problem,catalogue):
    """Min fixed scalar measurements (unit cost) universally on this feasible fibre.
    Future measurements are exact; a row is evaluated on the *same law*.
    """
    if len(catalogue)>10:raise ValueError('max 10 new observations')
    A,b,c,n=canonical(problem)
    if any(len(r)!=n for r in catalogue):raise ValueError('catalogue length')
    s=support(A,b,c)
    if s['status']!='support':return {'status':'uncertified','reason':'no certified nonempty support'}
    assert verify_support(A,b,c,s)
    S=s['indices'];d=len(S);red=lambda v:[v[i] for i in S]
    R=list(map(red,A));g=red(c)
    C=[red(list(map(q,r))+[Q(0)]*(len(c)-n)) for r in catalogue]
    # Classical rank reduction. For each tested subset, record exact ranks.
    rejected=[]
    for k in range(len(C)+1):
        for ids in combinations(range(len(C)),k):
            rows=R+[C[i] for i in ids];rank=len(basis(rows,d));aug=len(basis(rows+[g],d))
            if rank==aug:
                return {'status':'resolved','indices':list(ids),'support':s,'rejected':rejected}
            rejected.append([list(ids),rank,aug])
    return {'status':'impossible','indices':None,'support':s,'rejected':rejected}

if __name__=='__main__':
    import json,sys
    p=json.load(open(sys.argv[1]))
    print(json.dumps(bounds(p),indent=2))
