"""Verification-only module. Exact; uses no policy search or numerical packages."""
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement
import hashlib,json

def encode(o):
    return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()

def q(x):
    if type(x) is int:return F(x)
    if type(x) is str:return F(x)
    raise ValueError('rational required')

def shape(d,fields):
    if type(d) is not dict or set(d)!=set(fields.split()):raise ValueError('fields')

class Data:
    def __init__(self,m):
        shape(m,'states radii costs tolerance')
        self.r=list(map(q,m['radii']));self.c=list(map(q,m['costs']));self.n=len(self.r)
        self.tol=q(m['tolerance'])
        self.S=[[(q(a),q(b)-q(a)) for a,b in s] for s in m['states']]
        if not (len(self.c)==self.n>0 and min(self.r)>=0 and min(self.c)>0 and self.tol>=0
                and self.S and all(len(s)==self.n+1 for s in self.S)):raise ValueError('model')
    def overlaps(self,i,y):
        return any(l<=y<=u for l,u in self.range(i))
    def range(self,i):
        r=self.r[i]
        return [(min(a,a+b)-r,max(a,a+b)+r) for s in self.S for a,b in [s[i+1]]]
    def at(self,w,i):
        k,t=w;a,b=self.S[k][i];return a+b*t
    def parse_world(self,w):
        k,t=w;t=q(t)
        if type(k) is not int or not (0<=k<len(self.S) and 0<=t<=1):raise ValueError('world')
        return k,t
    def probe(self,i):
        if type(i) is not int or not 0<=i<self.n:raise ValueError('probe')
        return i

def vertices(A):
    for (a,b,c),(d,e,f) in combinations(A,2):
        k=a*e-b*d
        if not k:continue
        x,y=(c*e-b*f)/k,(a*f-c*d)/k
        if all(a*x+b*y<=c for a,b,c in A):yield x,y

BOX=[tuple(map(F,a)) for a in ((-1,0,0),(1,0,1),(0,-1,0),(0,1,1))]
def region(D,A,B,i,j,l,u):
    a,b=A[i+1];c,d=B[i+1];r=D.r[i]
    # Both reading bands meet the cell and each other.
    open_tests=[(b,0,u+r-a),(-b,0,a-l+r),(0,d,u+r-c),(0,-d,c-l+r)]
    rows=BOX+open_tests+[(b,-d,c-a+2*r),(-b,d,a-c+2*r)]
    if j is not None:
        a,b=A[j+1];c,d=B[j+1];r=D.r[j]
        rows.extend([(b,-d,c-a+2*r),(-b,d,a-c+2*r)])
    V=list(vertices(rows))
    # For an open cell every one of the four constraints must be strict.
    # Convex averaging gives a single strictly feasible point iff each
    # constraint can individually be strict at some vertex.
    if l!=u and not all(any(a*x+b*y<c for x,y in V) for a,b,c in open_tests):return []
    return V

def valid_cell(D,i,j,l,u):
    for A,B in combinations_with_replacement(D.S,2):
        for x,y in region(D,A,B,i,j,l,u):
            if abs(A[0][0]+A[0][1]*x-B[0][0]-B[0][1]*y)>D.tol:return False
    return True

def verify(m,p):
    try:
        shape(p,'model bound first policy root lower')
        if p['model']!=hashlib.sha256(encode(m)).hexdigest():return False
        D=Data(m)
        C=None if p['bound'] is None else q(p['bound'])
        if C==0:
            hs=[v for s in D.S for v in (s[0][0],sum(s[0]))]
            return p['first'] is None and p['policy']==[] and p['root'] is None and p['lower']==[] and max(hs)-min(hs)<=D.tol
        if C is not None and C<0:return False
        if C is None:
            if p['first'] is not None or p['policy']!=[]:return False
        else:
            i=D.probe(p['first']);cells=[]
            if D.c[i]>C:return False
            for a,b,j in p['policy']:
                a,b=q(a),q(b)
                if j is not None:
                    D.probe(j)
                    if j==i or D.c[i]+D.c[j]>C:return False
                if b<a or not valid_cell(D,i,j,a,b):return False
                cells.append((a,b))
            source=D.range(i)
            pts=sorted({x for a,b in cells+source for x in (a,b)})
            samples=pts+[(l+u)/2 for l,u in zip(pts,pts[1:])]
            for y in samples:
                if any(a<=y<=b for a,b in source):
                    if sum(a==y==b or a<y<b for a,b in cells)!=1:return False
        A,B=map(D.parse_world,p['root'])
        if abs(D.at(A,0)-D.at(B,0))<=D.tol:return False
        todo={i for i in range(D.n) if C is None or D.c[i]<C}
        for v in p['lower']:
            shape(v,'first y failures')
            i=D.probe(v['first']);y=q(v['y']);todo.remove(i)
            actions={None}|{j for j in range(D.n) if j!=i and (C is None or D.c[i]+D.c[j]<C)}
            for j,A,B,z in v['failures']:
                if j is not None:D.probe(j)
                actions.remove(j);A=D.parse_world(A);B=D.parse_world(B)
                if abs(D.at(A,0)-D.at(B,0))<=D.tol:return False
                if any(abs(D.at(w,i+1)-y)>D.r[i] for w in (A,B)):return False
                if j is None:
                    if z is not None:return False
                else:
                    z=q(z)
                    if any(abs(D.at(w,j+1)-z)>D.r[j] for w in (A,B)):return False
            if actions:return False
        return not todo
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,AttributeError):
        return False

if __name__=='__main__':
    import sys
    with open(sys.argv[1]) as f:m=json.load(f)
    with open(sys.argv[2]) as f:p=json.load(f)
    ok=verify(m,p);print('VERIFIED' if ok else 'REJECTED')
    sys.exit(not ok)
