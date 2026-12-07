"""Bounded exact backstop for M09 after the numerical route abstains."""
from fractions import Fraction as Q
import itertools,json,time,sys
from interval import run as fast, dot
from ia_exact import decode,wire,load_rc,read_json
class Limit(Exception):pass
class Budget:
    def __init__(self,count,seconds):
        self.used=0;self.count=count;self.deadline=time.monotonic()+seconds
    def guard(self):
        if time.monotonic()>=self.deadline:raise Limit('time budget')
    def one(self):
        self.guard()
        if self.used>=self.count:raise Limit('basis budget')
        self.used+=1
    def check(self,rows):
        self.guard()
        if any(max(x.numerator.bit_length(),x.denominator.bit_length())>4096 for row in rows for x in row):
            raise Limit('rational size budget')
def reduce(rows,n,B):
    a=[list(r) for r in rows]; k=0
    for j in range(n):
        B.guard()
        i=next((i for i in range(k,len(a)) if a[i][j]),None)
        if i is None:continue
        a[k],a[i]=a[i],a[k];p=a[k][j];a[k]=[x/p for x in a[k]]
        for i,r in enumerate(a):
            if i!=k and r[j]:a[i]=[x-r[j]*y for x,y in zip(r,a[k])]
        B.check(a)
        k+=1
        if k==len(a):break
    return a,k
def identity(m):return [[Q(i==j) for j in range(m)] for i in range(m)]
def solve(A,b,objs,B):
    """Enumerate exact bases until primal-dual equality proves each objective."""
    m,n=len(A),len(A[0]); cs=list(zip(*A));I=identity(m);found={}
    for J in itertools.combinations(range(n),m):
        B.one()
        aug=[[A[i][j] for j in J]+I[i] for i in range(m)]
        R,r=reduce(aug,m,B)
        if r<m:continue
        inv=[row[m:] for row in R]; xJ=[dot(row,b) for row in inv]
        if min(xJ)<0:continue
        for h,c in enumerate(objs):
            if h in found:continue
            y=[dot([c[j] for j in J],col) for col in zip(*inv)]
            if any(dot(y,col)>v for col,v in zip(cs,c)):continue
            x=[Q(0)]*n
            for j,v in zip(J,xJ):x[j]=v
            found[h]=(x,y)
        if len(found)==len(objs):return found
    return found
def exact(original,engine,B):
    _,canonical,digest,verify=engine
    A,b,g,n=canonical(original);m=len(A);cols=len(g);I=identity(m)
    if cols>20 or m>20 or len(A)*cols>320:raise Limit('size budget')
    data=[row+[z]+e for row,z,e in zip(A,b,I)]
    B.check(data)
    R,r=reduce(data,cols,B)
    def impossible(y):
        return {'status':'infeasible','certificate':{'status':'infeasible','digest':digest(A,b,g),'dual':list(map(str,y))}}
    bad=next((row for row in R[r:] if row[cols]),None)
    if bad is not None:
        # Row combination has zero coefficients and strictly negative RHS.
        return impossible([-v/bad[cols] for v in bad[cols+1:]])
    H=[row[:cols] for row in R[:r]];d=[row[cols] for row in R[:r]];T=[row[cols+1:] for row in R[:r]]
    for i in range(r):
        if d[i]<0:D=Q(-1);H[i]=[D*x for x in H[i]];d[i]=-d[i];T[i]=[D*x for x in T[i]]
    def lift(y):return [dot(y,col) for col in zip(*T)]
    objs=[g,[-v for v in g]]
    # Phase I with artificial nonnegative variables: detect infeasibility with a dual certificate.
    # Skip phase I when the two original objectives already have verified optima.
    ans=solve(H,d,objs,B)
    if len(ans)<2:
        P=[row+ei for row,ei in zip(H,identity(r))]
        obj=[Q(0)]*cols+[Q(1)]*r
        ans1=solve(P,d,[obj],B)
        if not ans1:raise Limit('phase I no certified solution')
        x,y=ans1[0]
        if dot(obj,x)>0:return impossible(lift([-z for z in y]))
        raise Limit('no exact optimum in range')
    def cert(i):
        x,y=ans[i];c=objs[i]
        return dict(status='optimal',digest=digest(A,b,c),dual=list(map(str,lift(y))),primal=list(map(str,x)),value=str(dot(c,x)))
    l,h=cert(0),cert(1);lo,hi=Q(l['value']),-Q(h['value'])
    return dict(status='identified' if lo==hi else 'interval',lo=str(lo),hi=str(hi),minimum=l,maximum=h)
def run(raw,engine,count=6000,seconds=.6):
    f=fast(raw,engine)
    if f['status']!='abstain':return {**f,'route':'numerical_exact_check','bases':0}
    try:original=wire(decode(raw,True))
    except (ValueError,TypeError,KeyError,ZeroDivisionError):return {**f,'route':'invalid_or_undeclared','bases':0}
    b=Budget(count,seconds);t=time.monotonic_ns()
    try:
        c=exact(original,engine,b);b.guard()
        if not engine[-1](original,c):raise Limit('fallback certificate rejected on original')
        b.guard()
    except Limit as e:return {'status':'abstain','route':'exact_fallback','reason':str(e),'bases':b.used,'fallback_ns':time.monotonic_ns()-t}
    return {'status':c['status'],'bounds':[c['lo'],c['hi']] if 'lo' in c else None,'cert':c,
            'route':'exact_fallback','bases':b.used,'fallback_ns':time.monotonic_ns()-t}
if __name__=='__main__':
    from pathlib import Path
    root,file=sys.argv[1:3];f=Path(file)
    if f.stat().st_size>100000:raise ValueError('input size')
    print(json.dumps(run(read_json(f.read_text()),load_rc(root)),indent=2,ensure_ascii=False))
