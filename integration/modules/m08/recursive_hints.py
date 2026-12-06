"""Request adapter around Dot's recursive candidate generator.
No change to the original Pocklington/MR verifier or earlier operations.
Offline by default; optional SymPy is a source of proposals only.
"""
from recursivo import candidate,verify_candidate

def request(q):
    if type(q) is not dict:raise ValueError('schema')
    auto=q.get('auto_factor',False)
    if type(auto) is not bool:raise ValueError('auto_factor must be boolean')
    return {k:v for k,v in q.items() if k!='auto_factor'},auto

def fallback(n):
    try:from sympy import factorint
    except ImportError:return {}
    return {int(q):int(e) for q,e in factorint(n-1,limit=10000).items()}

def solve(q,is_next=False):
    p,auto=request(q)
    return candidate(p,is_next,fallback if auto else None)

def verify(q,cert,is_next=False):
    try:p,_=request(q);return verify_candidate(p,cert,is_next)
    except (ValueError,TypeError,KeyError):return False
