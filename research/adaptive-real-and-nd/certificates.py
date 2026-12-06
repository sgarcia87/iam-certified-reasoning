"""Generate proof records for slopes (-4,4,-5,5,-6,6), unit errors."""
from criterion import *
import json
S=tuple(map(Q,(-4,4,-5,5,-6,6))); E=(Q(1),)*6; R=Q(3,11)

def raw(T,k,last,sign,strict):
    I=tuple(T)+(k,);m=next(i for i in N if i not in I and i!=last);g=m^1
    bad=[i for i in range(3) if i!=g//2];rows=[]
    def band(a,b):rows.extend([(tuple(a),Q(b),False),(tuple(-x for x in a),Q(b),False)])
    for i in I:
        for j,source in enumerate(bad):
            if i//2==source:continue
            a=[0]*6
            if i==T[2]:a[0]=-1
            if i==k:a[1]=-1
            a[2+2*j]=1;a[3+2*j]=S[i]
            band(a,E[i])
    if last==g:band((0,0,1,S[g],-1,-S[g]),2*E[g])
    rows.append(((0,0,0,sign,0,-sign),-2*R,strict))
    return rows,bad

def choose(iv):
    assert iv is not None
    lo,hi,ls,hs=iv
    if lo is None:return Q(0) if hi is None else hi-1
    if hi is None:return lo+1
    return (lo+hi)/2

def sample(rows,n):
    rows=clean(rows);assert rows is not None
    if n==0:return []
    rest=eliminate(rows,n-1);assert rest is not None
    x=sample(rest,n-1); rr=[]
    for a,b,s in rows:rr.append(((a[-1],),b-sum(u*v for u,v in zip(a[:-1],x)),s))
    val=choose(interval(clean(rr)));ans=x+[val]
    assert all(sum(a_i*x_i for a_i,x_i in zip(a,ans))<b if s else sum(a_i*x_i for a_i,x_i in zip(a,ans))<=b for a,b,s in rows)
    return ans

def lower():
    output=[]
    for T in combinations(N,3):
        options=[]
        for k in N:
            if k in T:continue
            last=[i for i in N if i not in T and i!=k];opt=[]
            for signs in product((-1,1),repeat=2):
                polys=[project(raw(T,k,l,sg,False)[0],2) for l,sg in zip(last,signs)]
                if any(p is None for p in polys):continue
                pol=clean(polys[0]+polys[1]);iv=interval(project(pol,1)) if pol is not None else None
                if iv is not None:opt.append((k,last,signs,pol,iv))
            options.append(opt)
        for combo in product(*options):
            iv=intersect(intersect(combo[0][-1],combo[1][-1]),combo[2][-1])
            if iv is None:continue
            t=choose(iv);branches=[]
            for k,last,signs,pol,_ in combo:
                w=choose(interval(clean([((a[1],),b-a[0]*t,strict) for a,b,strict in pol])))
                leaves=[]
                for l,sg in zip(last,signs):
                    rows,bad=raw(T,k,l,sg,False)
                    x=sample([(a[2:],b-a[0]*t-a[1]*w,st) for a,b,st in rows],4)
                    healthy=[x[2*j]+S[l]*x[2*j+1] for j,source in enumerate(bad) if l//2!=source]
                    y=sum(healthy)/len(healthy)
                    leaves.append(dict(last=l,reply=str(y),worlds=[dict(bad=bad[j],u=str(x[2*j]),v=str(x[2*j+1])) for j in range(2)]))
                branches.append(dict(fourth=k,reply=str(w),leaves=leaves))
            output.append(dict(triple=T,third_reply=str(t),branches=branches));break
        else:raise AssertionError(T)
    return output

def joint(T,k,signs):
    last=[i for i in N if i not in T and i!=k];rows=[]
    for j,(l,sg) in enumerate(zip(last,signs)):
        for a,b,st in raw(T,k,l,sg,True)[0]:
            rows.append((a[:2]+(0,)*4*j+a[2:]+(0,)*4*(1-j),b,st))
    return rows

def contradiction(rows):
    # FME with explicit provenance. The positive linear combination survives row normalization.
    m=len(rows);R=[]
    for i,(a,b,st) in enumerate(rows):R.append((tuple(map(Q,a)),Q(b),st,tuple(Q(j==i) for j in range(m))))
    def norm(R):
        best={}
        for a,b,s,p in R:
            if not any(a):
                if b<0 or (b==0 and s):return None,p
                continue
            d=lcm(*(x.denominator for x in a));ai=tuple(int(x*d) for x in a);g=abs(reduce(gcd,ai));fac=Q(d,g);a=tuple(int(x*fac) for x in a);b*=fac;p=tuple(x*fac for x in p)
            if a not in best or b<best[a][0] or b==best[a][0] and s:best[a]=(b,s,p)
        return [(a,b,s,p) for a,(b,s,p) in best.items()],None
    R,cert=norm(R)
    n=len(rows[0][0])
    while cert is None and n:
        j=min(range(n),key=lambda j:sum(a[j]>0 for a,b,s,p in R)*sum(a[j]<0 for a,b,s,p in R)); P=[];M=[];Z=[]
        for a,b,s,p in R:(P if a[j]>0 else M if a[j]<0 else Z).append((a,b,s,p))
        def rem(a):return a[:j]+a[j+1:]
        out=[(rem(a),b,s,p) for a,b,s,p in Z]
        for a,b,s,p in P:
            for c,d,t,q in M:
                h=-c[j];k=a[j];out.append((rem(tuple(h*x+k*y for x,y in zip(a,c))),h*b+k*d,s or t,tuple(h*x+k*y for x,y in zip(p,q))))
        R,cert=norm(out);n-=1
    assert cert is not None
    return [str(x) for x in cert]

if __name__=='__main__':
    T=(0,1,2);k=5
    U=[dict(signs=sg,multipliers=contradiction(joint(T,k,sg))) for sg in product((-1,1),repeat=2)]
    print(json.dumps(dict(slopes=list(map(str,S)),errors=list(map(str,E)),radius=str(R),upper=dict(triple=T,fourth=k,certificates=U),lower=lower()),indent=2))
