#!/usr/bin/env python3
"""IAMath RC7.6: exact pair masks, optional lazy coverage and verified deadline checkpoints."""
import argparse,sys,subprocess,time,math,threading
from decimal import Decimal, InvalidOperation
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
RC6=ROOT/'IA_m_v0.3.0-rc6-continuous-preview'
sys.path.insert(0,str(RC6))
import iam_continuous as prev
from iam_rc5_preview import base
from contract import canonical,digest,MAX_REQUEST
from supervisor import Slot,stop_check,TransportError
import legacy_m01 as migration
import legacy_boundary
VERSION='0.3.0-rc7.6-performance-preview'
RC75_VERSION='0.3.0-rc7.5-observation-preview'
RC74_VERSION='0.3.0-rc7.4-isolation-preview'
RC73_VERSION='0.3.0-rc7.3-assurance-preview'
RC72_VERSION='0.3.0-rc7.2-interface-preview'
RC71_VERSION='0.3.0-rc7.1-corrective-preview'
RC7_VERSION='0.3.0-rc7-consolidated-preview'
FAMILY='shared_bias'; OP='affine_probe_adaptive2_shared_bias'
ERRORS=prev.ERRORS+(RuntimeError,)
PROTECTED={'m01':['linear','linear_batch'],'m07':['phase_probe_fixed','phase_probe_adaptive'],'m09':['bounds_exact','third_moment_exact','third_moment_bands','moment_probe_plan','affine_probe_adaptive2','polytope_probe_fixed',OP]}
FOLLOW_OPS={('m09',OP),('m09','affine_probe_adaptive2'),('m09','moment_probe_plan')}

def special(q):
    return type(q) is dict and q.get('module')=='m09' and q.get('operation')==OP

def need(ok,msg='invalid record or envelope'):
    if not ok:raise ValueError(msg)

def record_certificate(req,rec):
    need(type(rec) is dict and set(rec)=={'version','request_hash','status','result'})
    need(rec['version'] in (VERSION,RC75_VERSION,RC74_VERSION,RC73_VERSION,RC72_VERSION,RC71_VERSION,RC7_VERSION) and rec['request_hash']==digest(req) and rec['status']=='certificate_checked')
    r=rec['result'];need(type(r) is dict and set(r)=={'family','certificate'} and r['family']==FAMILY)
    if rec['version']==RC7_VERSION:
        # Do not silently extend the frozen RC7 certificate wire contract.
        def old_cap(v):
            if type(v) is str:need(len(v)<=256,'RC7 certificate string budget')
            elif type(v) is int:need(v.bit_length()<=768,'RC7 certificate integer budget')
            elif type(v) is list:
                for x in v:old_cap(x)
            elif type(v) is dict:
                for x in v.values():old_cap(x)
        old_cap(r['certificate'])
    return r['certificate']

def wire_cap(*objects):
    need(sum(len(canonical(o)) for o in objects)<=MAX_REQUEST-4096,'combined wire limit')

def feasible_certificate(req,rec):
    need(type(rec) is dict and set(rec)=={'version','request_hash','status','result'})
    need(rec['version']==VERSION and rec['status']=='feasible_checked' and rec['request_hash']==digest(req),'feasible record contract')
    r=rec['result'];need(type(r) is dict and set(r)=={'family','feasible_certificate'} and r['family']==FAMILY,'feasible record family')
    return r['feasible_certificate']

def is_feasible_record(rec):
    return type(rec) is dict and rec.get('status')=='feasible_checked'

class TimedSlot(Slot):
    """Per-thread durations; startup is the handshake, not CPU search time."""
    def __init__(self,*a):super().__init__(*a);self.local=threading.local()
    def start(self,*a):
        t=time.monotonic()
        try:return super().start(*a)
        finally:self.local.startup=getattr(self.local,'startup',0)+time.monotonic()-t
    def invoke(self,*a):
        self.local.startup=0;t=time.monotonic()
        try:return super().invoke(*a)
        finally:
            total=time.monotonic()-t;startup=self.local.startup
            self.local.last={'wall_s':round(total,6),'startup_s':round(startup,6),'nonstartup_s':round(max(0,total-startup),6)}

class Engine(prev.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.slots.update({(FAMILY,r):TimedSlot(self,FAMILY,r) for r in ('produce','verify')})
    def command(self,b,role):
        if b!=FAMILY:return super().command(b,role)
        return [sys.executable,'-I','-u',str(ROOT/('shared_budget' if role=='produce' else 'shared_observation')/'worker.py'),str(self.root),b,role,str(self.memory_bytes),str(self.cpu_seconds)]

class Gateway(prev.Gateway):
    def __init__(self,root=base.DEFAULT_RC3,mode='isolated',**kw):
        need(mode in ('isolated','persistent'),'execution mode')
        if mode=='isolated':
            need(kw.get('max_requests',1)==1,'isolated mode');kw['max_requests']=1
        self.engine=Engine(root,**kw)
    def run(self,req,timeout=60,cancel=None,*,lazy=False):
        if not special(req):
            if lazy:return interface_error(req,ValueError('lazy coverage only supports shared bias'))
            return super().run(req,timeout,cancel)
        try:
            end=self.engine.deadline(timeout);req=base.copy_wire(req)
            x=self.engine.slots[FAMILY,'produce'].invoke({'request':req,'strategy':'lazy'} if lazy else req,end,cancel)
            need(set(x)=={'certificate'},x.get('reason','no certificate'))
            c=x['certificate'];r={'version':VERSION,'request_hash':digest(req),'status':'certificate_checked','result':{'family':FAMILY,'certificate':c}}
            wire_cap(req,r)
            need(self.engine.slots[FAMILY,'verify'].invoke({'request':req,'certificate':c},end,cancel)=={'ok':True},'independent checker rejected')
            stop_check(end,cancel,self.engine.closing);return r
        except ERRORS as e:
            r=self.abstain(req,e);r['version']=VERSION;return r
    def run_anytime(self,req,timeout=60,cancel=None,*,lazy=False):
        """Opt-in, one absolute deadline. Keep only independently verified checkpoints.
        Full fixed-menu proposal first; never claim an adaptive upper bound for
        a plan using >2 probes. The full original optimization still follows.
        """
        start=time.monotonic();timings=[];saved=None;reason=None;h=None
        def stage(role,label,payload):
            slot=self.engine.slots[FAMILY,role]
            try:return slot.invoke(payload,end,cancel)
            finally:timings.append({'stage':label,**slot.local.last})
        def output(status,record,why):
            return {'version':VERSION,'request_hash':h,'status':status,'record':record,'reason':why,
                    'timing':{'deadline_s':timeout,'elapsed_s':round(time.monotonic()-start,6),'stages':timings},
                    'optimality_proved':status=='certificate_checked' and record['result']['certificate']['bound'] is not None and record['result']['certificate']['fixed']['bound'] is not None,
                    'full_certificate_checked':status=='certificate_checked'}
        try:
            end=self.engine.deadline(timeout);req=base.copy_wire(req);h=digest(req)
            need(special(req),'anytime only supports m09/'+OP)
            # Proposal has no authority until independently checked. No need
            # to spend the entire deadline looking for an optimal first plan.
            p=stage('produce','checkpoint_proposal',{'request':req,'strategy':'checkpoint'})
            if set(p)=={'feasible_certificate'}:
                c=p['feasible_certificate'];r={'version':VERSION,'request_hash':h,'status':'feasible_checked','result':{'family':FAMILY,'feasible_certificate':c}}
                wire_cap(req,r)
                if stage('verify','checkpoint_verification',{'request':req,'feasible_certificate':c})=={'ok':True}:
                    stop_check(end,cancel,self.engine.closing);saved=r
            # Failure to obtain a checkpoint does not establish impossibility.
            p=stage('produce','optimal_search',{'request':req,'strategy':'lazy'} if lazy else req)
            need(set(p)=={'certificate'},p.get('reason','no full certificate'))
            c=p['certificate'];r={'version':VERSION,'request_hash':h,'status':'certificate_checked','result':{'family':FAMILY,'certificate':c}}
            wire_cap(req,r)
            need(stage('verify','optimal_verification',{'request':req,'certificate':c})=={'ok':True},'independent checker rejected')
            stop_check(end,cancel,self.engine.closing)
            return output('certificate_checked',r,'full exact certificate checked')
        except (Exception,MemoryError) as e:
            reason=str(e) or type(e).__name__
            return output('feasible_checked' if saved is not None else 'inconclusive',saved,reason)

    def verify_detailed(self,req,rec,timeout=60,cancel=None):
        """Classify before the old boolean gate. Never invoke a producer.

        Preserve each route's record/contract checks and verification worker.
        An explicit mathematical rejection differs from transport failure or
        an unclassified worker exception. No inference from legacy booleans.
        """
        start=time.monotonic()
        request_hash=wire_hash(req);record_hash=wire_hash(rec)
        def result(status,reason):
            return {**verification_result(status,reason,timeout,start),
                    'request_hash':request_hash,'record_hash':record_hash}
        try:
            end=self.engine.deadline(timeout)
        except (ValueError,TypeError,ArithmeticError) as e:
            return result('inconclusive',str(e))
        # Only input and record contract checks belong in the invalid branch.
        try:
            stop_check(end,cancel,self.engine.closing)
            req=base.copy_wire(req);rec=base.copy_wire(rec)
            request_hash=digest(req);record_hash=digest(rec)
            need(type(req) is dict and set(req)=={'module','operation','problem'} and type(req['module']) is str and type(req['operation']) is str and type(req['problem']) is dict,'request schema')
            op=(req['module'],req['operation'])
            if op[1] not in PROTECTED.get(op[0],[]):
                return result('inconclusive','operation outside protected scope; legacy detailed verification unavailable')
            if special(req):
                family=FAMILY;wire_cap(req,rec)
                partial=is_feasible_record(rec)
                payload={'request':req,'feasible_certificate':feasible_certificate(req,rec)} if partial else {'request':req,'certificate':record_certificate(req,rec)}
            elif op in prev.OPS or op in prev.prev.OPS or (op[0]=='m09' and op[1] in prev.prev.prev.OPS):
                if op in prev.OPS: layer=prev
                elif op in prev.prev.OPS: layer=prev.prev
                else:
                    layer=prev.prev.prev
                    layer.parse(req)
                family=layer.FAMILY
                need(type(rec) is dict and set(rec)=={'version','request_hash','status','result'} and rec['version']==layer.VERSION and rec['request_hash']==digest(req) and rec['status']=='certificate_checked','record contract or request hash mismatch')
                r=rec['result'];need(type(r) is dict and set(r)=={'family','certificate'} and r['family']==family,'record family or schema mismatch')
                # Preserve actual worker transport limits; no added wire gate
                # for old RC5/RC6 records beyond their original verifier.
                payload={'request':req,'certificate':r['certificate']}
            else:
                family,q=base.route(req)
                if family=='m01' and migration.historical(req,rec):
                    cs,missing=migration.unpack(req,rec,q)
                    need(not missing,'legacy witness incomplete; use --migrate-m01 to regenerate missing fields')
                    rec=migration.protected_record(req,q,cs,base.VERSION)
                need(type(rec) is dict and set(rec)=={'version','request_hash','status','result'} and rec['version']==base.VERSION and rec['request_hash']==digest(req) and rec['status']=='certificate_checked','record contract or request hash mismatch')
                r=rec['result'];need(type(r) is dict and set(r)==({'family','proof'} if family=='m01' else {'family','proof','original'}) and r['family']==family,'record family or schema mismatch')
                if family=='m01':
                    from contract import record_ok
                    value=r['proof'];need(record_ok(q,value),'M01 exact witness gate rejected')
                    family=q['problem'].get('backend','python')
                    payload={**q,'checking':True,'certificate':value['result']['certificate']}
                else:
                    need(canonical(r['original'])==canonical(q['problem']),'M09 original problem mismatch')
                    payload={'request':q,'result':r['proof']}
            stop_check(end,cancel,self.engine.closing)
        except (TransportError,OSError,RuntimeError,MemoryError) as e:
            return result('inconclusive',str(e) or type(e).__name__)
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError) as e:
            return result('invalid','contract: '+str(e))
        # Transport and worker execution exceptions are not negative proofs.
        try:
            reply=self.engine.slots[family,'verify'].invoke(payload,end,cancel)
            stop_check(end,cancel,self.engine.closing)
            if family in ('python','numpy'):
                if canonical(reply)==canonical(value['result']):
                    return result('valid','exact witness gate and independent verifier accepted')
                if set(reply)=={'certificate','verified','scope'} and type(reply['verified']) is bool:
                    return result('invalid','independent M01 verifier rejected or proof reply differs')
            else:
                if set(reply)=={'ok'} and reply['ok'] is True:
                    if special(req) and is_feasible_record(rec):return {**result('valid','independent verifier accepted fixed feasible checkpoint; optimality not certified'),'scope':'fixed_feasible_not_optimal'}
                    return result('valid','independent verifier accepted')
                if set(reply)=={'ok'} and reply['ok'] is False:return result('invalid','independent verifier rejected')
            return result('inconclusive','unclassified verifier reply: '+str(reply.get('reason','unexpected response shape')))
        except (Exception,MemoryError) as e:
            return result('inconclusive',str(e) or type(e).__name__)
    def verify_record(self,req,rec,timeout=60,cancel=None):
        # Original public boolean/exit-code contract: only valid is true.
        return not is_feasible_record(rec) and self.verify_detailed(req,rec,timeout,cancel)['status']=='valid'
    def migrate_m01(self,req,rec,timeout=60,cancel=None):
        """Explicit migration; never treat an old verification flag as proof."""
        start=time.monotonic()
        def result(status,reason,**fields):
            return {**verification_result(status,reason,timeout,start),**fields}
        try:
            end=self.engine.deadline(timeout);stop_check(end,cancel,self.engine.closing)
            req=base.copy_wire(req);rec=base.copy_wire(rec)
            need(migration.historical(req,rec),'only historical M01 linear/linear_batch records supported')
            family,q=base.route(req);need(family=='m01')
            cs,missing=migration.unpack(req,rec,q)
            source_hash=digest(rec)
            if missing:
                # Reject complete but incorrect claims BEFORE any regeneration.
                from contract import check_certificate
                for claim,c in zip(q['problem']['claims'],cs):
                    if set(c)==migration.FIELDS[c['status']]:
                        one={**q,'problem':{**q['problem'],'claims':[claim]}}
                        need(check_certificate(one,{'certificates':[c]}),'complete historical witness rejected')
                fresh=self.run(req,end-time.monotonic(),cancel)
                if fresh.get('status')!='certificate_checked':
                    return result('inconclusive','protected regeneration did not finish: '+str(fresh.get('result',{}).get('reason','unknown')))
                generated=fresh['result']['proof']['result']['certificate']['certificates']
                cs=migration.complete(cs,generated)
            new=migration.protected_record(req,q,cs,base.VERSION)
            wire_cap(req,new)
            stop_check(end,cancel,self.engine.closing)
            status=self.verify_detailed(req,new,end-time.monotonic(),cancel)
            if status['status']!='valid':return result(status['status'],status['reason'])
            return result('valid','exact witnesses checked; original conclusions preserved',record=new,
                          source_record_hash=source_hash,request_hash=digest(req),filled_fields=missing,
                          migration='completed_missing_witnesses' if missing else 'rechecked_existing_witnesses')
        except (TransportError,OSError,RuntimeError,MemoryError) as e:
            return result('inconclusive',str(e) or type(e).__name__)
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError) as e:
            return result('invalid',str(e))
    def follow(self,req,rec,history,timeout=60,cancel=None):
        """Follow only supported certified policies, no replanning. Raise on invalid record/history."""
        end=self.engine.deadline(timeout);req=base.copy_wire(req);rec=base.copy_wire(rec);history=base.copy_wire(history)
        wire_cap(req,rec,history);stop_check(end,cancel,self.engine.closing)
        if special(req):
            payload={'request':req,'feasible_certificate':feasible_certificate(req,rec),'history':history} if is_feasible_record(rec) else {'request':req,'certificate':record_certificate(req,rec),'history':history}
            r=self.engine.slots[FAMILY,'verify'].invoke(payload,end,cancel)
            need(set(r)=={'progress'},r.get('reason','policy rejected'));out=r['progress']
        elif type(req) is dict and req.get('module')=='m09' and req.get('operation')=='affine_probe_adaptive2':
            need(self.verify_record(req,rec,end-time.monotonic(),cancel),'record not verified')
            from follow_continuous import follow_verified
            out=follow_verified(req['problem'],rec['result']['certificate'],history)
        elif type(req) is dict and req.get('module')=='m09' and req.get('operation')=='moment_probe_plan':
            # Legacy certified replay is preserved. Its own verification gateway
            # uses the remaining deadline; no replanning. Cancellation is checked
            # before and after the inherited synchronous follow.
            from follow_policy import progress
            out=progress(req,rec,history,end-time.monotonic())
        else:raise ValueError('operation has no supported follow policy')
        stop_check(end,cancel,self.engine.closing);return out

VERIFY_EXIT={'valid':0,'invalid':1,'inconclusive':3}
UNREAD=object()

def wire_hash(obj=UNREAD):
    """Identity of the actual canonical JSON supplied, not a claimed hash.
    No identity for unread/noncanonical/unrepresentable data.
    """
    if obj is UNREAD:return None
    try:
        # Same canonicalization and size limit as the protected gateway.
        return digest(base.copy_wire(obj))
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError,MemoryError):return None

def identified(out,request=UNREAD,record=UNREAD):
    return {**out,'request_hash':wire_hash(request),'record_hash':wire_hash(record)}

def maybe_read(path,request=False):
    if path is None:return UNREAD
    try:return base.read(path,request=request)
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError,OSError,RuntimeError,MemoryError):return UNREAD


def verification_result(status,reason,timeout,start=None):
    try:timeout_s=timeout if type(timeout) in (int,float) and math.isfinite(timeout) else None
    except (ValueError,TypeError,OverflowError):timeout_s=None
    return {'version':VERSION,'status':status,'reason':str(reason)[:240],
            'timeout_s':timeout_s,
            'elapsed_s':round(time.monotonic()-start,6) if start is not None else None}

def inventory():
    return {'version':VERSION,'protected':PROTECTED,'follow':[list(v) for v in sorted(FOLLOW_OPS)],
            'legacy':'explicit --legacy; 29 historical stable operations plus RC3 research/certificate operations; M01 linear/linear_batch blocked, use protected routes',
            'historical_unsafe_replay':'replay_unsafe_m01.py --acknowledge-unsafe-history; historical only, certified=false, exit 4; not a protected route',
            'migrate_m01':'historical linear/linear_batch, explicit missing-witness regeneration; ordinary verify never generates',
            'record_versions':'route-specific frozen record versions; new shared-bias certificates use '+VERSION,
            'observation_budget':{'operation':OP,'characters':4096,'integer_or_reduced_fraction_component_bits':12288,'model_characters':256,'model_integer_bits':768},
            'anytime':{'operation':OP,'opt_in':True,'checkpoint':'fixed feasible, not optimal; verify-detailed only; may follow fixed plan','lazy_coverage':'optional exact demand-driven search'},
            'verify_detailed':{'identity':['request_hash','record_hash'],'protected':PROTECTED,'legacy':'inconclusive; legacy may replay research and conflates failure with rejection','exit_codes':VERIFY_EXIT}}

def prepared(raw):
    q=base.prepare_request(raw)
    need(type(q) is dict and set(q)=={'module','operation','problem'} and type(q['module']) is str and type(q['operation']) is str and type(q['problem']) is dict,'request schema')
    return base.copy_wire(q)

def interface_error(q,exc):
    try:h=None if q is None else digest(q)
    except (ValueError,TypeError,RecursionError,UnicodeError):h=None
    return {'version':VERSION,'request_hash':h,'status':'abstain','result':{'reason':str(exc)[:240]}}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('request',nargs='?')
    group=a.add_mutually_exclusive_group()
    group.add_argument('--verify');group.add_argument('--verify-detailed',metavar='RECORD');group.add_argument('--migrate-m01',metavar='LEGACY_RECORD');group.add_argument('--follow',nargs=2,metavar=('RECORD','HISTORY'))
    a.add_argument('--list',action='store_true');a.add_argument('--serve',action='store_true');a.add_argument('--legacy',action='store_true')
    a.add_argument('--anytime',action='store_true');a.add_argument('--lazy-coverage',action='store_true');a.add_argument('--mode',choices=('isolated','persistent'),default='isolated');a.add_argument('--timeout',default='60');x=a.parse_args()
    # Validate the complete action before any inventory, worker or legacy call.
    if (x.anytime or x.lazy_coverage) and (x.list or x.legacy or any(v is not None for v in (x.verify,x.verify_detailed,x.migrate_m01,x.follow))):a.error('--anytime/--lazy-coverage only for protected solve requests')
    has_action=any(v is not None for v in (x.request,x.verify,x.verify_detailed,x.migrate_m01,x.follow))
    if x.list and (has_action or x.serve):a.error('--list cannot be combined with a request, --verify, --verify-detailed, --migrate-m01, --follow or --serve')
    if x.serve and has_action:a.error('--serve does not accept paths or one-shot actions')
    if x.legacy and (x.serve or x.follow is not None or x.migrate_m01 is not None):a.error('--legacy is explicit one-shot only')
    try:decimal_timeout=Decimal(x.timeout)
    except (InvalidOperation,ValueError):a.error('--timeout must be a finite positive number')
    if not decimal_timeout.is_finite() or decimal_timeout<=0:a.error('--timeout must be a finite positive number')
    if x.legacy:
        if decimal_timeout!=decimal_timeout.to_integral_value():a.error('--legacy requires a positive integer timeout in seconds (no rounding)')
        # Keep the prior finite floating-point representability boundary,
        # but convert the validated decimal directly to an integer, not a float.
        if decimal_timeout.adjusted()>308 or not math.isfinite(float(decimal_timeout)):
            a.error('--legacy timeout outside supported finite numeric range')
        x.timeout=int(decimal_timeout)
        if x.verify_detailed is not None:
            # RC2 research verification can rerun its producer. No silent
            # delegation or interpretation of its lossy boolean as invalid.
            out=verification_result('inconclusive','legacy detailed verification unavailable: ambiguous boolean and possible research replay; no verifier invoked',x.timeout)
            out=identified(out,maybe_read(x.request,True),maybe_read(x.verify_detailed))
            base.print_wire(out);return VERIFY_EXIT[out['status']]
        # Gate the two known unsound legacy affine operations before launch.
        try:return legacy_boundary.ordinary(base.DEFAULT_RC3,x.request,x.verify,x.timeout,x.list)
        except (ValueError,TypeError,KeyError,AttributeError,OSError,RecursionError,subprocess.SubprocessError) as e:a.error(str(e))
    if decimal_timeout>60:a.error('protected timeout must be in (0,60] seconds')
    x.timeout=float(decimal_timeout)
    if not math.isfinite(x.timeout) or x.timeout<=0:a.error('protected timeout is not representable as a positive finite number')
    if x.list:base.print_wire(inventory());return 0
    q=None
    # Distinguish invalid JSON from unreadable files and runtime failures.
    if x.verify_detailed is not None or x.migrate_m01 is not None:
        start=time.monotonic();raw=UNREAD;rec=UNREAD;errors=[]
        # Read both independently; if one fails, retain the identity of the other.
        invalid_errors=(ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError)
        unavailable_errors=(OSError,RuntimeError,MemoryError)
        try:
            raw=base.read(x.request,request=True);q=prepared(raw)
        except invalid_errors as e:errors.append(('invalid','request contract: '+str(e)))
        except unavailable_errors as e:errors.append(('inconclusive','cannot read request: '+str(e)))
        try:rec=base.read(x.verify_detailed if x.migrate_m01 is None else x.migrate_m01)
        except invalid_errors as e:errors.append(('invalid','record contract: '+str(e)))
        except unavailable_errors as e:errors.append(('inconclusive','cannot read record: '+str(e)))
        if errors:
            status='invalid' if any(z[0]=='invalid' for z in errors) else 'inconclusive'
            out=verification_result(status,'; '.join(z[1] for z in errors),x.timeout,start)
        else:
            try:
                with Gateway(mode=x.mode) as g:out=g.verify_detailed(q,rec,x.timeout) if x.migrate_m01 is None else g.migrate_m01(q,rec,x.timeout)
            except Exception as e:
                out=verification_result('inconclusive','verification unavailable: '+str(e),x.timeout,start)
        if x.verify_detailed is not None and ('request_hash' not in out or 'record_hash' not in out):out=identified(out,raw,rec)
        base.print_wire(out);return VERIFY_EXIT[out['status']]
    try:
        with Gateway(mode=x.mode) as g:
            if x.serve:
                while True:
                    line=sys.stdin.buffer.readline(MAX_REQUEST+1)
                    if not line:return 0
                    if len(line)>MAX_REQUEST or not line.endswith(b'\n'):return 2
                    e=None;q=None;raw=UNREAD;rec=UNREAD
                    try:
                        e=base.input_loads(line)
                        if type(e) is dict:
                            rec=e.get('record',UNREAD)
                            if 'request' in e:raw=base.prepare_request(e['request'])
                        need(type(e) is dict and set(e) in ({'request'},{'request','record'},{'request','record','history'},{'request','record','detailed'}),'envelope')
                        q=prepared(raw)
                        if 'detailed' in e:
                            need(e['detailed'] is True,'detailed must be true')
                            out=g.verify_detailed(q,e['record'],x.timeout)
                        elif 'history' in e:out=g.follow(q,e['record'],e['history'],x.timeout)
                        elif 'record' in e:out=g.verify_record(q,e['record'],x.timeout)
                        else:out=g.run_anytime(q,x.timeout,lazy=x.lazy_coverage) if x.anytime else g.run(q,x.timeout,lazy=x.lazy_coverage)
                    except ERRORS as exc:
                        if type(e) is dict and e.get('detailed') is True:
                            out=identified(verification_result('invalid','input contract: '+str(exc),x.timeout),raw,rec)
                        else:out=False if type(e) is dict and 'record' in e and 'history' not in e else interface_error(q,exc)
                    base.print_wire(out)
            else:
                q=prepared(base.read(x.request,request=True))
                if x.follow:out=g.follow(q,base.read(x.follow[0]),base.read(x.follow[1]),x.timeout)
                elif x.verify:out=g.verify_record(q,base.read(x.verify),x.timeout)
                else:out=g.run_anytime(q,x.timeout,lazy=x.lazy_coverage) if x.anytime else g.run(q,x.timeout,lazy=x.lazy_coverage)
                base.print_wire(out)
                if x.anytime:return {'certificate_checked':0,'feasible_checked':5,'inconclusive':3}[out['status']]
                return int(x.verify is not None and not out or x.follow is not None and out.get('status')=='abstain')
    except ERRORS as e:
        base.print_wire(False if x.verify else interface_error(q,e));return 1
if __name__=='__main__':raise SystemExit(main())
