"""Independent certificate checker: does not call engine.audit/kernel/hasse.
Reconstructs the candidate monomials by bounded product and uses exact comb.
For large Cartesian products it refuses rather than claiming verification.
"""
from itertools import product,combinations
from math import comb,gcd,isqrt,lcm

def verify(s,c):
    p,n,D,g=(s[k] for k in ('p','n','D','g'))
    if p<2 or any(p%i==0 for i in range(2,isqrt(p)+1)):return False
    if (D+1)**n>4_000_000: raise ValueError('checker enumeration limit')
    fixed=set(map(tuple,s.get('coefficients',[])))
    def allowed(a):
        return sum(a)<=D and sum(a)%g==0 and (any(a) or not s['constant_fixed']) and all(a[i]!=0 for i in s['axes']) and a not in fixed
    def invisible(a,ops):return all(comb(a[i],k)%p==0 for i,k in ops)
    B={a for a in product(range(D+1),repeat=n) if allowed(a) and invisible(a,s['derivatives'])}
    claimed=list(map(tuple,c['kernel_basis']))
    if len(claimed)!=len(B) or set(claimed)!=B or c['dimension']!=len(B):return False
    q=s.get('query');needed=B if q is None else B.intersection({tuple(q)})
    if c['status']!=('refutado' if needed else 'paso_local_valido'):return False
    if (tuple(c['witness']) not in needed if needed else c['witness'] is not None):return False
    if c['coefficient_observations_needed']!=len(needed):return False
    R=c['repair'];ops=R['operators']
    if R['constant_needed']:return ops is None and (0,)*n in needed
    if ops is None:return R.get('reason') in ('search_limit','no_cover') # no repair claim
    if R['count']!=len(ops) or len(set(map(tuple,ops)))!=len(ops):return False
    if any(invisible(a,ops) for a in needed):return False
    # Verify minimality within the specified candidate family, independent direct binomials.
    candidates=[];k=1;known=set(map(tuple,s['derivatives']))
    while k<=D:
        candidates.extend((i,k) for i in range(n) if (i,k) not in known and any(comb(a[i],k)%p for a in needed))
        k*=p
    if any(tuple(x) not in candidates for x in ops):return False
    for t in range(len(ops)):
        if any(all(not invisible(a,ss) for a in needed) for ss in combinations(candidates,t)):return False
    return True

def verify_congruence(premises,target,c):
    factors=[m//gcd(c_,m) for c_,m in premises];L=lcm(*factors)
    if c['guaranteed_modulus']!=L or c['divisors']!=factors or c['target']!=target:return False
    if c['status']=='refutado':
        x,y=c['witness'];return all((a*(x-y))%m==0 for a,m in premises) and (x-y)%target!=0
    return c['status']=='paso_local_valido' and L%target==0 and c['witness'] is None
