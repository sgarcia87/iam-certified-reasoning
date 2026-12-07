"""Independent, strictly typed M01/linear_batch proof contract.
No imports from IA_m. Every proof calculation uses Python integers.
"""
import json, hashlib, math

MAX_REQUEST=2_000_000
MAX_REPLY=4_000_000
SCOPE="shared-premise exact affine certificates; each target independently checked"
VERSION="0.2.5"

def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode("utf-8")

def strict_loads(data):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d: raise ValueError("duplicate key")
            d[k]=v
        return d
    def bad(s): raise ValueError("nonfinite token")
    return json.loads(data,object_pairs_hook=pairs,parse_constant=bad)

def digest(obj): return hashlib.sha256(canonical(obj)).hexdigest()

def integer(x): return type(x) is int and x.bit_length()<=1024
def vec(x,n): return type(x) is list and len(x)==n and all(integer(t) for t in x)
def require(cond):
    if not cond: raise ValueError("invalid M01 input or proof")

def validate(req):
    require(type(req) is dict and set(req)=={"module","operation","problem"})
    require(req["module"]=="m01" and req["operation"]=="linear_batch")
    P=req["problem"]
    require(type(P) is dict and set(P) in ({"A","b","p","n","claims"},{"A","b","p","n","claims","backend"}))
    p,n,A,b,C=(P[k] for k in ("p","n","A","b","claims"))
    require(type(p) is int and 2<=p<=100000 and all(p%d for d in range(2,math.isqrt(p)+1)))
    require(type(n) is int and 1<=n<=64 and P.get("backend","python") in ("python","numpy"))
    require(type(A) is list and len(A)<=128 and vec(b,len(A)) and all(vec(row,n) for row in A))
    require(type(C) is list and 1<=len(C)<=128)
    require(all(type(q) is dict and set(q)=={"c","value"} and vec(q["c"],n) and integer(q["value"]) for q in C))
    require(len(canonical(req))<=MAX_REQUEST)
    return P

def check_certificate(req,cert):
    """Check all four statuses with direct witnesses; never run RREF."""
    try:
        P=validate(req)
        A,b,p,n,claims=(P[k] for k in ("A","b","p","n","claims")); m=len(A)
        # Reduce exact integers before products, avoiding big-integer overhead.
        A=[[v%p for v in row] for row in A]; b=[v%p for v in b]
        require(type(cert) is dict and set(cert)=={"certificates"})
        Cs=cert["certificates"]
        require(type(Cs) is list and len(Cs)==len(claims))
        def residues(v,l):
            return vec(v,l) and all(0<=a<p for a in v)
        def dot(u,v):
            return sum(a*b for a,b in zip(u,v))%p
        def model(x):
            return residues(x,n) and all(dot(row,x)==v for row,v in zip(A,b))
        def combo(l):
            require(residues(l,m))
            return [sum(a*r[j] for a,r in zip(l,A))%p for j in range(n)]
        for q,C in zip(claims,Cs):
            require(type(C) is dict)
            c=[v%p for v in q["c"]]; v=q["value"]%p; s=C["status"]
            if s=="inconsistente":
                require(set(C)=={"status","lambda_"})
                l=C["lambda_"];require(not any(combo(l)) and dot(l,b)!=0)
            elif s in ("valido","falso"):
                require(set(C)=={"status","lambda_","value","model"})
                l,x,k=C["lambda_"],C["model"],C["value"]
                require(type(k) is int and 0<=k<p)
                require(combo(l)==c and model(x) and dot(l,b)==k==dot(c,x) and ((k==v)==(s=="valido")))
            elif s=="indeterminado":
                require(set(C)=={"status","true_model","false_model","null_direction"})
                y,w,z=(C[k] for k in ("true_model","false_model","null_direction"))
                require(model(y) and model(w) and dot(c,y)==v and dot(c,w)!=v)
                require(residues(z,n) and all(dot(row,z)==0 for row in A) and dot(c,z)==1)
            else: return False
        return True
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,RecursionError):
        return False

def record_ok(req,rec):
    try:
        require(type(rec) is dict and set(rec)=={"version","request_hash","status","result"})
        require(rec["version"] in ("0.2.2","0.2.3","0.2.4",VERSION) and rec["request_hash"]==digest(req) and rec["status"]=="verified")
        r=rec["result"]
        require(type(r) is dict and set(r)=={"certificate","verified","scope"} and r["verified"] is True and r["scope"]==SCOPE)
        return check_certificate(req,r["certificate"])
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError,ArithmeticError):
        return False
