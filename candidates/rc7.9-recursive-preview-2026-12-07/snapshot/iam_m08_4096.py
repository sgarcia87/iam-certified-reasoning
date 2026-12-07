#!/usr/bin/env python3
"""Explicit M08 4096-bit experimental route. Core IAMath remains RC7.6.
No legacy M01, Lean downgrade or fixture lookup. Linux/POSIX local research CLI.
"""
from pathlib import Path
import argparse,sys,os,time,math,signal,subprocess,shutil
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'m08_4096'))
from wire import *
EXIT={'valid':0,'invalid':1,'inconclusive':3}
UNREAD=object()
def safe_hash(x):
    try:return None if x is UNREAD else digest(x)
    except (ValueError,TypeError,ArithmeticError,UnicodeError,RecursionError):return None
def read(path,cap):
    if path is None:return load(sys.stdin.buffer.read(cap+1),cap)
    with open(path,'rb') as f:return load(f.read(cap+1),cap)
def invoke(role,payload,end):
    data=canonical(payload);require(len(data)<=MAX_WIRE,'combined wire limit');left=end-time.monotonic()
    if left<=0:return None,'timeout'
    env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'};env.pop('PYTHONOPTIMIZE',None)
    try:p=subprocess.Popen([sys.executable,'-I','-B',str(HERE/'m08_4096/worker.py'),role],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,start_new_session=True)
    except OSError as e:return None,'worker unavailable: '+str(e)
    try:
        out,err=p.communicate(data,timeout=max(0,end-time.monotonic()))
    except subprocess.TimeoutExpired:
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        p.communicate();return None,'timeout'
    if time.monotonic()>=end:return None,'timeout'
    try:
        require(p.returncode==0,'worker process failed');r=load(out);require(type(r) is dict,'worker reply')
        if 'unavailable' in r:return None,str(r['unavailable'])[:240]
        return r,None
    except (ValueError,TypeError,ArithmeticError,UnicodeError,RecursionError) as e:return None,'worker reply: '+str(e)
def result(n,cert):return {'candidate':n,'certificate':cert,'verification_backend':'python_exact','scope':SCOPE}
def verify_record(q,r,end):
    try:
        request(q);require(type(r) is dict and set(r)=={'version','request_hash','status','result'} and r['version'] in (VERSION,OLD,PATCH,V3072,P3072) and r['request_hash']==digest(q) and r['status']=='certificate_checked','record contract/hash mismatch')
        v=r['result'];require(type(v) is dict and set(v)=={'candidate','certificate','scope','verification_backend'},'result schema')
        require(v['verification_backend']=='python_exact' and v['scope']==SCOPE,'result scope/backend mismatch')
        c=v['certificate'];reply,why=invoke('verify',{'request':q,'certificate':c,'checker':r['version']},end)
        if reply is None:return 'inconclusive',why
        if reply.get('ok') is False:return 'invalid',reply.get('reason','checker rejected')
        if set(reply)=={'ok','candidate'} and reply['ok'] is True:
            if canonical(v)==canonical(result(reply['candidate'],c)):return 'valid','independent exact verifier accepted'
            return 'invalid','result differs from exact verifier'
        return 'inconclusive','unclassified verifier reply'
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,UnicodeError,RecursionError) as e:return 'invalid',str(e)
    except (OSError,RuntimeError,MemoryError) as e:return 'inconclusive',str(e)
def solve(q,end):
    attempts=[]
    def out(reason):return {'version':VERSION,'request_hash':safe_hash(q),'status':'abstain','result':{'reason':reason,'attempts':attempts}}
    try:
        s,k,imported=request(q)
        if imported:methods=[None]
        else:
            methods=(['pocklington'] if s.bit_length()<=2048 else [])+(['pari'] if shutil.which('gp') else [])
            if not methods:return out('PARI/GP proposer required above 2048 bits; verification of supplied proof available')
        budget_end=time.monotonic()+max(0,end-time.monotonic())*.65
        for i,method in enumerate(methods):
            if method is None:c=q['problem']['certificate']
            else:
                left=max(0,budget_end-time.monotonic());proposal_end=time.monotonic()+left/(len(methods)-i)
                r,why=invoke('produce',{'request':q,'method':method},proposal_end)
                if r is None or set(r)!={'certificate'}:attempts.append({'method':method,'stage':'proposal','reason':why or 'bad proposal'});continue
                c=r['certificate']
            reply,why=invoke('verify',{'request':q,'certificate':c,'checker':VERSION},end)
            if reply is not None and set(reply)=={'ok','candidate'} and reply['ok'] is True:
                record={'version':VERSION,'request_hash':digest(q),'status':'certificate_checked','result':result(reply['candidate'],c)}
                require(len(canonical(record))+len(canonical(q))<=MAX_WIRE,'combined record wire limit');return record
            attempts.append({'method':method,'stage':'verification','reason':why or str(reply.get('reason','unclassified checker reply'))})
        return out(attempts[-1]['reason'] if attempts else 'no verified proposal')
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,UnicodeError,RecursionError,OSError,RuntimeError,MemoryError) as e:return out(str(e)[:240])
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('request',nargs='?');a.add_argument('--list',action='store_true');g=a.add_mutually_exclusive_group();g.add_argument('--verify');g.add_argument('--verify-detailed');a.add_argument('--timeout',type=float,default=120);x=a.parse_args()
    if x.list and (x.request is not None or x.verify is not None or x.verify_detailed is not None):a.error('--list cannot be combined with a request or verification')
    if not math.isfinite(x.timeout) or not 0<x.timeout<=1800:a.error('--timeout must be in (0,1800] seconds')
    if not sys.platform.startswith('linux') or not __debug__:a.error('Linux with assertions enabled required')
    if x.list:
        print(json.dumps({'version':VERSION,'module':'m08','operations':list(OPS),'max_bits':4096,'max_steps':1000,'verification':'Python exact, separate process; no Lean downgrade','accepted_record_versions':[VERSION,OLD,PATCH,V3072,P3072],'maximum_timeout_s':1800,'legacy_2048_records':'use frozen exact checker'}));return 0
    start=time.monotonic();end=start+x.timeout;q=r=UNREAD;errors=[]
    for what,path,cap in [('request',x.request,MAX_INPUT)]+([('record',x.verify or x.verify_detailed,MAX_WIRE)] if x.verify is not None or x.verify_detailed is not None else []):
        try:
            v=read(path,cap)
            if what=='request':q=v
            else:r=v
        except (ValueError,TypeError,ArithmeticError,UnicodeError,RecursionError) as e:errors.append(('invalid',what+': '+str(e)))
        except (OSError,MemoryError,RuntimeError) as e:errors.append(('inconclusive',what+': '+str(e)))
    if x.verify is not None or x.verify_detailed is not None:
        if errors:status='invalid' if any(k=='invalid' for k,_ in errors) else 'inconclusive';reason='; '.join(v for _,v in errors)
        else:status,reason=verify_record(q,r,end)
        if x.verify is not None:print(json.dumps(status=='valid'));return int(status!='valid')
        print(json.dumps({'version':VERSION,'status':status,'reason':reason,'request_hash':safe_hash(q),'record_hash':safe_hash(r),'elapsed_s':round(time.monotonic()-start,6)}));return EXIT[status]
    rec={'version':VERSION,'request_hash':safe_hash(q),'status':'abstain','result':{'reason':'; '.join(v for _,v in errors)}} if errors else solve(q,end)
    print(json.dumps(rec,ensure_ascii=False,allow_nan=False));return 0 if rec['status']=='certificate_checked' else 3
if __name__=='__main__':raise SystemExit(main())
