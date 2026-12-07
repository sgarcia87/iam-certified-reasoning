"""Generate a new deterministic bank before executing the gateway."""
import sys,json,random,hashlib
from pathlib import Path
from fractions import Fraction as Q
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"experimental"))
from independent_m09 import reference
from test_supervised import request,statuses
rng=random.Random(274091)
out=[]
for i in range(48):
    p=rng.choice([2,3,5,7,11]);n=rng.choice([1,2,3]);m=rng.randrange(5)
    v=lambda:rng.choice([rng.randrange(-25,26),(1<<rng.randrange(54,130))+rng.randrange(-9,10),-(1<<100)+rng.randrange(9)])
    q=request([[v() for _ in range(n)] for _ in range(m)],[v() for _ in range(m)],p,n,[{"c":[v() for _ in range(n)],"value":v()} for _ in range(8)],["python","numpy"][i%2])
    out.append({"id":"m01-"+str(i),"family":"modular","request":q,"expected":statuses(q)})
for i in range(48):
    n=2+i%3;target=[rng.randrange(-4,5) for _ in range(n)]
    eps=Q(1,10**rng.randrange(9,24));v=Q(rng.randrange(1,8),10)
    a=[Q(1)]*n;a[1]+=eps
    eq=[];bands=[];family=["ordinary","near_singular","narrow_band","contradiction"][i%4]
    if family=="ordinary":
        a=[Q(rng.randrange(-3,4)) for _ in range(n)]
        bands=[{"row":list(map(str,a)),"lo":str(min(a)),"hi":str(max(a))}]
    elif family=="near_singular":
        eq=[{"row":list(map(str,a)),"value":str(1+v*eps)}]
    elif family=="narrow_band":
        lo=v;hi=v+eps
        bands=[{"row":list(map(str,a)),"lo":str(1+lo*eps),"hi":str(1+hi*eps)}]
    else:
        eq=[{"row":list(map(str,a)),"value":str(1+v*eps)}]
        bands=[{"row":list(map(str,a)),"lo":str(1+(v+eps)*eps),"hi":str(1+(v+2*eps)*eps)}]
    problem={"semantics":"bounded" if bands else "exact","target":target,"equalities":eq,"intervals":bands}
    out.append({"id":"m09-"+str(i),"family":family,"request":{"module":"m09","operation":"bounds_exact","problem":problem},"expected":reference(problem)})
path=HERE/"holdout_96.jsonl"
path.write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in out))
print(hashlib.sha256(path.read_bytes()).hexdigest(),len(out))
