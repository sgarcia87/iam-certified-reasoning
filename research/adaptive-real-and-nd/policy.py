"""Extract a deterministic five-query policy and decode a guaranteed interval.
Rational reports and model parameters only; no floating-point comparison.
"""
from criterion import *

def decode(s,e,reports):
    intervals=[]
    for bad in range(3):
        H=sorted(i for i in reports if i//2!=bad)
        constraints=[]
        for i,j in combinations(H,2):
            dy=reports[j]-reports[i];ds=s[j]-s[i];tol=e[i]+e[j]
            constraints.extend([((ds,),dy+tol,False),((-ds,),-dy+tol,False)])
        iv=interval(clean(constraints))
        if iv is not None:intervals.append(iv)
    if not intervals:return None
    if any(a is None or b is None for a,b,_,_ in intervals):return (None,None)
    return min(a for a,b,_,_ in intervals),max(b for a,b,_,_ in intervals)

def prepare(s,e,r):
    s=tuple(map(Q,s));e=tuple(map(Q,e));r=Q(r)
    win,T,ledger=classify(s,e,r);assert win
    choices=ledger[T][0];polys={}
    for k in choices:
        for l in set(N)-set(T)-{k}:
            polys[k,l]=[bad_poly(s,e,r,T,k,l,sg) for sg in (-1,1)]
    def run(read):
        reports={i:Q(read(i)) for i in T}
        i,j,h=T;v0=(reports[j]-reports[i])/(s[j]-s[i]);u0=reports[i]-s[i]*v0
        t=reports[h]-u0-s[h]*v0
        k=next(k for k in choices if not inside(t,choices[k]))
        reports[k]=Q(read(k));w=reports[k]-u0-s[k]*v0
        def contains(poly):
            return poly is not None and all(a[0]*t+a[1]*w<b if strict else a[0]*t+a[1]*w<=b for a,b,strict in poly)
        l=next(l for l in sorted(set(N)-set(T)-{k}) if not any(contains(P) for P in polys[k,l]))
        reports[l]=Q(read(l));iv=decode(s,e,reports)
        if iv is not None:assert iv[0] is not None and iv[1] is not None and iv[1]-iv[0]<=2*r
        return iv,tuple(reports)
    return run

if __name__=='__main__':
    import json,random
    rng=random.Random(20261206);results=[]
    for name in ('continuous_results_1.json','continuous_results_2.json'):
        for rec in json.load(open(name)):
            s=tuple(map(Q,rec['slopes']));e=tuple(map(Q,rec['errors']));r=Q(rec['adaptive']);run=prepare(s,e,r);counts={};maxwidth=Q(0)
            for i in range(1000):
                u=Q(rng.randrange(-1000,1001),7);v=Q(rng.randrange(-1000,1001),11);bad=rng.randrange(3)
                report=[u+x*v+(Q(rng.randrange(-10000,10001),13) if j//2==bad else e[j]*Q(rng.randrange(-20,21),20)) for j,x in enumerate(s)]
                iv,used=run(lambda k:report[k]);assert iv is not None and iv[0]<=v<=iv[1] and len(used)==5
                maxwidth=max(maxwidth,iv[1]-iv[0]);key=','.join(map(str,used));counts[key]=counts.get(key,0)+1
            results.append(dict(slopes=rec['slopes'],cases=1000,radius=str(r),max_observed_width=str(maxwidth),paths=counts))
    print(json.dumps(results,indent=2))
