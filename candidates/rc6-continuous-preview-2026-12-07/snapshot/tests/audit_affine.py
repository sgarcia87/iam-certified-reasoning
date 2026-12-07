"""Independent exact reference: enumerate vertices in (t,s,y), no clipping or verifier helpers.
Projection endpoints from polyhedron vertices; posterior strips checked with a separate
2D intersection reference. No prechosen grid; enumerate every critical singleton/open cell.
"""
import sys,json,random,itertools,copy
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'continuous'))
from adapter import parse,check,produce
from follow_continuous import follow_verified
from itertools import combinations,combinations_with_replacement

def det(a,b,c):return a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
def verts3(rows):
    # Scale each row to integer coefficients to keep Cramer's rule fast.
    from math import lcm
    rr=[]
    for a,b,c,d in rows:
        v=[F(x) for x in (a,b,c,d)];L=lcm(*(x.denominator for x in v));rr.append(tuple(int(x*L) for x in v))
    out=set()
    for ra,rb,rc in combinations(rr,3):
        a,b,c=(x[:3] for x in (ra,rb,rc));D=det(a,b,c)
        if not D:continue
        x=det((ra[3],a[1],a[2]),(rb[3],b[1],b[2]),(rc[3],c[1],c[2]));y=det((a[0],ra[3],a[2]),(b[0],rb[3],b[2]),(c[0],rc[3],c[2]));z=det((a[0],a[1],ra[3]),(b[0],b[1],rb[3]),(c[0],c[1],rc[3]));
        if D<0:D,x,y,z=-D,-x,-y,-z
        if all(a*x+b*y+c*z<=d*D for a,b,c,d in rr):out.add((F(x,D),F(y,D),F(z,D)))
    return out

def verts2(rows):
    out=set()
    for (a,b,c),(d,e,f) in combinations(rows,2):
        k=a*e-b*d
        if not k:continue
        x,y=F(c*e-b*f,k),F(a*f-c*d,k)
        if all(a*x+b*y<=c for a,b,c in rows):out.add((x,y))
    return out
BOX=[(-1,0,0),(1,0,1),(0,-1,0),(0,1,1)]
class Ref:
    def __init__(self,m):
        self.S=[[(F(a),F(b)-F(a)) for a,b in s] for s in m['states']];self.r=list(map(F,m['radii']));self.c=list(map(F,m['costs']));self.tol=F(m['tolerance']);self.n=len(self.r)
    def target(self,A,B,t,s):return A[0][0]+A[0][1]*t-B[0][0]-B[0][1]*s
    def common(self,A,B,j):
        a,b=A[j+1];c,d=B[j+1];r=2*self.r[j];return [(b,-d,c-a+r),(-b,d,a-c+r)]
    def read_rows(self,A,B,i):
        a,b=A[i+1];c,d=B[i+1];r=self.r[i]
        return [(b,0,-1,r-a),(-b,0,1,r+a),(0,d,-1,r-c),(0,-d,1,r+c)]
    def ranges(self,i):return [(min(a,a+b)-self.r[i],max(a,a+b)+self.r[i]) for S in self.S for a,b in [S[i+1]]]
    def bad_at(self,i,j,y):
        for A,B in combinations_with_replacement(self.S,2):
            rows=BOX+[(a,b,d-c*y) for a,b,c,d in self.read_rows(A,B,i)]
            if j is not None:rows+=self.common(A,B,j)
            if any(abs(self.target(A,B,t,s))>self.tol for t,s in verts2(rows)):return True
        return False
    def points(self,i,j):
        pts=set()
        for A,B in combinations_with_replacement(self.S,2):
            rows=[(a,b,0,c) for a,b,c in BOX]+self.read_rows(A,B,i)
            if j is not None:rows += [(a,b,0,c) for a,b,c in self.common(A,B,j)]
            h=(A[0][1],-B[0][1],A[0][0]-B[0][0])
            for sign in (-1,1):
                v=verts3(rows+[(-sign*h[0],-sign*h[1],0,sign*h[2]-self.tol)])
                if any(sign*self.target(A,B,t,s)>self.tol for t,s,y in v):pts.update((min(y for t,s,y in v),max(y for t,s,y in v)))
        return pts
    def fixed_width(self,J):
        w=F(0)
        for A,B in combinations_with_replacement(self.S,2):
            rows=BOX+[row for j in J for row in self.common(A,B,j)]
            for t,s in verts2(rows):w=max(w,abs(self.target(A,B,t,s)))
        return w
    def optimum(self):
        if self.fixed_width(())<=self.tol:return F(0),0
        scores=[];checks=0
        for i in range(self.n):
            acts=[None]+[j for j in range(self.n) if j!=i];pts={x for ab in self.ranges(i) for x in ab}
            for j in acts:pts.update(self.points(i,j))
            pts=sorted(pts);maxcost=F(0)
            for y in pts+[(a+b)/2 for a,b in zip(pts,pts[1:])]:
                if not any(a<=y<=b for a,b in self.ranges(i)):continue
                costs=[]
                for j in acts:
                    checks+=1
                    if not self.bad_at(i,j,y):costs.append(F(0) if j is None else self.c[j])
                if not costs:break
                maxcost=max(maxcost,min(costs))
            else:scores.append(self.c[i]+maxcost)
        return min(scores,default=None),checks
    def fixed_opt(self):
        return min((sum(self.c[j] for j in J) for k in range(self.n+1) for J in combinations(range(self.n),k) if self.fixed_width(J)<=self.tol),default=None)

def request(p):return {'module':'m09','operation':'affine_probe_adaptive2','problem':p}
def actual(c):return None if c['bound'] is None else F(c['bound'])
def run():
    r=random.Random(813729);models=[]
    # Strict equality vs failure arbitrarily close; degenerate point segments, zero noise, fractional costs.
    for n in (1,2,7,1009,100003):
        eps=F(1,2*n+2)
        for d in (-1,0,1):
            models.append({'states':[[[0,1],[0,1]]],'radii':[str(eps)],'costs':['7/3'],'tolerance':str(2*eps+d*eps/10000)})
            models.append({'states':[[[0,1],[0,1]],[[0,0],[0,1]]],'radii':[0],'costs':['5/2'],'tolerance':str(1+d*eps/10000)})
    for _ in range(48):
        n=r.randrange(1,5);states=[[[str(F(r.randrange(-8,9),r.choice([1,2,3,7]))) for _ in range(2)] for j in range(n+1)] for k in range(r.randrange(1,4))]
        models.append(dict(states=states,radii=[str(F(r.randrange(3),4)) for i in range(n)],costs=[str(F(r.randrange(1,8),r.choice([1,2,3]))) for i in range(n)],tolerance=str(F(r.randrange(0,8),2))))
    weighted=json.loads((ROOT/'examples/affine_weighted.json').read_text())['problem'];unit=copy.deepcopy(weighted);unit['costs']=[1]*4
    models.extend([weighted,unit]);counts=Counter();checks=0;cheaper=0;continuations=0;mutations=0;prefixes=0
    for p in models:
        req=request(p);c=produce(req);R=Ref(p);v,n=R.optimum();checks+=n;assert v==actual(c),(p,v,c);assert check(req,c)
        counts['impossible' if v is None else 'zero' if v==0 else 'optimal']+=1
        for row in c['lower']:
            i=row['first'];y=F(row['y']);cheaper+=1
            expected={None}|{j for j in range(R.n) if i!=j and (v is None or R.c[i]+R.c[j]<v)}
            assert {a[0] for a in row['failures']}==expected
            for j in expected:assert R.bad_at(i,j,y);continuations+=1
        # All cells' exact endpoints and representatives; verify prefix policy matches posterior.
        if v is not None and v>0:
            i=c['first']
            for a,b,j in c['policy']:
                y=(F(a)+F(b))/2;out=follow_verified(p,c,[[i,str(y)]]);prefixes+=1
                assert out['status'] in ('awaiting','bounded');assert (out['next'] is None if j is None else out['next']['probe']==j)
                if j is None:assert F(out['width'])<=R.tol
        bads=[]
        for key,val in [('bound', '0' if v!=0 else '1'),('model','0'*64),('first',True),('policy',{}),('lower',{})]:
            b=copy.deepcopy(c);b[key]=val
            if b!=c:bads.append(b)
        if c['lower']:
            b=copy.deepcopy(c);b['lower'][0]['failures'][0][1][1]='-1';bads.append(b)
            b=copy.deepcopy(c);b['lower'][0]['failures'].pop();bads.append(b)
        for b in bads:assert not check(req,b),(p,b);mutations+=1
    assert Ref(unit).fixed_opt()==3 and Ref(unit).optimum()[0]==2
    assert Ref(weighted).fixed_opt()==5 and Ref(weighted).optimum()[0]==3
    out={'models':len(models),'directed_boundary':30,'random':48,'cost_cases':dict(counts),'posterior_checks':checks,'cheaper_first_probes':cheaper,'cheaper_continuations':continuations,'mutations_rejected':mutations,'policy_prefixes':prefixes,'unit_fixed':3,'unit_adaptive':2,'weighted_fixed':5,'weighted_adaptive':3}
    print(json.dumps(out,indent=2));(ROOT/'audit/independent_affine.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':run()
