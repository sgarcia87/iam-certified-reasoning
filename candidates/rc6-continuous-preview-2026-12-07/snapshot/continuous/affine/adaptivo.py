"""Exact minimax on at most two nonrepeated measurements; rational affine segments."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations,combinations_with_replacement

@dataclass(frozen=True)
class Interval:
    lo: F
    hi: F
    left: bool=True
    right: bool=True
    def has(self,y):
        return (y>self.lo or self.left and y==self.lo) and (y<self.hi or self.right and y==self.hi)

def clip(poly,a,b,c): # a*t + b*s + c >= 0
    out=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        u=a*p[0]+b*p[1]+c;v=a*q[0]+b*q[1]+c
        if u>=0:out.append(p)
        if (u<0<v or v<0<u):
            out.append(tuple(x+(y-x)*u/(u-v) for x,y in zip(p,q)))
    return list(dict.fromkeys(out))

SQUARE=[(F(0),F(0)),(F(1),F(0)),(F(1),F(1)),(F(0),F(1))]
class Model:
    def __init__(self,states,radii,costs,tol):
        self.r=tuple(map(F,radii)); self.c=tuple(map(F,costs)); self.tol=F(tol)
        assert len(self.r)==len(self.c)>0 and min(self.r)>=0 and min(self.c)>0 and self.tol>=0
        self.S=[tuple((F(a),F(b)-F(a)) for a,b in s) for s in states]
        assert self.S and all(len(s)==len(self.r)+1 for s in self.S)
    def readings(self,i):
        return [Interval(min(a,a+b)-self.r[i],max(a,a+b)+self.r[i]) for s in self.S for a,b in [s[i+1]]]
    def worst_prior(self):
        h=[a for s in self.S for a in (s[0][0],sum(s[0]))]
        return max(h)-min(h)
    def bad(self,i,j=None): # first probe i, optional second j
        out=[];ri=self.r[i]
        for A,B in combinations_with_replacement(self.S,2):
            a0,a1=A[i+1];b0,b1=B[i+1]
            d=(a1,-b1,a0-b0)
            P=clip(SQUARE,*d[:2],d[2]+2*ri)
            P=clip(P,-d[0],-d[1],-d[2]+2*ri)
            if j is not None:
                a,b=A[j+1];c,e=B[j+1];r=2*self.r[j]
                P=clip(P,b,-e,a-c+r);P=clip(P,-b,e,c-a+r)
            h=(A[0][1],-B[0][1],A[0][0]-B[0][0])
            for sign in (-1,1):
                Q=clip(P,sign*h[0],sign*h[1],sign*h[2]-self.tol)
                for side in (-1,1):
                    R=clip(Q,*(side*x for x in d))
                    v=[]
                    for t,s in R:
                        x=a0+a1*t;y=b0+b1*s
                        v.append((max(x,y)-ri,min(x,y)+ri,sign*(h[0]*t+h[1]*s+h[2])>self.tol))
                    if not any(k for _,_,k in v):continue
                    lo=min(x for x,_,_ in v);hi=max(y for _,y,_ in v)
                    out.append(Interval(lo,hi,any(x==lo and k for x,_,k in v),any(y==hi and k for _,y,k in v)))
        return tuple(sorted(set(out),key=lambda q:(q.lo,q.hi,q.left,q.right)))
    def plan(self):
        n=len(self.r)
        if self.worst_prior()<=self.tol:
            return dict(adaptive=(0,None), fixed=(0,()), policies={})
        fixed=[];adaptive=[];policies={};failures={}
        for i in range(n):
            acts=[None]+sorted((j for j in range(n) if j!=i),key=lambda j:(self.c[j],j))
            bad={j:self.bad(i,j) for j in acts}
            if not bad[None]:fixed.append((self.c[i],(i,)))
            fixed.extend((self.c[i]+self.c[j],(i,j)) for j in acts[1:] if j>i and not bad[j])
            pts=sorted({x for v in [*bad.values(),self.readings(i)] for b in v for x in (b.lo,b.hi)})
            rows=[]
            for a,b in zip(pts,pts[1:]):
                rows.extend([(a,a,a),(a,b,(a+b)/2)])
            rows.append((pts[-1],pts[-1],pts[-1]))
            policy=[]
            for a,b,y in rows:
                if not any(r.has(y) for r in self.readings(i)):continue
                for j in acts:
                    if not any(r.has(y) for r in bad[j]):
                        policy.append((a,b,j))
                        break
                else:
                    failures[i]=y
                    break
            else:
                cost=self.c[i]+max(0 if j is None else self.c[j] for _,_,j in policy)
                adaptive.append((cost,i));policies[i]=policy
        return dict(adaptive=min(adaptive) if adaptive else None,
                    fixed=min(fixed) if fixed else None, policies=policies,failures=failures)
    @staticmethod
    def action(policy,y):
        y=F(y)
        for a,b,j in policy:
            if a==y==b or a<y<b:return j
        raise ValueError('incompatible first reading')
