"""One-shot POSIX supervisor, one wall deadline for parsing, checking and subprocesses."""
import argparse,hashlib,json,math,os,resource,signal,subprocess,sys,time
from pathlib import Path
from dag import MAX_BYTES,MAX_BITS,VERSION,Invalid,Unavailable,read_bytes,verify
HERE=Path(__file__).resolve().parent
EXE=HERE.parent/'build'/'gmp_dag'
def worker():
    bundle_hash=None
    try:
        seconds=float(sys.argv[2]);workers=int(sys.argv[3]);deadline=time.monotonic()+seconds
        resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));c=max(1,math.ceil(seconds)+1);resource.setrlimit(resource.RLIMIT_CPU,(c,c));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
        raw=sys.stdin.buffer.read(MAX_BYTES+1);b=read_bytes(raw)
        from dag import sha
        bundle_hash=sha(b)
        r=verify(b,EXE,workers,deadline);r['backend_sha256']=hashlib.sha256(EXE.read_bytes()).hexdigest()
    except (Unavailable,OSError,subprocess.TimeoutExpired,MemoryError) as e:r={'status':'inconclusive','reason':str(e)[:200] or type(e).__name__}
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError,AttributeError) as e:r={'status':'invalid','reason':str(e)[:200] or type(e).__name__}
    except Exception as e:r={'status':'inconclusive','reason':type(e).__name__+': '+str(e)[:160]}
    r.setdefault('bundle_hash',bundle_hash)
    print(json.dumps(r,separators=(',',':'),allow_nan=False));return {'valid':0,'invalid':1,'inconclusive':3}[r['status']]

def supervise(path,seconds,workers):
    t=time.monotonic();p=None;raw_hash=None;bundle_hash=None
    def finish(r):
        r.setdefault('bundle_hash',bundle_hash);r['input_sha256']=raw_hash;r['version']=VERSION;r['wall_s']=round(time.monotonic()-t,6);return r
    try:
        # Bounded regular-file input only; no FIFO can block the supervisor before the deadline.
        if not Path(path).is_file():raise Invalid('expected regular file')
        with open(path,'rb') as f:raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise Invalid('bundle byte limit')
        raw_hash=hashlib.sha256(raw).hexdigest()
        left=seconds-(time.monotonic()-t)
        if left<=0:raise Unavailable('timeout')
        p=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'_worker',str(left),str(workers)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        out,err=p.communicate(raw,timeout=max(0.000001,seconds-(time.monotonic()-t)))
        if time.monotonic()-t>seconds:raise Unavailable('timeout')
        if p.returncode not in (0,1,3):raise Unavailable('worker exit '+str(p.returncode))
        try:r=json.loads(out)
        except (ValueError,UnicodeError):raise Unavailable('unexpected worker reply')
        if type(r) is not dict or r.get('status') not in ('valid','invalid','inconclusive') or p.returncode!={'valid':0,'invalid':1,'inconclusive':3}[r['status']]:raise Unavailable('unexpected worker status')
        return finish(r)
    except Invalid as e:return finish({'status':'invalid','reason':str(e)})
    except (subprocess.TimeoutExpired,Unavailable,OSError,MemoryError) as e:
        if p is not None:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.communicate()
        return finish({'status':'inconclusive','reason':'timeout' if isinstance(e,subprocess.TimeoutExpired) else str(e)[:200]})

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('bundle',nargs='?');a.add_argument('--list',action='store_true');a.add_argument('--timeout',type=float,default=120);a.add_argument('--jobs',type=int,default=1);x=a.parse_args()
    if x.list and x.bundle:a.error('--list cannot be combined with a proof bundle')
    if not math.isfinite(x.timeout) or not 0<x.timeout<=1800 or not 1<=x.jobs<=4:a.error('timeout: (0,1800]; jobs: 1..4')
    if x.list:
        print(json.dumps({'format':VERSION,'max_bits':MAX_BITS,'claims':['prime','next_prime','largest_below','no_primes'],'jobs_max':4,'backend':str(EXE),'persistent_trust_cache':False}));return 0
    if not x.bundle:a.error('bundle required')
    r=supervise(x.bundle,x.timeout,x.jobs);print(json.dumps(r,ensure_ascii=False,allow_nan=False));return {'valid':0,'invalid':1,'inconclusive':3}[r['status']]
if __name__=='__main__':raise SystemExit(worker() if len(sys.argv)>1 and sys.argv[1]=='_worker' else main())
