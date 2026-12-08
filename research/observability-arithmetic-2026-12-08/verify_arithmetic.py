"""Finite arithmetic observability controls; independent of IAMath stable code."""
from fractions import Fraction


def mu(n):
    sign=1
    p=2
    while p*p<=n:
        if n%p==0:
            n//=p
            if n%p==0:
                return 0
            sign=-sign
        p+=1
    return -sign if n>1 else sign


def parts(n,Y,mutation=None):
    I=II=0
    for d in range(1,n+1):
        if n%d:
            continue
        for e in range(1,n//d+1):
            if n%(d*e):
                continue
            small=(d<Y and e<Y) if mutation=='strict-small' else (d<=Y and e<=Y)
            large=(d>=Y and e>=Y) if mutation=='overlap' else (d>Y and e>Y)
            if small:
                I+=(1 if mutation=='sign' else -1)*mu(d)*mu(e)
            if large:
                II+=mu(d)*mu(e)
    return I,II


def group(terms):
    result={}
    for m,q,a in terms:
        f=Fraction(m,q)
        result[f]=result.get(f,Fraction(0))+Fraction(a,q)
    return {f:c for f,c in result.items() if c}


def main():
    count=support=0
    for Y in range(1,11):
        for n in range(1,101):
            I,II=parts(n,Y)
            assert I+II==mu(n)*(1-2*(n<=Y))
            count+=1
            support+=n>Y
    for variant in ('sign','strict-small','overlap'):
        assert sum(parts(2,1,variant))!=mu(2)
    assert group([(8,91,2),(16,182,-4)])=={}
    assert group([(8,91,2),(16,182,-4),(24,273,1)])=={Fraction(8,91):Fraction(1,273)}
    print(f'{count} identities; {support} on support; 3 mutations rejected; 2 rational grouping controls')
    print('Finite external controls only; no analytic proof or IAMath integration certified.')


if __name__=='__main__':
    main()
