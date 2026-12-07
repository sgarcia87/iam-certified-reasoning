"""Opt-in supervised M01 transport. Linux/POSIX prototype, not a sandbox.

One producer and one verifier per requested backend, one in-flight request per
worker. New sessions; no retries, caches, or changes to the frozen engine.
"""
from pathlib import Path
import contextlib, os, sys, signal, selectors, subprocess, threading, time, math, hashlib
from contract import (canonical,strict_loads,digest,validate,check_certificate,
                      record_ok,MAX_REQUEST,MAX_REPLY,SCOPE,VERSION)
FROZEN_ZIP_SHA="b9c55f6b2943a95335fb87bf0fdd1782045d005d60dd4fc4b37e13a47aaffc1f"

class TransportError(Exception): pass
class Deadline(TransportError): pass
class Cancelled(TransportError): pass

def stop_check(deadline,cancel,closing):
    if closing.is_set() or (cancel is not None and cancel.is_set()):raise Cancelled("cancelled")
    if time.monotonic()>=deadline:raise Deadline("timeout")

def left(deadline):return max(0,deadline-time.monotonic())

def root_integrity(root):
    """Match the bundled canonical manifest; check all 425 entries."""
    root=Path(root).resolve()
    expected=Path(__file__).with_name("RC3_SHA256SUMS").read_bytes()
    if (root/"SHA256SUMS").read_bytes()!=expected:raise ValueError("RC3 manifest mismatch")
    for line in expected.decode().splitlines():
        h,name=line.split("  ",1);f=root/name
        if not f.is_file() or f.is_symlink() or hashlib.sha256(f.read_bytes()).hexdigest()!=h:
            raise ValueError("RC3 source mismatch: "+name)
    return root

class Slot:
    def __init__(self,owner,backend,role):
        self.owner=owner;self.backend=backend;self.role=role
        self.lock=threading.Lock();self.p=None;self.calls=0;self.seq=0
        self.starts=0;self.retirements=0;self.failures=0
    @property
    def pid(self):return self.p.pid if self.p is not None else None
    def retire(self):
        p=self.p;self.p=None;self.calls=0
        if p is None:return
        self.retirements+=1
        # Always target the session's group, including any children; even if
        # its leader has exited. This is cleanup, not adversarial containment.
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        except OSError:
            with contextlib.suppress(OSError):p.kill()
        for f in (p.stdin,p.stdout):
            with contextlib.suppress(OSError):f.close()
        try:p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            # SIGKILL cannot interrupt a kernel uninterruptible wait.
            # Fail closed; do not silently reuse this worker.
            self.owner.unreaped.append(p)
    def wait_io(self,fd,event,deadline,cancel):
        with selectors.DefaultSelector() as sel:
            sel.register(fd,event)
            while True:
                stop_check(deadline,cancel,self.owner.closing)
                if sel.select(min(0.05,left(deadline))):return
    def read(self,deadline,cancel):
        fd=self.p.stdout.fileno();buf=bytearray()
        while True:
            self.wait_io(fd,selectors.EVENT_READ,deadline,cancel)
            try:b=os.read(fd,min(65536,MAX_REPLY+2-len(buf)))
            except BlockingIOError:continue
            if not b:raise TransportError("worker closed output")
            buf.extend(b)
            if len(buf)>MAX_REPLY+1:raise TransportError("oversized reply")
            if b"\n" in buf:
                # A child must send exactly one frame for each request.
                data,tail=buf.split(b"\n",1)
                if tail:raise TransportError("extra protocol frame")
                try:obj=strict_loads(data)
                except (ValueError,TypeError,UnicodeError,RecursionError):raise TransportError("malformed reply")
                stop_check(deadline,cancel,self.owner.closing)
                return obj
    def write(self,wire,deadline,cancel):
        fd=self.p.stdin.fileno();data=memoryview(wire)
        while data:
            self.wait_io(fd,selectors.EVENT_WRITE,deadline,cancel)
            try:n=os.write(fd,data[:65536])
            except BlockingIOError:continue
            if n<=0:raise TransportError("worker closed input")
            data=data[n:]
    def start(self,deadline,cancel):
        stop_check(deadline,cancel,self.owner.closing)
        cmd=self.owner.command(self.backend,self.role)
        env={"PATH":os.defpath,"LANG":"C.UTF-8","LC_ALL":"C.UTF-8",
             "OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1",
             "MKL_NUM_THREADS":"1","NUMEXPR_NUM_THREADS":"1"}
        self.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,bufsize=0,cwd=self.owner.root/"core",
            env=env,close_fds=True,start_new_session=True)
        self.starts+=1;self.calls=0
        os.set_blocking(self.p.stdin.fileno(),False);os.set_blocking(self.p.stdout.fileno(),False)
        hello=self.read(deadline,cancel)
        if type(hello) is not dict or set(hello)!={"ready","backend","role"} or hello["ready"] is not True or hello["backend"]!=self.backend or hello["role"]!=self.role:
            raise TransportError("invalid handshake")
    def invoke(self,req,deadline,cancel):
        # Waiting for a busy slot consumes this request's own deadline.
        # Cancelling a queued request must NOT kill the active request.
        while True:
            stop_check(deadline,cancel,self.owner.closing)
            if self.lock.acquire(timeout=min(.05,left(deadline))):break
        try:
            stop_check(deadline,cancel,self.owner.closing)
            if self.p is not None and (self.p.poll() is not None or self.calls>=self.owner.max_requests):
                self.retire()
            self.seq+=1
            wire=canonical({"id":self.seq,"request":req})+b"\n"
            if len(wire)>MAX_REQUEST+1024:raise TransportError("request too large")
            if self.p is None:self.start(deadline,cancel)
            self.write(wire,deadline,cancel)
            r=self.read(deadline,cancel)
            if type(r) is not dict or set(r)!={"id","result"} or type(r["id"]) is not int or r["id"]!=self.seq or type(r["result"]) is not dict:
                raise TransportError("unexpected reply id or shape")
            result=r["result"];self.calls+=1
            # Recycle after a successful exchange at the configured ceiling.
            if self.calls>=self.owner.max_requests:self.retire()
            return result
        except (OSError,ValueError,TypeError,RecursionError,TransportError) as e:
            self.failures+=1;self.retire()
            if isinstance(e,TransportError):raise
            raise TransportError(type(e).__name__) from None
        finally:self.lock.release()

class Supervisor:
    """Trusted local caller only. Backend selection explicit (default Python).

    `max_requests=1` is the matched isolated control with identical guards.
    A run uses the original producer+its check, a second process's original
    verifier, and an independent exact-integer witness check. `verify_record`
    repeats the independent gate and original verifier; no producer call.
    """
    def __init__(self,root,max_requests=128,memory_bytes=1_073_741_824,cpu_seconds=120):
        if not sys.platform.startswith("linux") or not __debug__:raise RuntimeError("Linux with assertions enabled required")
        if type(max_requests) is not int or not 1<=max_requests<=1024:raise ValueError("recycle limit")
        if type(memory_bytes) is not int or not 128*1024**2<=memory_bytes<=4*1024**3:raise ValueError("memory limit")
        if type(cpu_seconds) is not int or not 1<=cpu_seconds<=600:raise ValueError("CPU lifetime")
        self.root=root_integrity(root);self.max_requests=max_requests
        self.memory_bytes=memory_bytes;self.cpu_seconds=cpu_seconds
        self.closing=threading.Event();self.unreaped=[]
        self.slots={(b,r):Slot(self,b,r) for b in ("python","numpy") for r in ("produce","verify")}
    def command(self,b,r):
        return [sys.executable,"-I","-u",str(Path(__file__).with_name("worker_child.py").resolve()),
                str(self.root),b,r,str(self.memory_bytes),str(self.cpu_seconds)]
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
    def close(self):
        self.closing.set()
        for slot in self.slots.values():
            with slot.lock:slot.retire()
    def deadline(self,timeout):
        if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=60:raise ValueError("timeout must be in (0,60]")
        return time.monotonic()+timeout
    def abstain(self,req,reason):
        try:h=digest(req)
        except (ValueError,TypeError,RecursionError,UnicodeError):h=None
        return {"version":VERSION,"request_hash":h,"status":"abstain","result":{"verified":False,"reason":str(reason)[:240]}}
    def run(self,req,timeout=60,cancel=None):
        try:
            end=self.deadline(timeout)
            # Copy by strict JSON to prevent later caller mutation of the object.
            validate(req);req=strict_loads(canonical(req))
            stop_check(end,cancel,self.closing)
            b=req["problem"].get("backend","python")
            r=self.slots[b,"produce"].invoke(req,end,cancel)
            rec={"version":VERSION,"request_hash":digest(req),"status":"verified","result":r}
            if not record_ok(req,rec):return self.abstain(req,"producer rejected or exact witness gate failed")
            stop_check(end,cancel,self.closing)
            chk=self.slots[b,"verify"].invoke({**req,"checking":True,"certificate":r["certificate"]},end,cancel)
            if canonical(chk)!=canonical(r):return self.abstain(req,"independent worker check rejected")
            stop_check(end,cancel,self.closing)
            return rec
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError,ArithmeticError,UnicodeError,TransportError,OSError) as e:
            return self.abstain(req,str(e))
    def verify_record(self,req,rec,timeout=60,cancel=None):
        try:
            end=self.deadline(timeout);validate(req)
            if len(canonical(rec))>MAX_REQUEST:return False
            req=strict_loads(canonical(req));rec=strict_loads(canonical(rec))
            if not record_ok(req,rec):return False
            stop_check(end,cancel,self.closing)
            r=rec["result"];b=req["problem"].get("backend","python")
            chk=self.slots[b,"verify"].invoke({**req,"checking":True,"certificate":r["certificate"]},end,cancel)
            stop_check(end,cancel,self.closing)
            return canonical(chk)==canonical(r)
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError,ArithmeticError,UnicodeError,TransportError,OSError):
            return False
    def stats(self):
        return {b+"/"+r:{"starts":s.starts,"retirements":s.retirements,"failures":s.failures,"pid":s.pid,"calls":s.calls} for (b,r),s in self.slots.items()}
