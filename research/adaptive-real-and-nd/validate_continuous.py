"""Frozen exact regression of the symbolic radius and fixed-radius decision."""
from optimum import exact_optimum
from criterion import classify,full_radius,sym_radius,Q
from fractions import Fraction
import json,sys
cases=[((1,2,3),'1'),((3,4,5),'1/3'),((4,5,6),'3/11'),((5,6,7),'3/13'),((9,10,11),'1/7')]
# In addition: asymmetric and heterogeneous rational errors; no pre-stated optimum.
params=[(tuple(Q(i) for j in a for i in (-j,j)),(Q(1),)*6,Q(v)) for a,v in cases]
params.append((tuple(map(Q,(-5,2,-3,4,-1,6))),tuple(map(Q,('1/2','1','2/3','5/4','1/3','3/2'))),None))
out=[]
start=int(sys.argv[1]) if len(sys.argv)>1 else 0
end=int(sys.argv[2]) if len(sys.argv)>2 else len(params)
for s,e,expected in params[start:end]:
    tau=full_radius(s,e); v,attained,opts,flags=exact_optimum(s,e)
    assert attained and v is not None and v>=tau
    if expected is not None:assert v==expected
    assert classify(s,e,v)[0]
    if v>tau:assert not classify(s,e,(tau+v)/2)[0]
    # Affine slope transformation: s'=2s+3, target b'=b/2.
    assert classify(tuple(2*x+3 for x in s),e,v/2)[0]
    if v>tau:assert not classify(tuple(2*x+3 for x in s),e,(tau+v)/4)[0]
    # Radius scales linearly with noise magnitudes.
    assert classify(s,tuple(3*x for x in e),3*v)[0]
    if v>tau:assert not classify(s,tuple(3*x for x in e),3*(tau+v)/2)[0]
    d=dict(slopes=list(map(str,s)),errors=list(map(str,e)),fixed=str(tau),adaptive=str(v),attained=attained,best_triples=[T for T,z in opts.items() if z==v and flags[T]],two_blocks=str(sym_radius(s,e)) if all(s[i]==-s[j] and e[i]==e[j] for i,j in [(0,1),(2,3),(4,5)]) else None)
    out.append(d);print(d,file=sys.stderr,flush=True)
print(json.dumps(out,indent=2))
