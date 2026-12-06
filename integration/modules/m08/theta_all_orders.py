"""Finite independent checks of the all-order normalized logarithm.
No external dependencies. Direct binomial convolution in the curve variable;
separate integer derivative recurrence for the time variable.
"""
from math import comb, factorial, isqrt
from fractions import Fraction
import json

def vu(n,p):
    if n==0: raise ValueError('zero has infinite valuation')
    v=0
    while n%p==0: n//=p; v+=1
    return v,n

def unit_residue(a,b,p):
    if not a:return 0
    va,ua=vu(a,p); vb,ub=vu(b,p)
    assert va>=vb
    return ua*pow(ub,-1,p)%p if va==vb else 0

def h_coeffs(K,p,mod):
    a=[1]; unit=1; v=0
    for j in range(1,K):
        u,A=vu(2*j-1,p); w,B=vu(2*j,p)
        v+=u-w; assert v>=0
        unit=unit*A*pow(B,-1,mod)%mod
        a.append(unit*pow(p,v,mod)%mod)
    return a

def pack_convolution(A,B,mod):
    # Exact convolution with sufficiently wide digits in a power-of-two base.
    width=((min(len(A),len(B))*(mod-1)**2).bit_length()+7)//8
    def pack(a):return int.from_bytes(b''.join(x.to_bytes(width,'little') for x in a),'little')
    n=len(A)+len(B)-1
    z=(pack(A)*pack(B)).to_bytes(width*n,'little')
    return [int.from_bytes(z[i*width:(i+1)*width],'little')%mod for i in range(n)]

def check_curve(p,bound):
    E=p*p-1; K=bound//4
    S=max(vu(4*j+3,p)[0] for j in range(K))
    T=max(vu(4*k,p)[0] for k in range(1,K+1))
    M=S+T+2; mod=p**M
    h=h_coeffs(K,p,mod)
    a=[]
    # Compute p^S I and 1/Y modulo p^M, then convolve.
    for j in range(K):
        v,u=vu(4*j+3,p)
        a.append(h[j]*p**(S-v)*pow(u,-1,mod)%mod)
    c=pack_convolution(a,h,mod)
    reduced={}; min_positive=None
    for k in range(1,K+1):
        n=4*k; v,u=vu(n,p); z=c[k-1]
        if z:
            w,zu=vu(z,p)
        else:
            w,zu=M,0 # lower bound; enough to exclude a contribution
        val=n-p-1+E*(1+w-S-v)
        assert val>=0,(p,n,val)
        if val==0:
            assert z and (n-p-1)%E==0
            reduced[n]=(-1)**((n-p-1)//E)*zu*pow(u,-1,p)%p
        elif min_positive is None or val<min_positive:min_positive=val
    m=(p-3)//4; H=comb(2*m,m)*pow(4,-m,p)%p
    assert reduced=={p+1:H},(p,reduced)
    return dict(p=p,bound=4*K,coefficients=K,reduction=reduced,min_positive_valuation_lower_bound=min_positive)

def check_L(p,bound):
    E=p*p-1; K=(bound-1)//4
    S=max(vu(4*j+1,p)[0] for j in range(K+1))
    mod=p**(S+2); h=h_coeffs(K+1,p,mod)
    reduced={}
    for j,z in enumerate(h):
        n=4*j+1; v,u=vu(n,p)
        w,zu=vu(z,p) if z else (S+2,0)
        val=n-1+E*(w-v)
        assert val>=0
        if val==0:
            assert z and (n-1)%E==0
            reduced[n]=(-1)**((n-1)//E)*zu*pow(u,-1,p)%p
    assert reduced=={1:1,p*p:1}
    return dict(p=p,bound=4*K+1,coefficients=K+1,reduction=reduced)

def check_time(p,bound):
    # v=x^2 satisfies v''=2-6v^2, v(0)=v'(0)=0.
    # Its derivatives B_{4k+2} are integers; f_{4k+4}=B_{4k+2}/(4k+4)!.
    E=p*p-1; K=bound//4
    maxdeg=4*K
    vfact=0; t=maxdeg
    while t: t//=p; vfact+=t
    mod=p**(vfact+3)
    B=[2]
    for k in range(1,K):
        n=4*k
        B.append(-6*sum(comb(n,4*i+2)*B[i]*B[k-1-i] for i in range(k))%mod)
    facts=1; reduced={}; H=comb((p-3)//2,(p-3)//4)*pow(4,-((p-3)//4),p)%p
    for n in range(1,maxdeg+1):
        facts*=n
        if n%4:continue
        b=B[n//4-1]; v,u=vu(facts,p); w,bu=vu(b,p) if b else (vfact+3,0)
        val=n-p-1+E*(1+w-v)
        assert val>=0,(p,n,val)
        if val==0:
            assert b and (n-p-1)%E==0
            reduced[n]=(-1)**((n-p-1)//E)*bu*pow(u,-1,p)%p
    expected={}; r=0
    while p**(2*r+1)+1<=maxdeg:
        s=0
        while (n:=p**(2*r+1)+p**(2*s))<=maxdeg:
            expected[n]=H*(-1)**(r+s)%p;s+=1
        r+=1
    assert reduced==expected,(p,reduced,expected)
    return dict(p=p,bound=maxdeg,coefficients=K,reduction=reduced)

def check_composed_first(p):
    m=(p-3)//4; u=3*m+2
    H=Fraction(comb(2*m,m),4**m)
    L3p=Fraction(comb(2*u,u),4**u*3*p)
    z=H*L3p
    assert unit_residue(z.numerator,z.denominator,p)==2*pow(3,-1,p)%p
    assert (pow(3,-1,p)+unit_residue(z.numerator,z.denominator,p))%p==1
    return p

def main():
    # The curve calculations go through p^3 + 4p^2 for four primes,
    # crossing the range of the new large-degree valuation bound.
    bounds=[(p,p**3+4*p*p) for p in (7,11,19,23)]+[(p,4*p*p+4*p) for p in (31,43,47,59,67,71,79,83)]
    curve=[check_curve(p,n) for p,n in bounds]
    logarithm=[check_L(p,n) for p,n in bounds]
    time=[check_time(7,7**4+7),check_time(11,11**3+11**2)]
    mixed=[check_composed_first(p) for p in range(7,1201,4) if all(p%d for d in range(2,isqrt(p)+1))]
    return dict(curve=curve,formal_log=logarithm,time=time,coordinate_mixing_primes=len(mixed),curve_coefficients=sum(x['coefficients'] for x in curve),formal_log_coefficients=sum(x['coefficients'] for x in logarithm),time_coefficients=sum(x['coefficients'] for x in time))
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
