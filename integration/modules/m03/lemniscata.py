"""All-order symmetric lift criterion and independent finite checks."""
from math import factorial, comb
from fractions import Fraction
from levantamientos_r import solve,verify


def coeffs(N,q=None):
    # D² a^i = i(i-1)a^(i-2) - i(i+1)a^(i+2).
    a=[0]*(N+1); row=[1]
    for t in range((N+1)//2):
        a[2*t+1]=row[0]
        if 2*t+1+2>N:break
        nxt=[0]*(len(row)+1)
        for j in range(t%2,len(row),2):
            v=row[j];i=2*j+1
            if j:nxt[j-1]+=v*i*(i-1)
            nxt[j+1]-=v*i*(i+1)
        row=[v%q for v in nxt] if q else nxt
    return a


def lagrange(p,n,r):
    q=p**r;m=(n-1)//4
    h=[comb(2*j,j)*pow(4**j*(4*j+1),-1,q)%q for j in range(m+1)]
    g=[1]
    for k in range(1,m+1):
        g.append(pow(k,-1,q)*sum(((1-n)*j-k)*h[j]*g[k-j] for j in range(1,k+1))%q)
    return factorial(n-1)*g[m]%q


def ratio(a,p,n,q):
    j=p-1-n
    return factorial(n)*a[j]**2*pow(factorial(j)*a[n]**2,-1,q)%q


def invariant(a,p,n,q):
    return pow(ratio(a,p,n,q),p-3,q)*pow(ratio(a,p,1,q),2*n+1-p,q)%q


def spec(p,r,ns):
    q=p**r;a=coeffs(p-2,q)
    return dict(p=p,r=r,residuos=[a[p-2]%p],ecuaciones=[dict(id=f'par_grado_{n}',exponentes=[2*n+1-p],rhs=ratio(a,p,n,q)) for n in ns])


def v2(x):
    if not x:raise ValueError('zero has infinite valuation')
    return (abs(x)&-abs(x)).bit_length()-1


def v2q(f):return v2(f.numerator)-v2(f.denominator)


def hensel(p,r,e,b,a):
    # x^e=b, known unit solution a mod p, e prime to p (may be negative).
    x=a
    assert (pow(x,e,p)-b)%p==0 and e%p
    for k in range(1,r):
        q=p**(k+1);base=q//p
        d=(b-pow(x,e,q))%q
        assert d%base==0
        x+=base*(d//base*pow(e*pow(x,e-1,p),-1,p)%p)
        assert pow(x,e,q)==b%q
    return x


def corrected_small(p,r):
    assert p in (7,11)
    q=p**r;a=coeffs(p-2,q);K=a[p-2];lam=K
    kap=hensel(p,r,p-3,factorial(p-2)*pow(K,-2,q)%q,K%p)
    weights={}
    for n in range(1,p-1,4):
        j=p-1-n
        weights[n]=lam*pow(kap,n-1,q)*a[n]*pow(factorial(n)*a[j],-1,q)%q
    assert weights[1]==1 and all(weights[n]==weights[p-1-n] and weights[n]%p==1 for n in weights)
    for n,c in weights.items():assert (c*factorial(n)*a[p-1-n]-lam*pow(kap,n-1,q)*a[n])%q==0
    return dict(p=p,r=r,lambda_prefactor=lam,kappa=kap,pesos=weights)


def main():
    import json
    a=coeffs(401)
    assert a[:10]==[0,1,0,0,0,-12,0,0,0,3024]
    for n in range(1,402,4):assert v2(a[n])==(n-1)//2
    checks=0
    from math import isqrt
    for p in range(19,402,4):
        if any(p%d==0 for d in range(2,isqrt(p)+1)):continue
        def D(n):
            j=p-1-n
            return Fraction(factorial(n)*a[j]**2,factorial(j)*a[n]**2)
        z=(p-3)*v2q(D(5))+(11-p)*v2q(D(1))
        m=(p-3)//4;s=m.bit_count()
        assert v2q(D(1))==s and z!=0 and m>2*s
        assert z==(p-3)*((p-6).bit_count()-2)+(11-p)*s
        checks+=1
    small=[corrected_small(p,r) for p in (7,11) for r in range(2,13)]
    detailed=[]
    for p in (19,359,839):
        for r in (2,3,4):
            q=p**r;a=coeffs(p-2,q)
            for n in {1,5,9,p-2,p-6,p-10}:assert a[n]==lagrange(p,n,r)
            partial=spec(p,r,[1,5]);full=spec(p,r,[1,5,9]);c0=solve(partial);c1=solve(full)
            assert verify(partial,c0) and verify(full,c1)
            detailed.append(dict(p=p,r=r,I5=invariant(a,p,5,q),I9=invariant(a,p,9,q),
                                 grado5=c0,grado9=c1))
    print(json.dumps(dict(valuaciones_2_adicas=101,primos_controlados=checks,pequenos=small,levantamientos=detailed),indent=2,ensure_ascii=False))

if __name__=='__main__':main()
