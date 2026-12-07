"""Supervised M09 child with a fixed role and bounded resources."""
import sys,resource,contextlib
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import strict_loads,canonical,MAX_REQUEST,MAX_REPLY
from m09_runtime import produce,checker,check_result,validate_m09

def send(obj):
    raw=canonical(obj)
    if len(raw)>MAX_REPLY:raise ValueError("reply too large")
    sys.stdout.buffer.write(raw+b"\n");sys.stdout.buffer.flush()

def main():
    if not __debug__:return 2
    root,backend,role,limit,cpu=sys.argv[1:]
    if backend!="m09" or role not in ("produce","verify"):return 2
    resource.setrlimit(resource.RLIMIT_AS,(int(limit),int(limit)))
    resource.setrlimit(resource.RLIMIT_CPU,(int(cpu),int(cpu)))
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with contextlib.redirect_stdout(sys.stderr):
        engine=checker(root) if role=="verify" else None
    send({"ready":True,"backend":backend,"role":role})
    while True:
        line=sys.stdin.buffer.readline(MAX_REQUEST+1025)
        if not line:return 0
        if len(line)>MAX_REQUEST+1024 or not line.endswith(b"\n"):return 3
        try:
            env=strict_loads(line)
            if type(env) is not dict or set(env)!={"id","request"} or type(env["id"]) is not int:return 3
            q=env["request"]
            with contextlib.redirect_stdout(sys.stderr):
                if role=="produce":
                    result=produce(q,root)
                else:
                    if type(q) is not dict or set(q)!={"request","result"}:return 3
                    result={"ok":check_result(q["request"],q["result"],engine)}
        except MemoryError:return 75
        except (ValueError,TypeError,KeyError,IndexError,AssertionError,RuntimeError,ImportError,ArithmeticError,RecursionError,AttributeError) as e:
            result={"reason":type(e).__name__+": "+str(e)[:200]}
        send({"id":env["id"],"result":result})
if __name__=="__main__":raise SystemExit(main())
