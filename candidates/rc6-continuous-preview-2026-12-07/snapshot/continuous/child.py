"""Supervised worker; verifier role never imports generators/SciPy."""
import sys,resource
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
P=ROOT/'IA_m_v0.3.0-rc5-observation-preview'/'IA_m_v0.3.0-rc5-m09-preview'/'IA_m_v0.3.0-rc4-experimental'
sys.path[:0]=[str(HERE),str(P/'experimental')]
from contract import canonical,strict_loads,MAX_REQUEST,MAX_REPLY
from adapter import check

def send(r):
    b=canonical(r)
    if len(b)>MAX_REPLY:raise ValueError('reply size limit')
    sys.stdout.buffer.write(b+b'\n');sys.stdout.buffer.flush()
def main():
    if not __debug__:return 2
    root,b,role,limit,cpu=sys.argv[1:]
    if b!='continuous' or role not in ('produce','verify'):return 2
    resource.setrlimit(resource.RLIMIT_AS,(int(limit),int(limit)));resource.setrlimit(resource.RLIMIT_CPU,(int(cpu),int(cpu)));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if role=='produce':from adapter import produce
    send({'ready':True,'backend':b,'role':role})
    while True:
        line=sys.stdin.buffer.readline(MAX_REQUEST+1025)
        if not line:return 0
        if len(line)>MAX_REQUEST+1024 or not line.endswith(b'\n'):return 3
        env=strict_loads(line)
        if type(env) is not dict or set(env)!={'id','request'} or type(env['id']) is not int:return 3
        try:
            q=env['request'];r={'certificate':produce(q)} if role=='produce' else {'ok':check(q['request'],q['certificate'])}
            if len(canonical(r))>MAX_REQUEST-4096:r={'reason':'certificate size limit'}
        except MemoryError:return 75
        except (ValueError,TypeError,KeyError,IndexError,AssertionError,RuntimeError,ImportError,ArithmeticError,RecursionError,AttributeError,StopIteration) as e:r={'reason':type(e).__name__+': '+str(e)[:200]}
        send({'id':env['id'],'result':r})
if __name__=='__main__':raise SystemExit(main())
