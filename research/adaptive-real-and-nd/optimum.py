"""Symbolic radius extension. Project collisions to (r,t) and losing triples to r."""
from criterion import *
import json,time

def symbolic_bad(s,e,T,k,last,sign):
    # Variables [r,t,w,u,v,U,V]
    I=tuple(T)+(k,);m=next(i for i in N if i not in I and i!=last);g=m^1
    bad=[i for i in range(3) if i!=g//2];rows=[]
    def band(a,b):rows.extend([(a,b,False),(tuple(-x for x in a),b,False)])
    for i in I:
        for j,source in enumerate(bad):
            if i//2==source:continue
            a=[0]*7
            if i==T[2]:a[1]=-1
            if i==k:a[2]=-1
            a[3+2*j]=1;a[4+2*j]=s[i]
            band(tuple(a),e[i])
    if last==g:band((0,0,0,1,s[g],-1,-s[g]),2*e[g])
    rows.append(((2,0,0,0,sign,0,-sign),0,True))
    return project(rows,3)

def exact_optimum(slopes,eps):
    s=tuple(map(Q,slopes));e=tuple(map(Q,eps));tau=full_radius(s,e)
    assert len(s)==len(e)==6 and len(set(s))==6 and min(e)>=0
    out={};open_flags={}
    for T in combinations(N,3):
        options=[]
        for k in N:
            if k in T:continue
            last=[i for i in N if i not in T and i!=k]
            polys=[[symbolic_bad(s,e,T,k,l,sg) for sg in (-1,1)] for l in last]
            bad=[]
            for a,b in product(*polys):
                if a is None or b is None:continue
                P=project(a+b,2)
                if P is not None:
                    P=sorted(P)
                    if P not in bad:bad.append(P)
            options.append(bad)
        losing=[]
        for combo in product(*options):
            P=project([((-1,0),-tau,False)]+[row for part in combo for row in part],1)
            iv=interval(P)
            if iv is not None:losing.append(iv)
        # If losing, monotonic in radius and contains tau. Union is an interval.
        if not losing:out[T]=tau;open_flags[T]=True;continue
        assert inside(tau,losing),(T,tau,losing)
        if any(h is None for l,h,ls,hs in losing):out[T]=None;open_flags[T]=False;continue
        endpoint=max(h for l,h,ls,hs in losing)
        out[T]=endpoint;open_flags[T]=not inside(endpoint,losing)
    finite=[v for v in out.values() if v is not None]
    if not finite:return None,False,out,open_flags
    v=min(finite);attained=any(out[T]==v and open_flags[T] for T in out)
    return v,attained,out,open_flags

if __name__=='__main__':
    for a in [(1,2,3),(3,4,5),(4,5,6),(5,6,7),(9,10,11),(2,3,4),(1,3,8),(10,11,12),(1,2,100),(10,12,15),(10,13,16)]:
        s=tuple(Q(i) for j in a for i in (-j,j));e=(Q(1),)*6;t=full_radius(s,e);upper=sym_radius(s,e)
        start=time.monotonic();v,attained,opts,flags=exact_optimum(s,e)
        print(a,'tau',t,'block',upper,'optimal',v,attained,'triples',[x for x,y in opts.items() if y==v],'time',round(time.monotonic()-start,3),flush=True)
        assert attained and classify(s,e,v)[0]
        if v>t:assert not classify(s,e,(t+v)/2)[0]
