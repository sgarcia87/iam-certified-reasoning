#!/usr/bin/env python3
"""Experimental protected gateway for M01 and M09. Linux only; rc3 is preserved."""
import argparse,sys,time,json
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"experimental"))
from contract import canonical,digest,strict_loads,validate,MAX_REQUEST,MAX_REPLY
from supervisor import Supervisor,Slot,stop_check,TransportError
from m09_runtime import validate_m09,check_result
VERSION="0.3.0-rc4-experimental"
DEFAULT_RC3=ROOT/"IA_m_v0.3.0-rc3"
class Engine(Supervisor):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.slots.update({("m09",role):Slot(self,"m09",role) for role in ("produce","verify")})
    def command(self,b,role):
        if b!="m09":return super().command(b,role)
        return [sys.executable,"-I","-u",str(ROOT/"experimental/m09_child.py"),
                str(self.root),b,role,str(self.memory_bytes),str(self.cpu_seconds)]
def copy_wire(x,cap=MAX_REQUEST):
    b=canonical(x)
    if len(b)>cap:raise ValueError("wire limit")
    return strict_loads(b)
def route(req):
    if type(req) is not dict or set(req)!={"module","operation","problem"} or type(req["problem"]) is not dict:
        raise ValueError("request schema")
    op=(req["module"],req["operation"])
    if op==("m01","linear_batch"):
        validate(req);return "m01",req
    if op==("m01","linear"):
        p=req["problem"]
        if set(p) not in ({"A","b","c","value","p"},{"A","b","c","value","p","backend"}):
            raise ValueError("single claim schema")
        q={"module":"m01","operation":"linear_batch","problem":{
            "A":p["A"],"b":p["b"],"p":p["p"],"n":len(p["c"]),
            "claims":[{"c":p["c"],"value":p["value"]}],"backend":p.get("backend","python")}}
        validate(q);return "m01",q
    if op==("m09","bounds_exact"):
        validate_m09(req);return "m09",req
    raise ValueError("outside protected experimental scope; use the preserved rc3 separately if appropriate")

class Gateway:
    def __init__(self,root=DEFAULT_RC3,mode="isolated",**kw):
        if mode not in ("isolated","persistent"):raise ValueError("execution mode")
        if mode=="isolated":
            if kw.get("max_requests",1)!=1:raise ValueError("isolated mode")
            kw["max_requests"]=1
        self.engine=Engine(root,**kw)
    def __enter__(self):return self
    def __exit__(self,*a):self.close()
    def close(self):self.engine.close()
    def stats(self):return self.engine.stats()
    def abstain(self,req,why):
        try:h=digest(req)
        except (ValueError,TypeError,RecursionError,UnicodeError):h=None
        return {"version":VERSION,"request_hash":h,"status":"abstain","result":{"reason":str(why)[:240]}}
    def run(self,req,timeout=60,cancel=None):
        try:
            end=self.engine.deadline(timeout)
            req=copy_wire(req);family,q=route(req)
            stop_check(end,cancel,self.engine.closing)
            if family=="m01":
                rec=self.engine.run(q,timeout=end-time.monotonic(),cancel=cancel)
                if rec["status"]!="verified":return self.abstain(req,rec["result"]["reason"])
                result={"family":"m01","proof":rec}
            else:
                value=self.engine.slots["m09","produce"].invoke(q,end,cancel)
                if set(value)!={"certificate","route","translation","scope"}:return self.abstain(req,value.get("reason","M09 witness rejected"))
                stop_check(end,cancel,self.engine.closing)
                if self.engine.slots["m09","verify"].invoke({"request":q,"result":value},end,cancel)!={"ok":True}:
                    return self.abstain(req,"M09 verification worker rejected")
                result={"family":"m09","proof":value,"original":q["problem"]}
            stop_check(end,cancel,self.engine.closing)
            rec={"version":VERSION,"request_hash":digest(req),"status":"certificate_checked","result":result}
            if len(canonical(rec))>MAX_REQUEST:return self.abstain(req,"record size limit")
            return rec
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError,OSError,TransportError) as e:
            return self.abstain(req,str(e))
    def verify_record(self,req,rec,timeout=60,cancel=None):
        try:
            end=self.engine.deadline(timeout)
            req=copy_wire(req);rec=copy_wire(rec)
            family,q=route(req)
            if type(rec) is not dict or set(rec)!={"version","request_hash","status","result"} or rec["version"]!=VERSION or rec["request_hash"]!=digest(req) or rec["status"]!="certificate_checked":return False
            result=rec["result"]
            if type(result) is not dict or set(result)!=( {"family","proof"} if family=="m01" else {"family","proof","original"}) or result["family"]!=family:return False
            if family=="m09" and canonical(result["original"])!=canonical(q["problem"]):return False
            stop_check(end,cancel,self.engine.closing)
            value=result["proof"]
            if family=="m01":
                ok=self.engine.verify_record(q,value,timeout=end-time.monotonic(),cancel=cancel)
            else:
                stop_check(end,cancel,self.engine.closing)
                ok=self.engine.slots["m09","verify"].invoke({"request":q,"result":value},end,cancel)=={"ok":True}
            stop_check(end,cancel,self.engine.closing)
            return ok
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError,OSError,TransportError):return False

class DecimalToken:
    def __init__(self,text):self.text=text
def input_loads(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    def bad(s):raise ValueError("nonfinite token")
    return json.loads(raw,object_pairs_hook=pairs,parse_float=DecimalToken,parse_constant=bad)
def prepare_request(q):
    # Decimal tokens are turned into their original spellings ONLY in a
    # declared M09 request. Python API floats are still rejected.
    allow=type(q) is dict and q.get("module")=="m09" and q.get("operation")=="bounds_exact"
    def walk(v):
        if isinstance(v,DecimalToken):
            if not allow:raise ValueError("integer tokens required")
            return v.text
        if type(v) is list:return [walk(z) for z in v]
        if type(v) is dict:return {k:walk(z) for k,z in v.items()}
        return v
    return walk(q)
def read(path=None,request=False):
    if path is not None:
        with open(path,"rb") as f:raw=f.read(MAX_REQUEST+1)
    else:raw=sys.stdin.buffer.read(MAX_REQUEST+1)
    if len(raw)>MAX_REQUEST:raise ValueError("wire limit")
    return prepare_request(input_loads(raw)) if request else strict_loads(raw)
def print_wire(obj):
    sys.stdout.buffer.write(canonical(obj)+b"\n");sys.stdout.buffer.flush()
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("request",nargs="?");a.add_argument("--verify")
    a.add_argument("--mode",choices=["isolated","persistent"],default="isolated")
    a.add_argument("--timeout",type=float,default=60)
    a.add_argument("--serve",action="store_true",help="NDJSON, one request or verification envelope per line")
    a.add_argument("--list",action="store_true")
    x=a.parse_args()
    if x.list:
        print_wire({"version":VERSION,"protected":{"m01":["linear","linear_batch"],"m09":["bounds_exact"]},"other_operations":"use frozen rc3 explicitly; not covered by this prototype"});return 0
    if x.serve and (x.request or x.verify):a.error("--serve does not accept paths")
    try:
        with Gateway(mode=x.mode) as g:
            if x.serve:
                while True:
                    line=sys.stdin.buffer.readline(MAX_REQUEST+1)
                    if not line:return 0
                    if len(line)>MAX_REQUEST or not line.endswith(b"\n"):return 2
                    try:
                        e=input_loads(line)
                        if type(e) is not dict or set(e) not in ({"request"},{"request","record"}):raise ValueError("envelope")
                        q=prepare_request(e["request"])
                        out=g.verify_record(q,e["record"],x.timeout) if "record" in e else g.run(q,x.timeout)
                    except (ValueError,TypeError,RecursionError,UnicodeError,KeyError) as exc:out=g.abstain(None,str(exc))
                    print_wire(out)
            else:
                q=read(x.request,request=True)
                out=g.verify_record(q,read(x.verify),x.timeout) if x.verify else g.run(q,x.timeout)
                print_wire(out);return int(x.verify is not None and not out)
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError,OSError,RuntimeError) as e:
        print_wire(False if x.verify else {"version":VERSION,"status":"abstain","result":{"reason":str(e)[:240]}})
        return 1
if __name__=="__main__":raise SystemExit(main())
