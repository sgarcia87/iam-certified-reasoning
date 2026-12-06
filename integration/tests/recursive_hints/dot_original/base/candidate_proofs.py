"""Untrusted candidate/factor proposals; proof obligations unchanged."""
from prime_search import pocklington,composite
from prime_verify import dec,verify,verify_next

def factors(n,hints):
    if type(hints) is not dict or len(hints)>2048:raise ValueError('factor hints')
    out={};product=1
    for s,e in hints.items():
        q=dec(s)
        if not (2<=q<n and type(e) is int and 1<=e<=n.bit_length() and (q.bit_length()-1)*e<n.bit_length()):raise ValueError('factor bounds')
        product*=q**e
        if product>n-1 or (n-1)%product:raise ValueError('hint product not a divisor of n-1')
        out[q]=e
    return out

def prime_input(problem):
    if type(problem) is not dict or set(problem)!={'n','factors'}:raise ValueError('schema')
    n=dec(problem['n']);return n,factors(n,problem['factors'])

def next_input(problem):
    if type(problem) is not dict or set(problem)!={'start','candidate','max_steps','factors'}:raise ValueError('schema')
    start,n=map(dec,(problem['start'],problem['candidate']));cap=problem['max_steps']
    if type(cap) is not int or not 1<=cap<=1000 or not 1<=n-start<=cap:raise ValueError('candidate outside interval')
    return start,n,factors(n,problem['factors'])

def prime_candidate(problem):
    n,h=prime_input(problem)
    c=composite(n) or pocklington(n,hints=h)
    return c if c is not None and verify(c,str(n)) else {'kind':'not_certified','n':str(n)}

def next_candidate(problem):
    start,n,h=next_input(problem)
    skipped=[]
    for i in range(start+1,n):
        c=composite(i)
        if c is None or not verify(c,str(i)):return {'kind':'not_certified','start':str(start),'pending':str(i)}
        skipped.append(c)
    c=pocklington(n,hints=h)
    if c is None:return {'kind':'not_certified','start':str(start),'pending':str(n)}
    result={'kind':'next','start':str(start),'prime':c,'skipped':skipped}
    return result if verify_next(result,str(start)) else {'kind':'not_certified','start':str(start)}

def verify_prime_candidate(problem,cert):
    try:n,_=prime_input(problem);return verify(cert,str(n))
    except (ValueError,TypeError,KeyError):return False

def verify_next_candidate(problem,cert):
    try:
        start,n,_=next_input(problem)
        return verify_next(cert,str(start)) and cert['prime']['n']==str(n)
    except (ValueError,TypeError,KeyError):return False
