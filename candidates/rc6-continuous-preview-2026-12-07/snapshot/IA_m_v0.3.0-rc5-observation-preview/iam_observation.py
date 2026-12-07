#!/usr/bin/env python3
"""Opt-in RC5 observation preview. Explicit legacy route, never silent fallback."""
import argparse,sys,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;P=ROOT/'IA_m_v0.3.0-rc5-m09-preview';sys.path[:0]=[str(P),str(ROOT/'observation'),str(ROOT/'sources/Homometria_selector_sondas')]
import iam_rc5_preview as prev
from contract import canonical,digest,MAX_REQUEST
from supervisor import Slot,stop_check,TransportError
VERSION='0.3.0-rc5-observation-preview';FAMILY='observation'
OPS={('m07','phase_probe_fixed'),('m07','phase_probe_adaptive'),('m09','moment_probe_plan')}
ERRORS=(ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError,OSError,TransportError)
def special(q):return type(q) is dict and type(q.get('module')) is str and type(q.get('operation')) is str and (q['module'],q['operation']) in OPS
class Engine(prev.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.slots.update({(FAMILY,r):Slot(self,FAMILY,r) for r in ('produce','verify')})
    def command(self,b,role):
        if b!=FAMILY:return super().command(b,role)
        return [sys.executable,'-I','-u',str(ROOT/'observation/child.py'),str(self.root),b,role,str(self.memory_bytes),str(self.cpu_seconds)]
class Gateway(prev.Gateway):
    def __init__(self,root=prev.base.DEFAULT_RC3,mode='isolated',**kw):
        if mode not in ('isolated','persistent'):raise ValueError('execution mode')
        if mode=='isolated':
            if kw.get('max_requests',1)!=1:raise ValueError('isolated mode')
            kw['max_requests']=1
        self.engine=Engine(root,**kw)
    def run(self,req,timeout=60,cancel=None):
        if not special(req):return super().run(req,timeout,cancel)
        try:
            end=self.engine.deadline(timeout);req=prev.base.copy_wire(req)
            x=self.engine.slots[FAMILY,'produce'].invoke(req,end,cancel)
            if set(x)!={'certificate'}:raise ValueError(x.get('reason','no certificate'))
            c=x['certificate'];r={'version':VERSION,'request_hash':digest(req),'status':'certificate_checked','result':{'family':FAMILY,'certificate':c}}
            if len(canonical(r))+len(canonical(req))>MAX_REQUEST-2048:raise ValueError('combined wire limit')
            if self.engine.slots[FAMILY,'verify'].invoke({'request':req,'certificate':c},end,cancel)!={'ok':True}:raise ValueError('checker rejected')
            stop_check(end,cancel,self.engine.closing);return r
        except ERRORS as e:r=self.abstain(req,e);r['version']=VERSION;return r
    def verify_record(self,req,rec,timeout=60,cancel=None):
        if not special(req):return super().verify_record(req,rec,timeout,cancel)
        try:
            end=self.engine.deadline(timeout);req=prev.base.copy_wire(req);rec=prev.base.copy_wire(rec)
            if type(rec) is not dict or set(rec)!={'version','request_hash','status','result'} or rec['version']!=VERSION or rec['request_hash']!=digest(req) or rec['status']!='certificate_checked':return False
            r=rec['result']
            if type(r) is not dict or set(r)!={'family','certificate'} or r['family']!=FAMILY:return False
            ok=self.engine.slots[FAMILY,'verify'].invoke({'request':req,'certificate':r['certificate']},end,cancel)=={'ok':True}
            stop_check(end,cancel,self.engine.closing);return ok
        except ERRORS:return False

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('request',nargs='?');a.add_argument('--verify');a.add_argument('--list',action='store_true');a.add_argument('--serve',action='store_true');a.add_argument('--legacy',action='store_true');a.add_argument('--mode',choices=('isolated','persistent'),default='isolated');a.add_argument('--timeout',type=float,default=60);x=a.parse_args()
    if x.legacy:
        if x.serve:a.error('--legacy is explicit one-shot only')
        args=[sys.executable,str(prev.base.DEFAULT_RC3/'iam.py'),'--timeout',str(int(x.timeout))]
        if x.list:args+=['--list']
        if x.request:args+=[x.request]
        if x.verify:args+=['--verify',x.verify]
        return subprocess.call(args)
    if x.list:
        prev.base.print_wire({'version':VERSION,'protected':{'m01':['linear','linear_batch'],'m09':['bounds_exact',*prev.OPS,'moment_probe_plan'],'m07':['phase_probe_fixed','phase_probe_adaptive']},'legacy':'explicit --legacy; original rc3 semantics, known old M01 verifier weakness'});return 0
    if x.serve and (x.request or x.verify):a.error('--serve does not accept paths')
    try:
        with Gateway(mode=x.mode) as g:
            if x.serve:
                while True:
                    line=sys.stdin.buffer.readline(MAX_REQUEST+1)
                    if not line:return 0
                    if len(line)>MAX_REQUEST or not line.endswith(b'\n'):return 2
                    e=None
                    try:
                        e=prev.base.input_loads(line)
                        if type(e) is not dict or set(e) not in ({'request'},{'request','record'}):raise ValueError('envelope')
                        q=prev.base.prepare_request(e['request']);out=g.verify_record(q,e['record'],x.timeout) if 'record' in e else g.run(q,x.timeout)
                    except ERRORS as exc:out=False if type(e) is dict and 'record' in e else g.abstain(None,exc)
                    prev.base.print_wire(out)
            else:
                q=prev.base.read(x.request,request=True);out=g.verify_record(q,prev.base.read(x.verify),x.timeout) if x.verify else g.run(q,x.timeout);prev.base.print_wire(out);return int(x.verify is not None and not out)
    except ERRORS as e:prev.base.print_wire(False if x.verify else {'version':VERSION,'status':'abstain','result':{'reason':str(e)[:240]}});return 1
if __name__=='__main__':raise SystemExit(main())
