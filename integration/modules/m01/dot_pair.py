"""One/two-reading optimization on an affine space over a prime field."""
import argparse, json

def add(basis, vec, p):
    vec = [x % p for x in vec]
    for i, row in basis.items():
        a = vec[i]
        if a:
            vec = [(x-a*y)%p for x,y in zip(vec,row)]
    if not any(vec):
        return False
    i = next(i for i,v in enumerate(vec) if v)
    u = pow(vec[i],-1,p)
    basis[i] = [x*u%p for x in vec]
    return True

def reduce(basis, vec, p):
    vec = [x % p for x in vec]
    for i,row in basis.items():
        if (a:=vec[i]):
            vec = [(x-a*y)%p for x,y in zip(vec,row)]
    return vec

def plan(p,A,b,c,R,cost=None):
    if type(p) is not int or not 2 <= p <= 65521 or any(p%i==0 for i in range(2,1+__import__('math').isqrt(p))):
        raise ValueError('p debe ser primo y no superar 65521')
    d=len(c)
    if not d or len(A)!=len(b) or any(len(r)!=d or any(type(v) is not int for v in r) for r in [*A,*R,c]) or any(type(v) is not int for v in b):
        raise ValueError('dimensiones o entradas no válidas')
    cost=[1]*len(R) if cost is None else cost
    if len(cost)!=len(R) or any(type(v) is not int or v<0 for v in cost):
        raise ValueError('costes no válidos')
    B={}
    for r,v in zip(A,b):
        add(B,[*r,v],p)
        if d in B:
            return dict(estado='inconsistente')
    K={i:r[:-1] for i,r in B.items()}
    t=reduce(K,c,p)
    if not any(t):
        value=-reduce(B,[*c,0],p)[-1]%p
        return dict(estado='identificado',lecturas=[],coste=0,valor=value)
    j=next(i for i,x in enumerate(t) if x)
    inv=pow(t[j],-1,p)
    groups={}
    single=pair=None
    full=dict(K)
    for k,row in enumerate(R):
        r=reduce(K,row,p)
        add(full,r,p)
        a=r[j]*inv%p
        s=[(x-a*y)%p for x,y in zip(r,t)]
        if not any(s):
            if a:
                f=(cost[k],k,a)
                single=f if single is None else min(f,single)
            continue
        u=pow(next(x for x in s if x),-1,p)
        key=tuple(x*u%p for x in s)
        slope=a*u%p
        entry=(cost[k],k,slope,u)
        best=groups.get(key,[])
        for other in best:
            if other[2]!=slope:
                o,i,h,v=other
                f=(o+cost[k],i,k,v,u,h,slope)
                pair=f if pair is None else min(f,pair)
                break
        # Keep the cheapest two distinct slopes; only those can be queried later.
        best=sorted([*best,entry])
        groups[key]=[best[0]]+[x for x in best[1:] if x[2]!=best[0][2]][:1]
    if single is not None:
        w,k,a=single
        reading=[k]
        multipliers=[pow(a,-1,p)]
    elif pair is not None:
        w,i,k,v,u,h,s=pair
        q=pow((h-s)%p,-1,p)
        reading=[i,k]
        multipliers=[v*q%p,-u*q%p]
    elif not any(reduce(full,c,p)):
        return dict(estado='requiere_al_menos_tres')
    else:
        # Build direction solving all homogeneous observations and c*x=1.
        E={}
        for r in full.values():
            add(E,[*r,0],p)
        add(E,[*c,1],p)
        v=[0]*d
        for i,r in reversed(list(E.items())):
            v[i]=(r[-1]-sum(r[k]*v[k] for k in range(d) if k!=i))%p
        return dict(estado='no_identificable_con_catalogo',direccion=v)
    left=[(x-sum(a*R[i][j] for i,a in zip(reading,multipliers)))%p for j,x in enumerate(c)]
    offset=-reduce(B,[*left,0],p)[-1]%p
    return dict(estado='plan',lecturas=reading,coste=w,multiplicadores=multipliers,offset=offset)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('entrada')
    args=parser.parse_args()
    with open(args.entrada) as f:
        print(json.dumps(plan(**json.load(f)),ensure_ascii=False,indent=2))
