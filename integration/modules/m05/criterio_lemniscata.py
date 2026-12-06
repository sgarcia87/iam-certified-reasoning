"""Symmetric corrected reflection modulo p^r, including nonunit coefficients.
Assumes p=3 mod 4 prime, p>=7; A at indices 4i+1, the first two reflected
pairs are units, and kappa0 is the prescribed nonzero reduction.
"""
from math import isqrt

def prime(p):return p>=2 and all(p%d for d in range(2,isqrt(p)+1))
def valuation(a,p,r):
    a%=p**r
    if not a:return r
    e=0
    while a%p==0:a//=p;e+=1
    return e

def factors(p,r):
    q=p**r;f=[1]
    for i in range(1,p):f.append(f[-1]*i%q)
    return [f[i] for i in range(1,p,4)]

def solve(p,r,A,kappa0):
    if not prime(p) or p<7 or p%4!=3 or r<1:raise ValueError('scope')
    q=p**r;m=(p-3)//4;A=[a%q for a in A];k0=kappa0%p;F=factors(p,r)
    if len(A)!=m+1 or not k0 or any(A[i]%p==0 for i in {0,1,m,m-1}):raise ValueError('unit anchors required')
    D=lambda i:F[i]*A[m-i]**2*pow(F[m-i]*A[i]**2,-1,q)%q
    R=D(1)*pow(D(0),-1,q)%q
    if R%p!=pow(k0,8,p):return {'status':'impossible','reason':'anchor residues','ratio':R}
    k=k0
    for s in range(1,r):
        mod=p**(s+1);err=(R-pow(k,8,mod))%mod
        assert err%p**s==0
        k+=p**s*((err//p**s)*pow(8*pow(k,7,p),-1,p)%p)
    assert pow(k,8,q)==R
    C=[]
    for i in range(m//2+1):
        j=m-i;n=4*i+1;t=4*j+1;v=valuation(A[i],p,r);w=valuation(A[j],p,r)
        if v!=w:return {'status':'impossible','reason':'unequal valuations','pair':[n,t],'kappa':k,'valuations':[v,w]}
        if v==r:C.append(1);continue
        qq=p**(r-v); B=A[i]//p**v;G=A[j]//p**v
        c=pow(k,n,qq)*B*pow(F[i]*G,-1,qq)%qq
        d=pow(k,t,qq)*G*pow(F[j]*B,-1,qq)%qq
        if c!=d or c%p!=1:return {'status':'impossible','reason':'pair incompatibility','pair':[n,t],'kappa':k,'reduced_modulus':qq,'required_c':[c,d]}
        C.append(c)
    assert check(p,r,A,kappa0,k,C)
    return {'status':'solved','kappa':k,'corrections':C}

def check(p,r,A,k0,k,C):
    q=p**r;m=(p-3)//4;F=factors(p,r)
    if k%p!=k0%p or len(C)!=m//2+1 or any(c%p!=1 for c in C):return False
    return all((C[min(i,m-i)]*F[i]*A[m-i]-pow(k,4*i+1,q)*A[i])%q==0 for i in range(m+1))
