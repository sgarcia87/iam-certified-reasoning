"""M12: exact two-variable affine congruences and ramified coefficient visibility.
No language model and no third-party dependencies. Mathematical certificates are
conditional on the supplied typed premises. Limits bound resource use, not truth.
"""
from math import gcd, isqrt
import json

def prime(p):
    return p>=2 and all(p%d for d in range(2,isqrt(p)+1))

def integer(x,lo,hi):
    return type(x) is int and lo<=x<=hi

def validate(o):
    if type(o) is not dict: return False
    if o.get('kind')=='C' and set(o)=={'kind','premise','claim'}:
        return all(type(a) is list and len(a)==4 and all(integer(v,-100000,100000) for v in a[:3]) and integer(a[3],1,100000) for a in (o['premise'],o['claim']))
    if o.get('kind')=='T' and set(o)=={'kind','p','n','order','scale','precision','normalization','domain'}:
        p,n,r,s,K=(o[k] for k in ('p','n','order','scale','precision'))
        return (integer(p,3,100000) and prime(p) and integer(n,p+1,100000) and integer(r,0,100000) and integer(s,0,100000) and type(K) is list and 1<=len(K)<=2 and all(integer(k,0,10**18) for k in K) and o['normalization']=='theta_pi_n_minus_p_minus_1' and o['domain']=='Zp')
    return False

def v_p(n,p):
    assert n>0
    v=0
    while n%p==0: n//=p;v+=1
    return v

def factorial_v(n,p):
    v=0
    while n: n//=p;v+=n
    return v

def holds(row,point):
    a,b,c,m=row;x,y=point
    return (a*x+b*y-c)%m==0

def solve(o):
    if not validate(o): return None
    if o['kind']=='C':
        a,b,c,m=o['premise'];u,v,w,t=o['claim']
        g1=gcd(a,m);g=gcd(g1,b)
        if c%g:
            return {'verdict':'I','gcd':g}
        h=g1//g;ell=m//g1
        y0=0 if h==1 else (c//g)*pow(b//g,-1,h)%h
        inv=0 if ell==1 else pow(a//g1,-1,ell)
        x0=((c-b*y0)//g1)*inv%ell
        step=(-(b*h)//g1)*inv%ell
        origin=[x0,y0];basis=[[ell,0],[step,h]]
        cert={'origin':origin,'basis':basis,'index':m//g}
        if not holds(o['claim'],origin):
            return {'verdict':'B',**cert,'witness':origin}
        for dx,dy in basis:
            z=[x0+dx,y0+dy]
            if not holds(o['claim'],z):
                return {'verdict':'B',**cert,'witness':z}
        return {'verdict':'A',**cert}
    p,n,r,s,ks=(o[k] for k in ('p','n','order','scale','precision'))
    if r>n:
        return {'verdict':'B','threshold':None,'visible':[False]*len(ks),'collision':[0,1]}
    v=n-p-1+(p*p-1)*(s+factorial_v(n,p)-factorial_v(n-r,p))
    ok=[K>v for K in ks]
    return {'verdict':'A' if all(ok) else 'U' if any(ok) else 'B','threshold':v+1,'visible':ok,'collision':None if all(ok) else [0,1]}

def verify(o,c):
    """Independent certificate checks: lattice index and congruences, or direct
    factors of a falling factorial. No call to solve()."""
    if not validate(o) or type(c) is not dict:return False
    try:
        tag=c['verdict']
        if o['kind']=='C':
            a,b,k,m=o['premise'];u,v,w,t=o['claim'];g=gcd(gcd(a,b),m)
            if tag=='I':return set(c)=={'verdict','gcd'} and type(c['gcd']) is int and c['gcd']==g and k%g!=0
            if tag not in ('A','B') or set(c)!=({'verdict','origin','basis','index'}|({'witness'} if tag=='B' else set())):return False
            pt=c['origin'];B=c['basis'];idx=c['index']
            def pair(q):return type(q) is list and len(q)==2 and all(type(v) is int for v in q)
            if not pair(pt) or type(B) is not list or len(B)!=2 or not all(pair(q) for q in B) or type(idx) is not int:return False
            if k%g or not holds(o['premise'],pt) or not all(holds([a,b,0,m],q) for q in B):return False
            if abs(B[0][0]*B[1][1]-B[0][1]*B[1][0])!=idx or idx!=m//g:return False
            # Index equality proves the basis spans the entire kernel.
            if tag=='A':return holds(o['claim'],pt) and all(holds([u,v,0,t],q) for q in B)
            z=c['witness'];return pair(z) and holds(o['premise'],z) and not holds(o['claim'],z)
        if set(c)!={'verdict','threshold','visible','collision'}:return False
        p,n,r,s,ks=(o[k] for k in ('p','n','order','scale','precision'))
        if r>n:v=None
        else:
            v=n-p-1+(p*p-1)*(s+sum(v_p(j,p) for j in range(n-r+1,n+1)))+1
        vis=[v is not None and k>=v for k in ks]
        want='A' if all(vis) else 'U' if any(vis) else 'B'
        return (tag==want and (c['threshold'] is None if v is None else type(c['threshold']) is int and c['threshold']==v) and type(c['visible']) is list and all(type(z) is bool for z in c['visible']) and c['visible']==vis and c['collision']==(None if all(vis) else [0,1]))
    except (KeyError,TypeError,ValueError,IndexError):return False

if __name__=='__main__':
    x={'kind':'C','premise':[7,-3,0,49],'claim':[1,-1,0,7]}
    c=solve(x);assert verify(x,c);print(json.dumps(c,indent=2))
