"""Independent exact Pocklington and compositeness certificate verifier.
No external dependencies. Bounds are engineering limits, not primality criteria.
"""
from math import gcd
MAX_BITS=2048
MAX_NODES=4096

def dec(s):
    if type(s) is not str or not 1<=len(s)<=617 or not s.isascii() or not s.isdecimal() or (s[0]=='0' and len(s)>1):raise ValueError('canonical decimal required')
    n=int(s)
    if n.bit_length()>MAX_BITS:raise ValueError('bit limit')
    return n

def strong_witness(n,a):
    # True means the strong probable-prime test fails, hence n is composite.
    if n<5 or n%2==0 or not 2<=a<=n-2:raise ValueError('invalid MR input')
    d=n-1; s=0
    while d%2==0:d//=2;s+=1
    x=pow(a,d,n)
    if x in (1,n-1):return False
    for _ in range(s-1):
        x=x*x%n
        if x==n-1:return False
    return True

def verify(cert,expected=None):
    nodes=0
    def check(c,require_prime=False):
        nonlocal nodes
        nodes+=1
        if nodes>MAX_NODES or type(c) is not dict:raise ValueError('node limit or bad object')
        n=dec(c.get('n')); kind=c.get('kind')
        if require_prime and kind!='prime':raise ValueError('child must be prime')
        if kind=='neither' and set(c)=={'n','kind'} and n<2:return n
        if kind=='divisor' and set(c)=={'n','kind','d'}:
            d=dec(c['d'])
            if 1<d<n and n%d==0:return n
            raise ValueError('not a divisor')
        if kind=='mr_composite' and set(c)=={'n','kind','a'}:
            if strong_witness(n,dec(c['a'])):return n
            raise ValueError('not a compositeness witness')
        if kind!='prime':raise ValueError('bad kind')
        if n==2 and set(c)=={'kind','n'}:return n
        if n<3 or n%2==0 or set(c)!={'kind','n','factors'}:raise ValueError('bad prime node')
        fs=c['factors']
        if type(fs) is not list or not 1<=len(fs)<=MAX_BITS:raise ValueError('bad factors')
        F=1; last=1
        for x in fs:
            if type(x) is not dict or set(x)!={'e','a','proof'}:raise ValueError('bad factor')
            child=x['proof']
            if type(child) is not dict:raise ValueError('bad child')
            q=dec(child.get('n')); e=x['e']; a=dec(x['a'])
            if not last<q<n or type(e) is not int or not 1<=e<=n.bit_length() or not 1<a<n:raise ValueError('factor or base bounds')
            # Bound exponentiation before constructing q**e.
            if (q.bit_length()-1)*e >= n.bit_length():raise ValueError('factor too large')
            F*=q**e
            if F>n-1 or (n-1)%F:raise ValueError('factored part not a divisor of n-1')
            check(child,True)
            if pow(a,n-1,n)!=1 or gcd(pow(a,(n-1)//q,n)-1,n)!=1:raise ValueError('Pocklington witness failed')
            last=q
        if F*F<=n:raise ValueError('factored part insufficient')
        return n
    try:
        n=check(cert)
        return expected is None or n==dec(expected)
    except (ValueError,TypeError,KeyError,RecursionError):return False

def verify_next(c,expected=None):
    try:
        if type(c) is not dict or set(c)!={'kind','start','prime','skipped'} or c['kind']!='next':return False
        start=dec(c['start']); p=c['prime']; n=dec(p['n']); s=c['skipped']
        if expected is not None and start!=dec(expected):return False
        if not 1<=n-start<=1000 or type(s) is not list or len(s)!=n-start-1:return False
        return p['kind']=='prime' and verify(p,str(n)) and all(type(x) is dict and x.get('kind') in ('neither','divisor','mr_composite') and verify(x,str(j)) for j,x in enumerate(s,start+1))
    except (ValueError,TypeError,KeyError):return False

def verify_family(c):
    try:
        if type(c) is not dict or set(c)!={'kind','m','k','prime','skipped'} or c['kind']!='proth_family':return False
        m,k=c['m'],c['k'];p=c['prime']; s=c['skipped']
        if type(m) is not int or type(k) is not int or not 2<=m<MAX_BITS or not 1<=k<=9999 or k%2!=1 or k>=2**m:return False
        if type(s) is not list or len(s)!=(k-1)//2:return False
        return p['kind']=='prime' and verify(p,str(k*2**m+1)) and all(type(x) is dict and x.get('kind') in ('divisor','mr_composite') and verify(x,str(j*2**m+1)) for j,x in zip(range(1,k,2),s))
    except (ValueError,TypeError,KeyError):return False
