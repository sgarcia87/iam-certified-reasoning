"""Validation against previous exact minimax (source supplied separately)."""
import argparse, importlib.util, json, time
from criterio import geometry, M
ap=argparse.ArgumentParser();ap.add_argument('previous_solver');args=ap.parse_args()
spec=importlib.util.spec_from_file_location('reference',args.previous_solver);ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
cases=[(7,(0,1,2,3,4,5)),(7,(0,1,2,4,3,5)),(11,(0,1,2,3,4,5)),(11,(0,1,2,3,5,7)),(13,(0,1,2,3,4,5)),(19,(0,1,2,3,4,5)),(19,(17,0,1,2,3,4)),(7,(5,3,0,4,1,2)),(11,(8,3,6,9,0,2)),(23,(0,3,4,8,11,15)),(29,(0,5,7,11,13,28))]
out=[]
for p,s in cases:
    t=time.perf_counter();a,tr,trap=geometry(p,s);geom_time=time.perf_counter()-t
    t=time.perf_counter();b,old=ref.solve(p,[(1,x) for x in s],(0,1));old_time=time.perf_counter()-t
    assert a==b,(p,s,(a^b).bit_count())
    out.append(dict(p=p,s=s,families=M,opt5=a.bit_count(),mismatches=(a^b).bit_count(),criterion_seconds=geom_time,minimax_seconds=old_time,canonical_states=old['states']))
    print(p,s,a.bit_count(),geom_time,old_time,flush=True)
print(json.dumps(out,indent=2))
