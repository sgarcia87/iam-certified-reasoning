"""Independent window-count and three-register correlation observables."""
from collections import Counter
from itertools import product
from math import comb

DOT_WINDOWS=((5,2),(7,1),(7,3),(9,2))
# Freeze this rule before evaluating the two new periods: all unordered
# mirrored lag pairs with total span <= 6 (including short/constant probes).
TRIPLES=tuple((a,b) for b in range(2,7) for a in range(1,b//2+1))

def closed(w):return (2*w.count('1')-len(w))%3==0

def primitive(w):
    n=len(w)
    return not any(n%d==0 and w==w[:d]*(n//d) and closed(w[:d]) for d in range(1,n))

def orbit(w):
    v=w.translate(str.maketrans('01','10'))
    return {s[i:]+s[:i] for s in (w,w[::-1],v,v[::-1]) for i in range(len(w))}

def counts(w,k):
    # rolling window, separate implementation from Dot's slicing .count.
    v=list(map(int,w)); c=sum(v[:k]);out=[];n=len(v)
    for i in range(n):out.append(c);c+=v[(i+k)%n]-v[i]
    return Counter(out)

def stat(w,k,j):return sum(c for x,c in counts(w,k).items() if min(x,k-x)==j)

def profile(w):
    out=[];n=len(w)
    for d in range(1,n):
        c=[0,0,0]
        for k,m in counts(w,d).items():c[(2*k-d)%3]+=m
        out.append(tuple(c))
    x=tuple(out);return min(x,tuple((a,c,b) for a,b,c in x))

def nohand(h):return (h[0],min(h[1:]))

def reg(w):
    v=[0]
    for c in w:v.append((v[-1]+(2*int(c)-1))%3)
    assert v[-1]==0
    return v[:-1]

def triple(s,a,b):
    # Sum over the two reflected lag patterns; if a=b-a, count once.
    n=len(s)
    return sum(s[i]==s[(i+a)%n]==s[(i+b)%n] for i in range(n))+ (sum(s[i]==s[(i+b-a)%n]==s[(i+b)%n] for i in range(n)) if 2*a!=b else 0)

def verify_census(words):
    n=len(words[0]); total=0
    assert len(set(words))==len(words)
    for w in words:
        o=orbit(w);assert w==min(o) and closed(w) and primitive(w);total+=len(o)
    close=sum(comb(n,k) for k in range(n+1) if (2*k-n)%3==0)
    non={s*(n//d) for d in range(1,n) if n%d==0 for x in product('01',repeat=d) if closed(s:=''.join(x))}
    assert total==close-len(non)
    return {'closed':close,'primitive':total,'orbits':len(words)}
