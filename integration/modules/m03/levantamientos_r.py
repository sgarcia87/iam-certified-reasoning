"""Certified unit monomial equations over Z/p^r, fixed mod-p residues, odd p.

No third-party dependencies. Principal-unit logarithms by digit extraction;
row/column diagonalization over Z/p^(r-1). No claims about text fidelity.
"""
from hashlib import sha256
from math import isqrt, gcd, prod
import json


def digest(s):
    return sha256(json.dumps(s,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def parse(s):
    p,r,a,rows=(s[k] for k in ('p','r','residuos','ecuaciones'))
    if type(p)!=int or not 3<=p<=10**6 or p%2==0 or any(p%i==0 for i in range(3,isqrt(p)+1,2)):
        raise ValueError('odd prime required, p <= 10^6')
    if type(r)!=int or not 2<=r<=12: raise ValueError('2 <= r <= 12')
    if not isinstance(a,list) or not 1<=len(a)<=16 or any(type(x)!=int or not 0<x<p for x in a):
        raise ValueError('unit residues required')
    if not isinstance(rows,list) or len(rows)>128: raise ValueError('max 128 equations')
    seen=set()
    for z in rows:
        k,e,b=(z[k] for k in ('id','exponentes','rhs'))
        if not isinstance(k,str) or not k or k in seen: raise ValueError('IDs must be unique nonempty strings')
        if not isinstance(e,list) or len(e)!=len(a) or any(type(v)!=int or abs(v)>10**9 for v in e): raise ValueError('invalid exponents')
        if type(b)!=int or b%p==0: raise ValueError('unit RHS required')
        seen.add(k)
    return p,r,a,rows


def mul(xs,es,q):
    return prod(pow(x,e,q) for x,e in zip(xs,es))%q


def ratios(p,r,a,rows):
    q=p**r
    return [z['rhs']*pow(mul(a,z['exponentes'],q),-1,q)%q for z in rows]


def plog(u,p,r):
    """Unique l modulo p^(r-1) such that (1+p)^l=u mod p^r (odd p)."""
    q=p**r; g=1+p
    if u%p!=1: raise ValueError('not a principal unit')
    l=0
    for k in range(1,r):
        base=p**k; mod=base*p
        residual=(u*pow(g,-l,mod))%mod
        # g^(p^(k-1)) = 1+p^k mod p^(k+1), for odd p.
        assert residual%base==1
        l+=((residual-1)//base)*p**(k-1)
    assert pow(g,l,q)==u%q
    return l


def eye(n): return [[int(i==j) for j in range(n)] for i in range(n)]


def diagonalize(A,b,p,r,n):
    """Return U,D,V,c with U A V = D, U b = c modulo M=p^(r-1)."""
    M=p**(r-1);m=len(b)
    D=[[v%M for v in row] for row in A];c=[v%M for v in b]
    U,V=eye(m),eye(n)
    for k in range(min(m,n)):
        cand=[(gcd(D[i][j],M),i,j) for i in range(k,m) for j in range(k,n) if D[i][j]]
        if not cand:break
        d,i,j=min(cand)
        D[k],D[i]=D[i],D[k];U[k],U[i]=U[i],U[k];c[k],c[i]=c[i],c[k]
        for matrix in (D,V):
            for row in matrix:row[k],row[j]=row[j],row[k]
        scale=pow(D[k][k]//d,-1,M)
        D[k]=[v*scale%M for v in D[k]];U[k]=[v*scale%M for v in U[k]];c[k]=c[k]*scale%M
        assert D[k][k]==d
        for i in range(k+1,m):
            assert D[i][k]%d==0
            z=D[i][k]//d
            D[i]=[(x-z*y)%M for x,y in zip(D[i],D[k])];U[i]=[(x-z*y)%M for x,y in zip(U[i],U[k])];c[i]=(c[i]-z*c[k])%M
        for j in range(k+1,n):
            assert D[k][j]%d==0
            z=D[k][j]//d
            for matrix in (D,V):
                for row in matrix:row[j]=(row[j]-z*row[k])%M
    return U,D,V,c


def matvec(A,x,M):return [sum(a*b for a,b in zip(row,x))%M for row in A]


def core(p,r,a,rows):
    q=p**r;M=q//p;n=len(a);rs=ratios(p,r,a,rows)
    for i,u in enumerate(rs):
        if u%p!=1:return {'bad_residue':i,'residue':u%p}
    A=[z['exponentes'] for z in rows];b=[plog(u,p,r) for u in rs]
    U,D,V,c=diagonalize(A,b,p,r,n)
    ds=[D[i][i] if i<min(len(D),n) else 0 for i in range(len(D))]
    for i,(d,v) in enumerate(zip(ds,c)):
        if v%gcd(d,M):
            return {'combination':U[i]}
    z=[0]*n
    for i,d in enumerate(ds):
        if d:z[i]=c[i]//d
    l=matvec(V,z,M)
    witness=[a0*pow(1+p,t,q)%q for a0,t in zip(a,l)]
    number=prod(gcd(ds[i],M) if i<len(ds) else M for i in range(n))
    return {'solucion':witness,'numero_soluciones':number,'U':U,'D':D,'V':V,'c':c}


def solve(s):
    p,r,a,rows=parse(s);q=p**r;M=q//p
    base={'sha256_entrada':digest(s)}
    ans=core(p,r,a,rows)
    if 'solucion' in ans:
        return dict(base,estado='unico' if ans['numero_soluciones']==1 else 'multiple',**ans)
    lo,hi=0,len(rows)
    while hi-lo>1:
        mid=(lo+hi)//2
        if 'solucion' in core(p,r,a,rows[:mid]):lo=mid
        else:hi=mid
    ans=core(p,r,a,rows[:hi]);prev=core(p,r,a,rows[:hi-1])['solucion']
    out=dict(base,estado='incompatible',primer_paso=rows[hi-1]['id'],prefijo=prev)
    if 'bad_residue' in ans:
        return dict(out,tipo='residuo_mod_p',residuo=ans['residue'])
    cs=ans['combination'];rs=ratios(p,r,a,rows[:hi]);rho=mul(rs,cs,q)
    d=gcd(M,*[sum(c*z['exponentes'][j] for c,z in zip(cs,rows[:hi])) for j in range(len(a))])
    return dict(out,tipo='combinacion',combinacion={z['id']:c for z,c in zip(rows[:hi],cs) if c},divisor=d,residuo=rho)


def invertible(A,p):
    """Separate finite-field elimination to verify change-of-basis matrices."""
    n=len(A);B=[[v%p for v in row] for row in A]
    for j in range(n):
        i=next((i for i in range(j,n) if B[i][j]),None)
        if i is None:return False
        B[j],B[i]=B[i],B[j]
        for k in range(j+1,n):
            z=B[k][j]*pow(B[j][j],-1,p)%p
            B[k]=[(x-z*y)%p for x,y in zip(B[k],B[j])]
    return True


def mm(A,B,M,n):
    cols=list(zip(*B)) if B else [()]*n
    return [[sum(x*y for x,y in zip(row,col))%M for col in cols] for row in A]


def verify(s,result):
    """Checks the certificate; never calls solve(), core() or diagonalize()."""
    try:
        p,r,a,rows=parse(s);q=p**r;M=q//p;n=len(a);m=len(rows)
        if result['sha256_entrada']!=digest(s):return False
        def compatible(x,rr):
            return (isinstance(x,list) and len(x)==n and all(type(v)==int and 0<v<q and v%p==u for u,v in zip(a,x)) and all(mul(x,z['exponentes'],q)==z['rhs']%q for z in rr))
        def matrix(A,k,l):return isinstance(A,list) and len(A)==k and all(isinstance(row,list) and len(row)==l and all(type(v)==int and 0<=v<M for v in row) for row in A)
        state=result['estado']
        if state=='incompatible':
            i=next((i for i,z in enumerate(rows) if z['id']==result['primer_paso']),None)
            if i is None or not compatible(result['prefijo'],rows[:i]):return False
            rs=ratios(p,r,a,rows[:i+1])
            if result['tipo']=='residuo_mod_p':return rs[-1]%p!=1 and result['residuo']==rs[-1]%p
            if result['tipo']!='combinacion' or any(u%p!=1 for u in rs):return False
            cd=result['combinacion'];ids={z['id'] for z in rows[:i+1]}
            if not isinstance(cd,dict) or not cd.keys()<=ids or rows[i]['id'] not in cd or any(type(v)!=int or not 0<v<M for v in cd.values()):return False
            cs=[cd.get(z['id'],0) for z in rows[:i+1]]
            d=gcd(M,*[sum(c*z['exponentes'][j] for c,z in zip(cs,rows[:i+1])) for j in range(n)])
            rho=mul(rs,cs,q)
            # Principal units raised to multiples of d lie in 1+p*d Z/p^r.
            return result['divisor']==d and result['residuo']==rho and rho%(p*d)!=1
        if state not in ('unico','multiple') or not compatible(result['solucion'],rows):return False
        U,D,V,c=(result[k] for k in ('U','D','V','c'))
        if not matrix(U,m,m) or not matrix(D,m,n) or not matrix(V,n,n) or not matrix([c],1,m):return False
        if not invertible(U,p) or not invertible(V,p):return False
        if any(D[i][j] for i in range(m) for j in range(n) if i!=j):return False
        A=[z['exponentes'] for z in rows];rs=ratios(p,r,a,rows)
        if mm(mm(U,A,M,n),V,M,n)!=D:return False
        # Verify transformed RHS multiplicatively, without using plog().
        if any(pow(1+p,v,q)!=mul(rs,row,q) for v,row in zip(c,U)):return False
        ds=[D[i][i] if i<min(m,n) else 0 for i in range(m)]
        if any(v%gcd(d,M) for d,v in zip(ds,c)):return False
        count=prod(gcd(ds[i],M) if i<len(ds) else M for i in range(n))
        return type(result['numero_soluciones'])==int and result['numero_soluciones']==count and state==('unico' if count==1 else 'multiple')
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError):return False


if __name__=='__main__':
    import sys
    spec=json.load(sys.stdin);result=solve(spec)
    if not verify(spec,result):raise RuntimeError('invalid certificate')
    print(json.dumps(result,ensure_ascii=False,indent=2))
