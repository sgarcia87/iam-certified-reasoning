"""Produce a portable policy and lower-bound witnesses."""
from adaptivo import Model
from verificar import Data,encode,q,region,verify
from itertools import combinations_with_replacement
import hashlib,json

def generate(m):
    D=Data(m)
    P=Model(m['states'],m['radii'],m['costs'],m['tolerance'])
    result=P.plan()
    best=result['adaptive']
    C,i=(None,None) if best is None else best
    rec=dict(model=hashlib.sha256(encode(m)).hexdigest(),bound=None if C is None else str(C),
             first=i,policy=[],root=None,lower=[])
    if C==0:return rec
    if C is not None:rec['policy']=[[str(a),str(b),j] for a,b,j in result['policies'][i]]
    ex=[(D.at((n,t),0),[n,str(t)]) for n in range(len(D.S)) for t in (0,1)]
    rec['root']=[min(ex)[1],max(ex)[1]]
    for i in range(D.n):
        if C is not None and D.c[i]>=C:continue
        acts=[None]+[j for j in range(D.n) if j!=i and (C is None or D.c[i]+D.c[j]<C)]
        bad={j:P.bad(i,j) for j in acts}
        pts=sorted({x for intervals in bad.values() for b in intervals for x in (b.lo,b.hi)})
        ys=pts+[(a+b)/2 for a,b in zip(pts,pts[1:])]
        y=next(y for y in ys if all(any(v.has(y) for v in s) for s in bad.values()))
        failures=[]
        for j in acts:
            witness=None
            for a,b in combinations_with_replacement(range(len(D.S)),2):
                for t,s in region(D,D.S[a],D.S[b],i,j,y,y):
                    A=(a,t);B=(b,s)
                    if abs(D.at(A,0)-D.at(B,0))>D.tol:
                        z=None if j is None else str((D.at(A,j+1)+D.at(B,j+1))/2)
                        witness=[j,[a,str(t)],[b,str(s)],z];break
                if witness is not None:break
            if witness is None:raise ArithmeticError('missing failure witness')
            failures.append(witness)
        rec['lower'].append(dict(first=i,y=str(y),failures=failures))
    if not verify(m,rec):raise ArithmeticError('certificate rejected')
    return rec

if __name__=='__main__':
    import sys
    with open(sys.argv[1]) as f:m=json.load(f)
    print(json.dumps(generate(m),indent=2))
