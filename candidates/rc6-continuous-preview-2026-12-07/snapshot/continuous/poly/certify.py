"""Exact, standard-library-only verification of fixed continuous probe plans."""
from fractions import Fraction as F
from itertools import combinations
import hashlib, json, re

VERSION='continuous-fixed-polytope-v1'
MAX_PROBES=10
MAX_SUPPORT=128
MAX_ERROR_DIM=12
MAX_CONSTRAINTS=32
MAX_BYTES=16_000_000

def rational(v):
    if type(v) is int:
        if v.bit_length()>424: raise ValueError('integer too long')
        return F(v)
    if type(v) is not str or len(v)>128 or not re.fullmatch(r'-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?',v):
        raise ValueError('expected exact rational integer or string')
    return F(v)

def fields(x,k):
    if type(x) is not dict or set(x)!=set(k):raise ValueError('invalid fields')

def vector(x,n):
    if type(x) is not list or len(x)!=n:raise ValueError('invalid vector length')
    return tuple(map(rational,x))

def seq(x,n):
    if type(x) is not list or len(x)>n:raise ValueError('invalid list length')
    return x

def parse(q):
    fields(q,('target','prior','error','probes','tolerance'))
    n=len(seq(q['target'],MAX_SUPPORT)); h=vector(q['target'],n)
    if not n:raise ValueError('empty support')
    prior=[]
    for r in seq(q['prior'],MAX_CONSTRAINTS):
        fields(r,('a','lo','hi')); a=vector(r['a'],n); l,u=map(rational,(r['lo'],r['hi']))
        if l>u:raise ValueError('reversed prior band')
        prior.append((a,l,u))
    e=q['error']; fields(e,('lower','upper','constraints')); k=len(seq(e['lower'],MAX_ERROR_DIM)); l,u=vector(e['lower'],k),vector(e['upper'],k)
    if any(a>b for a,b in zip(l,u)):raise ValueError('reversed error bounds')
    C=[]
    for r in seq(e['constraints'],MAX_CONSTRAINTS):
        fields(r,('a','bound')); C.append((vector(r['a'],k),rational(r['bound'])))
    probes=[]
    for r in seq(q['probes'],MAX_PROBES):
        fields(r,('a','error','cost')); cost=r['cost']
        if type(cost) is not int or not 1<=cost<=10**9:raise ValueError('positive integer cost required')
        probes.append((vector(r['a'],n),vector(r['error'],k),cost))
    tol=rational(q['tolerance'])
    if tol<0:raise ValueError('negative tolerance')
    return h,prior,l,u,C,probes,tol

def dot(a,b):
    if len(a)!=len(b):raise ValueError('dimension mismatch')
    return sum((x*y for x,y in zip(a,b)),F(0))

def problem(parsed,S):
    h,prior,l,u,C,probes,tol=parsed; n=len(h); k=len(l); d=n+k
    A=[]; b=[]
    def row(a,z):A.append(tuple(a));b.append(F(z))
    def band(a,lo,hi):row(a,hi);row([-v for v in a],-lo)
    def one(j,a,z):
        r=[F(0)]*(2*d);r[j*d:j*d+d]=a;row(r,z)
    for j in (0,1):
        r=[F(0)]*(2*d);r[j*d:j*d+n]=[F(1)]*n;band(r,F(1),F(1))
        for a,L,U in prior:
            r=[F(0)]*(2*d);r[j*d:j*d+n]=a;band(r,L,U)
        for i in range(k):
            a=[F(0)]*d;a[n+i]=F(1);one(j,a,u[i]-l[i])
        for a,z in C:one(j,[F(0)]*n+list(a),z-dot(a,l))
    for i in S:
        a,g,_=probes[i];v=a+g;band(v+tuple(-x for x in v),F(0),F(0))
    c=h+(F(0),)*k+tuple(-x for x in h)+(F(0),)*k
    return A,b,c

def feasible(P,x):
    A,b,c=P
    return len(x)==len(c) and all(t>=0 for t in x) and all(dot(a,x)<=r for a,r in zip(A,b))

def lower(P,x):
    if not feasible(P,x):raise ValueError('primal infeasible')
    return dot(P[2],x)

def upper(P,y):
    A,b,c=P
    if len(y)!=len(b) or any(t<0 for t in y) or any(dot(v,y)<t for v,t in zip(zip(*A),c)):
        raise ValueError('dual infeasible')
    return dot(b,y)

def all_plans(p):
    m=len(p[5]);return [s for k in range(m+1) for s in combinations(range(m),k)]

def cost(p,s):return sum(p[5][i][2] for i in s)

def maximal_cheaper(p,c):
    m=len(p[5]);return [s for s in all_plans(p) if cost(p,s)<c and all(cost(p,s)+p[5][i][2]>=c for i in range(m) if i not in s)]

def plan(x,m):
    if type(x) is not list or any(type(i) is not int or not 0<=i<m for i in x) or x!=sorted(set(x)):raise ValueError('invalid plan')
    return tuple(x)

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()

def digest(x):return hashlib.sha256(canonical(x)).hexdigest()

def read(path):
    with open(path,'rb') as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('file size limit')
    def hook(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    def reject(s):raise ValueError('nonfinite JSON')
    return json.loads(raw,object_pairs_hook=hook,parse_constant=reject)

def verify(q,cert):
    try:
        p=parse(q); m=len(p[5]); tol=p[6]
        if type(cert) is not dict or cert.get('version')!=VERSION or cert.get('request_hash')!=digest(q):return False
        if cert.get('status')=='infeasible':
            fields(cert,('version','request_hash','status','collision'))
            P=problem(p,tuple(range(m)))
            return lower(P,vector(cert['collision'],len(P[2])))>tol
        if cert.get('status')!='optimal':return False
        fields(cert,('version','request_hash','status','selected','cost','width','primal','dual','cheaper'))
        s=plan(cert['selected'],m); c=cost(p,s)
        if type(cert['cost']) is not int or cert['cost']!=c:return False
        P=problem(p,s); w=rational(cert['width'])
        if not (0<=w<=tol):return False
        if lower(P,vector(cert['primal'],len(P[2])))!=w or upper(P,vector(cert['dual'],len(P[1])))!=w:return False
        expected=set(maximal_cheaper(p,c));seen=set()
        for entry in seq(cert['cheaper'],2**m):
            fields(entry,('plan','collision'));t=plan(entry['plan'],m)
            if t not in expected or t in seen:return False
            T=problem(p,t)
            if lower(T,vector(entry['collision'],len(T[2])))<=tol:return False
            seen.add(t)
        return seen==expected
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,OverflowError,RecursionError):return False
