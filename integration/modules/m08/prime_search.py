"""Proof search. SymPy factorint is a heuristic proposal source, not a verifier.
The structured family search uses only the standard library.
"""
from math import gcd
from prime_verify import dec,verify,verify_next,verify_family,strong_witness,MAX_BITS
BASES=(2,3,5,7,11,13,17,19,23,29,31,37,41,43,47)

def composite(n):
    if n<2:return {'kind':'neither','n':str(n)}
    for q in BASES:
        if n!=q and n%q==0:return {'kind':'divisor','n':str(n),'d':str(q)}
    for a in BASES:
        if a<=n-2 and n>=5 and strong_witness(n,a):return {'kind':'mr_composite','n':str(n),'a':str(a)}
    return None

def pocklington(n,hints=None,memo=None):
    if memo is None:memo={}
    if n in memo:return memo[n]
    if n==2:return {'kind':'prime','n':'2'}
    if n<3 or n%2==0 or composite(n):return None
    if hints is None:
        from sympy import factorint
        hints=factorint(n-1,limit=10000)
    F=1; found=[]
    for q,e in sorted(hints.items(),reverse=True):
        q,e=int(q),int(e)
        if q<2 or e<1 or (n-1)%(q**e) or not q<n:continue
        child=pocklington(q,memo=memo)
        if child is None:continue
        a=next((a for a in range(2,min(n,258)) if pow(a,n-1,n)==1 and gcd(pow(a,(n-1)//q,n)-1,n)==1),None)
        if a is None:continue
        found.append({'e':e,'a':str(a),'proof':child});F*=q**e
        if F*F>n:break
    if F*F<=n:return None
    c={'kind':'prime','n':str(n),'factors':sorted(found,key=lambda r:int(r['proof']['n']))}
    if not verify(c,str(n)):return None
    memo[n]=c
    return c

def certify(n):
    n=dec(str(n));c=composite(n)
    if c is None:c=pocklington(n)
    return c if c is not None and verify(c,str(n)) else {'kind':'not_certified','n':str(n)}

def next_certified(start,max_steps=1000):
    start=dec(str(start)); assert type(max_steps) is int and 1<=max_steps<=1000
    skipped=[]
    for n in range(start+1,min(start+max_steps+1,2**MAX_BITS)):
        c=certify(n)
        if c['kind']=='not_certified':return {'kind':'not_certified','start':str(start),'pending':str(n)}
        if c['kind']=='prime':
            result={'kind':'next','start':str(start),'prime':c,'skipped':skipped}
            assert verify_next(result,str(start));return result
        skipped.append(c)
    return {'kind':'not_certified','start':str(start),'reason':'search limit'}

def proth_family(m,k_max=9999):
    assert type(m) is int and 2<=m<MAX_BITS and type(k_max) is int and 1<=k_max<=9999
    skipped=[]
    for k in range(1,min(k_max+1,2**m),2):
        n=k*2**m+1
        if n.bit_length()>MAX_BITS:break
        c=composite(n)
        if c is not None:skipped.append(c);continue
        c=pocklington(n,{2:m})
        if c is None:return {'kind':'not_certified','m':m,'pending_k':k}
        result={'kind':'proth_family','m':m,'k':k,'prime':c,'skipped':skipped}
        assert verify_family(result);return result
    return {'kind':'not_certified','m':m,'reason':'search limit'}
