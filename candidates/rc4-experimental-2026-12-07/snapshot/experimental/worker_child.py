"""Only trusted bundled M01 code executes; separate role per subprocess."""
import sys,os,resource,importlib.util,contextlib,json
from pathlib import Path
sys.dont_write_bytecode=True
# -I omits the script directory; add only this trusted package.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import strict_loads,canonical,MAX_REQUEST,MAX_REPLY
def send(obj):
    raw=canonical(obj)
    if len(raw)>MAX_REPLY: raise ValueError("reply too large")
    sys.stdout.buffer.write(raw+b"\n");sys.stdout.buffer.flush()

def main():
    if not __debug__:return 2
    root,backend,role,limit,cpu=sys.argv[1:]
    if backend not in ("python","numpy") or role not in ("produce","verify"):return 2
    resource.setrlimit(resource.RLIMIT_AS,(int(limit),int(limit)))
    resource.setrlimit(resource.RLIMIT_CPU,(int(cpu),int(cpu)))
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    core=Path(root).resolve()/"core"
    sys.path.insert(0,str(core/"modules/m01"))
    with contextlib.redirect_stdout(sys.stderr):
        import linear_batch
        if backend=="numpy":import numpy
        spec=importlib.util.spec_from_file_location("frozen_rc3_core_worker",core/"worker.py")
        worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)
    send({"ready":True,"backend":backend,"role":role})
    while True:
        line=sys.stdin.buffer.readline(MAX_REQUEST+1025)
        if not line:return 0
        if len(line)>MAX_REQUEST+1024 or not line.endswith(b"\n"):return 3
        try:
            env=strict_loads(line)
            if type(env) is not dict or set(env)!={"id","request"} or type(env["id"]) is not int:return 3
            q=env["request"]
            expected={"module","operation","problem"}|({"checking","certificate"} if role=="verify" else set())
            if type(q) is not dict or set(q)!=expected or q["module"]!="m01" or q["operation"]!="linear_batch" or q["problem"].get("backend","python")!=backend:return 3
            if role=="verify" and q["checking"] is not True:return 3
            old=sys.path[:]
            try:
                with contextlib.redirect_stdout(sys.stderr):
                    result=worker.work("m01","linear_batch",q["problem"],q.get("certificate"),role=="verify")
            finally:sys.path[:]=old
        except MemoryError:
            return 75  # retire worker, no partially completed reply
        except (ValueError,TypeError,KeyError,IndexError,AssertionError,RuntimeError,ImportError,ArithmeticError,RecursionError) as e:
            result={"verified":False,"reason":type(e).__name__+": "+str(e)[:200]}
        send({"id":env["id"],"result":result})
if __name__=="__main__":raise SystemExit(main())
