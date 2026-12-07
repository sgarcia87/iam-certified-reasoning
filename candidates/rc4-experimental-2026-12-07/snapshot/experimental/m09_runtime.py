"""M09 exact-first experiment; no producer call in verification."""
import sys
from pathlib import Path
from ia_exact import decode,wire
from independent_m09 import verify,map_check,problem as independent_problem
from contract import canonical
from fractions import Fraction
MAX_M09=100_000
ROUTES={"rational","rescaled_numeric"}
def validate_m09(req):
    if type(req) is not dict or set(req)!={"module","operation","problem"} or req["module"]!="m09" or req["operation"]!="bounds_exact":
        raise ValueError("M09 operation")
    raw=req["problem"]
    if type(raw) is not dict or len(canonical(req))>MAX_M09:
        raise ValueError("M09 request limit")
    independent_problem(raw,True)
    p=decode(raw,True)
    if any(max(v.numerator.bit_length(),v.denominator.bit_length())>4096
           for v in [*p["target"],*[x for e in p["equalities"] for x in e["row"]+[e["value"]]],
                     *[x for e in p["intervals"] for x in e["row"]+[e["lo"],e["hi"]]]]):
        raise ValueError("input rational bit limit")
    return wire(p)

def checker(root):
    path=str(Path(root).resolve()/"core/modules/m09")
    if path not in sys.path:sys.path.insert(0,path)
    from certificates import canonical,digest,verify_bounds
    return (None,canonical,digest,verify_bounds)

def check_result(req,result,engine=None):
    """Check original LP proof, and optional map, not how the producer found it."""
    try:
        orig=validate_m09(req)
        if type(result) is not dict or set(result)!={"certificate","route","translation","scope"} or result["scope"]!="exact bounds on the original probability simplex":
            return False
        route=result["route"];tr=result["translation"];cert=result["certificate"]
        if route not in ROUTES:return False
        if route=="rational":
            if tr is not None:return False
        else:
            if type(tr) is not dict or set(tr)!={"normalized","T","S"}:return False
            if not map_check(req["problem"],tr["normalized"],tr["T"],tr["S"]):return False
        return verify(req["problem"],cert) and (engine is None or engine[-1](orig,cert))
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError):return False

def produce(req,root):
    from fallback import Budget,Limit,exact
    from interval import mapping,transport
    orig=validate_m09(req)
    engine=checker(root)
    raw=req["problem"];p=decode(raw)
    def accept(c,route,tr=None):
        r={"certificate":c,"route":route,"translation":tr,"scope":"exact bounds on the original probability simplex"}
        return r if check_result(req,r,engine) else None
    def rational():
        b=Budget(6000,.6)
        try:
            c=exact(orig,engine,b);b.guard()
            a=accept(c,"rational");b.guard()
            return a
        except Limit:return None
    def numeric():
        from moments import bounds
        z,T,S,ops,eq_only,specs=mapping(p)
        tr={"normalized":wire(z),"T":wire(T),"S":wire(S)}
        if not map_check(raw,tr["normalized"],tr["T"],tr["S"]):return None
        c=bounds(tr["normalized"])
        if c.get("status") not in ("identified","interval","infeasible"):return None
        v=transport(orig,c,T,S,engine[1],engine[2])
        return accept(v,"rescaled_numeric",tr)
    # A deliberately provisional policy. Direct exact calculation avoids
    # importing SciPy for the common 1-3 variable case.
    methods=(rational,numeric) if len(orig["target"])<=3 else (numeric,rational)
    for method in methods:
        try:
            out=method()
            if out is not None:return out
        except (ValueError,TypeError,KeyError,ArithmeticError,IndexError,AssertionError,ImportError):
            continue
    return {"reason":"no valid M09 certificate within the configured routes/budget"}
