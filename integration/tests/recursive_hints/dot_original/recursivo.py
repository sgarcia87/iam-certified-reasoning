"""Experimental recursive factor hints; unchanged certificate format and verifier."""
from math import gcd
from prime_verify import dec,verify,verify_next
from prime_search import composite
from candidate_proofs import factors,next_input,prime_input

def hint_tree(tree):
    if type(tree) is not dict or len(tree)>512:raise ValueError('factor tree size')
    if sum(len(h) if type(h) is dict else 4097 for h in tree.values())>4096:
        raise ValueError('factor edge limit')
    return {dec(k):factors(dec(k),f) for k,f in tree.items()}

def build(n,known,fallback=None,memo=None):
    if memo is None:memo={}
    def rec(m,depth):
        if m==2:return {'kind':'prime','n':'2'}
        if m in memo:return memo[m]
        if depth>=128 or m<3 or composite(m) is not None:return None
        h=known.get(m)
        if h is None:h=({} if fallback is None else fallback(m))
        F=1;rows=[]
        for q,e in sorted(h.items(),reverse=True):
            if not (type(q) is int and type(e) is int and 2<=q<m and 1<=e<=m.bit_length() and (q.bit_length()-1)*e<m.bit_length() and (m-1)%(q**e)==0):continue
            child=rec(q,depth+1)
            if child is None:continue
            a=next((k for k in range(2,min(m,258)) if pow(k,m-1,m)==1 and gcd(pow(k,(m-1)//q,m)-1,m)==1),None)
            if a is None:continue
            rows.append({'e':e,'a':str(a),'proof':child});F*=q**e
            if F*F>m:break
        if F*F<=m:return None
        c={'kind':'prime','n':str(m),'factors':sorted(rows,key=lambda row:int(row['proof']['n']))}
        if not verify(c,str(m)):return None
        memo[m]=c
        return c
    return rec(n,0)

def parse(problem,is_next):
    if type(problem) is not dict or 'children' not in problem:raise ValueError('expected children')
    original={k:v for k,v in problem.items() if k!='children'}
    start,n,h=next_input(original) if is_next else (None,*prime_input(original))
    deep=hint_tree(problem['children'])
    if any(k>=n for k in deep):raise ValueError('child must be smaller')
    deep[n]=h
    return start,n,deep

def candidate(problem,is_next=False,fallback=None):
    start,n,known=parse(problem,is_next)
    if not is_next:
        c=composite(n) or build(n,known,fallback)
        return c if c is not None and verify(c,str(n)) else {'kind':'not_certified','n':str(n)}
    skipped=[]
    for j in range(start+1,n):
        c=composite(j)
        if c is None or not verify(c,str(j)):return {'kind':'not_certified','start':str(start),'pending':str(j)}
        skipped.append(c)
    c=build(n,known,fallback)
    if c is None:return {'kind':'not_certified','start':str(start),'pending':str(n)}
    out={'kind':'next','start':str(start),'prime':c,'skipped':skipped}
    return out if verify_next(out,str(start)) else {'kind':'not_certified','start':str(start)}

def verify_candidate(problem,cert,is_next=False):
    """Same proof verifier; only parse and bind the extended request."""
    try:
        start,n,_=parse(problem,is_next)
        if is_next:return verify_next(cert,str(start)) and cert['prime']['n']==str(n)
        return verify(cert,str(n))
    except (ValueError,TypeError,KeyError,RecursionError):return False

