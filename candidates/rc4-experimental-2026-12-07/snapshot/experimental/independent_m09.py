"""Independent audit of M09 bounds and exact transformation records.
No generator, no NumPy/SciPy, no import of Dot's checker or IAMath."""
from fractions import Fraction as Q
import hashlib,json,itertools,re
RATIONAL=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?|[0-9]+/[0-9]+)\Z",re.ASCII)
def ensure(ok,why):
    if not ok: raise ValueError(why)
def q(v):
    ensure(type(v) in (str,int),'non-rational token')
    ensure(len(str(v))<=2500 and RATIONAL.fullmatch(str(v)),'rational lexical limit')
    z=Q(v)
    ensure(max(z.numerator.bit_length(),z.denominator.bit_length())<=4096,'rational bit limit')
    return z
def vec(v,n):
    ensure(type(v) is list and len(v)==n,'vector size')
    return list(map(q,v))
def dot(a,b):
    ensure(len(a)==len(b),'dot size')
    return sum((x*y for x,y in zip(a,b)),Q(0))
def problem(p,raw=False):
    keys={'target','equalities','intervals'}
    if raw:
        ensure(type(p) is dict and set(p)==keys|{'semantics'},'schema')
        ensure(p['semantics'] in ('exact','bounded'),'undeclared precision')
        ensure((p['semantics']=='bounded')==bool(p['intervals']),'interval semantics')
    else: ensure(type(p) is dict and set(p)==keys,'schema')
    ensure(type(p['target']) is list and type(p['equalities']) is list and type(p['intervals']) is list,'lists')
    n=len(p['target']);ensure(1<=n<=8 and len(p['equalities'])<=12 and len(p['intervals'])<=12,'dimension')
    g=vec(p['target'],n)
    e=[([Q(1)]*n,Q(1))]
    bands=[]
    for r in p['equalities']:
        ensure(type(r) is dict and set(r)=={'row','value'},'equality schema')
        e.append((vec(r['row'],n),q(r['value'])))
    for r in p['intervals']:
        ensure(type(r) is dict and set(r)=={'row','lo','hi'},'interval schema')
        a,l,h=vec(r['row'],n),q(r['lo']),q(r['hi'])
        ensure(l<=h,'reversed interval')
        bands.append((a,l,h))
    return n,g,e,bands
def standard(p,raw=False):
    n,g,e,bands=problem(p,raw)
    k=2*len(bands)
    A=[a+[Q(0)]*k for a,b in e];b=[v for a,v in e]
    for j,(a,l,h) in enumerate(bands):
        for i,(r,v) in enumerate(((a,h),([-x for x in a],-l))):
            A.append(r+[Q(t==2*j+i) for t in range(k)]);b.append(v)
    return A,b,g+[Q(0)]*k,n
def digest(A,b,c):
    return hashlib.sha256(json.dumps([[list(map(str,r)) for r in A],list(map(str,b)),list(map(str,c))],separators=(',',':')).encode()).hexdigest()
def one(A,b,c,w):
    ensure(type(w) is dict and w['digest']==digest(A,b,c),'wrong digest')
    y=vec(w['dual'],len(b))
    aty=[dot(y,col) for col in zip(*A)]
    if w['status']=='infeasible':
        return set(w)=={'status','digest','dual'} and all(t>=0 for t in aty) and dot(y,b)<0
    ensure(w['status']=='optimal' and set(w)=={'status','digest','dual','primal','value'},'optimum schema')
    x=vec(w['primal'],len(c));v=q(w['value'])
    return all(t>=0 for t in x) and [dot(r,x) for r in A]==b and all(t<=s for t,s in zip(aty,c)) and dot(c,x)==v==dot(b,y)
def verify(raw,w):
    try:
        A,b,c,n=standard(raw,True)
        ensure(type(w) is dict,'certificate')
        if w['status']=='infeasible':
            return set(w)=={'status','certificate'} and w['certificate']['status']=='infeasible' and one(A,b,c,w['certificate'])
        ensure(set(w)=={'status','lo','hi','minimum','maximum'},'bounds schema')
        L,U=w['minimum'],w['maximum']
        l,h=q(w['lo']),q(w['hi'])
        return (w['status']==('identified' if l==h else 'interval') and L['status']==U['status']=='optimal'
          and one(A,b,c,L) and one(A,b,[-v for v in c],U)
          and q(L['value'])==l<=h==-q(U['value']))
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,ZeroDivisionError):return False
def rank(M,n):
    # Forward elimination, no dependence on the producer's elimination trace.
    M=[list(r) for r in M];k=0
    for j in range(n):
        pos=next((i for i in range(k,len(M)) if M[i][j]),None)
        if pos is None:continue
        M[k],M[pos]=M[pos],M[k]
        for i in range(k+1,len(M)):
            if M[i][j]:
                factor=M[i][j]/M[k][j]
                M[i]=[x-factor*y for x,y in zip(M[i],M[k])]
                ensure(all(max(v.numerator.bit_length(),v.denominator.bit_length())<=16384 for v in M[i]),'rank intermediate limit')
        k+=1
        if k==len(M):break
    return k
def map_check(raw,new,T,S):
    try:
        A,b,c,n=standard(raw,True);R,d,g,n2=standard(new)
        m=len(A);k=len(c)
        ensure(n==n2 and len(R)==m and len(g)==k,'dimension')
        ensure(type(T) is list and len(T)==m,'row map')
        T=[vec(r,m) for r in T];S=vec(S,k)
        ensure(all(x>0 for x in S) and all(x==1 for x in S[:n]),'column scale')
        ensure(rank(T,m)==m,'singular row transformation')
        ensure([dot(r,b) for r in T]==d,'rhs')
        ensure(all(dot(row,col)==R[i][j]*S[j] for i,row in enumerate(T) for j,col in enumerate(zip(*A))),'matrix')
        return [v*s for v,s in zip(g,S)]==c
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,ZeroDivisionError):return False
def vertex(rows,n):
    # Solve a square system exactly by forward elimination and back substitution.
    a=[list(r)+[v] for r,v in rows]
    for j in range(n):
        i=next((i for i in range(j,n) if a[i][j]),None)
        if i is None:return None
        a[j],a[i]=a[i],a[j]
        for i in range(j+1,n):
            if a[i][j]:
                t=a[i][j]/a[j][j]
                a[i]=[u-t*v for u,v in zip(a[i],a[j])]
    x=[Q(0)]*n
    for j in reversed(range(n)):
        x[j]=(a[j][-1]-dot(a[j][j+1:n],x[j+1:]))/a[j][j]
    return x
def reference(raw):
    n,g,e,bands=problem(raw,True)
    h=[([Q(i==j) for j in range(n)],Q(0)) for i in range(n)]
    for a,l,u in bands:h += [(a,l),([-v for v in a],-u)]
    # Select independent equality rows; never discard their original checks.
    basis=[]
    for a,b in e:
        if rank([r for r,v in basis]+[a],n)>len(basis):basis.append((a,b))
    vals=[]
    for active in itertools.combinations(h,n-len(basis)):
        x=vertex(basis+list(active),n)
        if x is None:continue
        if all(dot(a,x)==b for a,b in e) and all(dot(a,x)>=b for a,b in h):vals.append(dot(g,x))
    if not vals:return ['infeasible',None]
    l,u=min(vals),max(vals)
    return ['identified' if l==u else 'interval',[str(l),str(u)]]
