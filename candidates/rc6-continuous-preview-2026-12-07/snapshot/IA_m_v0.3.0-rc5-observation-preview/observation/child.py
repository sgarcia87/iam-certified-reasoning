import sys,resource
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;P=ROOT/'IA_m_v0.3.0-rc5-m09-preview';sys.path[:0]=[str(HERE),str(P/'m09_special'),str(P/'IA_m_v0.3.0-rc4-experimental'/'experimental'),str(ROOT/'sources/Homometria_selector_sondas')]
from contract import canonical,strict_loads,MAX_REQUEST,MAX_REPLY
from joint import check as joint_check
from phase import check as phase_check

def send(r):
    b=canonical(r)
    if len(b)>MAX_REPLY:raise ValueError('reply size limit')
    sys.stdout.buffer.write(b+b'\n');sys.stdout.buffer.flush()
def main():
    if not __debug__:return 2
    root,b,role,limit,cpu=sys.argv[1:]
    if b!='observation' or role not in ('produce','verify'):return 2
    resource.setrlimit(resource.RLIMIT_AS,(int(limit),int(limit)));resource.setrlimit(resource.RLIMIT_CPU,(int(cpu),int(cpu)));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if role=='produce':
        from joint import produce as joint_produce
        from phase import produce as phase_produce
    send({'ready':True,'backend':b,'role':role})
    while True:
        line=sys.stdin.buffer.readline(MAX_REQUEST+1025)
        if not line:return 0
        if len(line)>MAX_REQUEST+1024 or not line.endswith(b'\n'):return 3
        env=strict_loads(line)
        if type(env) is not dict or set(env)!={'id','request'} or type(env['id']) is not int:return 3
        try:
            q=env['request']
            if role=='produce':r={'certificate':(joint_produce if q['module']=='m09' else phase_produce)(q)}
            else:
                req=q['request'];r={'ok':(joint_check if req['module']=='m09' else phase_check)(req,q['certificate'])}
            if len(canonical(r))>MAX_REQUEST-4096:r={'reason':'certificate size limit'}
        except MemoryError:return 75
        except (ValueError,TypeError,KeyError,IndexError,AssertionError,RuntimeError,ImportError,ArithmeticError,RecursionError,AttributeError) as e:r={'reason':type(e).__name__+': '+str(e)[:200]}
        send({'id':env['id'],'result':r})
if __name__=='__main__':raise SystemExit(main())
