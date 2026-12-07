"""Exercise both new protected operations, stored RC5 certificates and legacy CLI.
Do not overwrite frozen records. Reference prior examples and results by exact files.
"""
from pathlib import Path
import sys,json,copy,subprocess,tempfile,os,concurrent.futures,hashlib
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));import iam_continuous as api
from follow_continuous import progress,follow_verified
B=ROOT/'IA_m_v0.3.0-rc5-observation-preview';P=B/'IA_m_v0.3.0-rc5-m09-preview';C=P/'IA_m_v0.3.0-rc4-experimental'/'IA_m_v0.3.0-rc3'/'core'
ENV={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
def load(p):return json.loads(Path(p).read_text())
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
def legacy(q,r=None):
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'q.json';write(f,q);args=[sys.executable,'-B',str(ROOT/'iam_continuous.py'),'--legacy',str(f),'--timeout','20']
        if r is not None:p=Path(d)/'r.json';write(p,r);args+=['--verify',str(p)]
        x=subprocess.run(args,env=ENV,capture_output=True,timeout=25);return json.loads(x.stdout)
def one(item):
    n,q=item
    try:
        r=legacy(q);assert r['status']=='verified',(n,r);assert legacy(q,r) is True,n
        bad=copy.deepcopy(r);bad['request_hash']='0'*64;assert legacy(q,bad) is False,n
        out={'example':n,'module':q['module'],'operation':q['operation'],'ok':True}
    except (AssertionError,subprocess.TimeoutExpired,ValueError) as e:out={'example':n,'module':q['module'],'operation':q['operation'],'ok':False,'reason':str(e)[:250]}
    print(json.dumps(out),flush=True);return out
def old_legacy():
    items=[(f.stem,load(f)) for f in sorted((C/'examples').glob('*.json'))];items.extend([('extra-reflection',{'module':'m01','operation':'reflection','problem':{'p':7,'exponent':2,'n':1}}),('extra-prime-hints',{'module':'m08','operation':'prime_with_hints','problem':{'n':'1009','factors':{'2':4,'3':2,'7':1}}})]);p={'p':19,'A':[],'b':[],'c':[0,1],'R':[[-1,0],[10,-1]],'cost':[1,1]};q={'module':'m01','operation':'scalable_plan','problem':p};r=legacy(q);assert r['status']=='verified';items.append(('extra-observe',{'module':'m01','operation':'observe_exact','problem':{'problem':p,'previous':r['result']['certificate'],'observations':[[1,9]]}}))
    with concurrent.futures.ThreadPoolExecutor(6) as ex:rows=list(ex.map(one,items))
    ops={(x['module'],x['operation']) for x in rows if x['ok']}
    sys.path.insert(0,str(C));import iam;want={(m,o) for m,v in iam.OPS.items() for o in v}
    return {'examples':len(items),'verified_examples':sum(x['ok'] for x in rows),'modules':len({m for m,o in ops}),'operations':len(ops),'operations_expected':len(want),'missing_operations':sorted(want-ops),'mutations_rejected':sum(x['ok'] for x in rows),'rows':rows}

def main():
    mode=sys.argv[1] if len(sys.argv)>1 else 'new'
    if mode=='legacy':out=old_legacy();print(json.dumps(out));write(ROOT/'audit/legacy_gateway.json',out);return
    stats={'new_examples':0,'new_mutations':0,'bad_requests':0,'follow_prefixes':0,'old_records':0,'old_fresh':0,'old_phase':0,'old_joint':0,'old_moment_source':0}
    with api.Gateway(mode='persistent') as g:
        if mode=='new':
            # Include all terminal statuses and coupling examples.
            q0=load(ROOT/'examples/affine_unit.json');p=q0['problem'];s=p['states'];e=p['radii'][0]
            for name,problem in [('coupled',{'states':[[[0,1],[0,1]]],'radii':[e],'costs':['7/3'],'tolerance':'1/10'}),('independent',{'states':[[[0,1],[0,0]],[[0,1],[1,1]]],'radii':[e],'costs':[1],'tolerance':'1/10'}),('zero',{'states':[[[0,1],[0,0]]],'radii':[e],'costs':[1],'tolerance':1}),('boundary',{'states':[[[0,1],[0,1]],[[0,0],[0,1]]],'radii':[0],'costs':[1],'tolerance':'999/1000'})]:
                write(ROOT/'examples'/f'affine_{name}.json',{'module':'m09','operation':'affine_probe_adaptive2','problem':problem})
            expected={'affine_weighted':'3','affine_unit':'2','affine_coupled':'7/3','affine_independent':None,'affine_zero':'0','affine_boundary':None,'poly_threshold':'optimal','poly_shared':'optimal','poly_above_threshold':'infeasible','poly_independent':'infeasible'}
            for f in sorted((ROOT/'examples').glob('*.json')):
                if f.name.endswith('.record.json'):continue
                req=load(f);rec=g.run(req,60);assert rec['status']=='certificate_checked',(f,rec);assert g.verify_record(req,rec,60)
                cert=rec['result']['certificate'];assert (cert['bound'] if f.stem.startswith('affine_') else cert['status'])==expected[f.stem]
                stats['new_examples']+=1;write(f.with_suffix('.record.json'),rec)
                bads=[];b=copy.deepcopy(rec);b['request_hash']='0'*64;bads.append(b)
                b=copy.deepcopy(rec);b['result']['certificate']['extra']=True;bads.append(b)
                b=copy.deepcopy(rec);b['version']='0.3.0-rc5-observation-preview';bads.append(b)
                if f.stem=='affine_weighted':
                    b=copy.deepcopy(rec);z=next(row for row in b['result']['certificate']['policy'] if row[2]==1);z[2]=2;bads.append(b)
                    b=copy.deepcopy(rec);b['result']['certificate']['lower'].pop();bads.append(b)
                    b=copy.deepcopy(rec);b['result']['certificate']['bound']='2';bads.append(b)
                if f.stem=='poly_threshold':
                    b=copy.deepcopy(rec);b['result']['certificate']['dual'][0]='-1';bads.append(b)
                    b=copy.deepcopy(rec);b['result']['certificate']['cheaper'].pop();bads.append(b)
                for b in bads:assert not g.verify_record(req,b,60);stats['new_mutations']+=1
            for value in (True,0.05,'0.05','1/0','NaN','1e-3','1'*100):
                q=copy.deepcopy(q0);q['problem']['radii'][0]=value;assert g.run(q)['status']=='abstain';stats['bad_requests']+=1
            for op in ('affine_weighted','affine_unit','affine_coupled','affine_zero','affine_independent','affine_boundary'):
                req=load(ROOT/'examples'/f'{op}.json');rec=load(ROOT/'examples'/f'{op}.record.json');c=rec['result']['certificate'];out=progress(req,rec,[]);stats['follow_prefixes']+=1
                if c['bound'] is None or c['bound']=='0':continue
                p=req['problem'];i=c['first'];
                for a,b,j in c['policy']:
                    y=(F(a)+F(b))/2;out=progress(req,rec,[[i,str(y)]]);stats['follow_prefixes']+=1
                    if j is not None:
                        # Make a feasible second reading from any compatible segment.
                        for state in p['states']:
                            aa,bb=map(F,state[i+1]);v=bb-aa;rad=F(p['radii'][i]);
                            if v:
                                l,u=sorted(((y-rad-aa)/v,(y+rad-aa)/v));l=max(F(0),l);u=min(F(1),u)
                            elif abs(y-aa)<=rad:l,u=F(0),F(1)
                            else:continue
                            if l<=u:
                                x,z=map(F,state[j+1]);z=x+(z-x)*(l+u)/2;break
                        else:raise AssertionError('no compatible state')
                        end=progress(req,rec,[[i,str(y)],[j,str(z)]]);assert end['status']=='bounded' and F(end['width'])<=F(p['tolerance']);stats['follow_prefixes']+=1
                out=progress(req,rec,[[i,'1000000']]);assert out['status']=='incompatible';stats['follow_prefixes']+=1
            # Fail closed on cancellation and too-short deadline; then reuse gateway.
            from threading import Event
            event=Event();event.set();assert g.run(q0,cancel=event)['status']=='abstain';assert g.run(q0,timeout=0.000001)['status']=='abstain';assert g.run(q0)['status']=='certificate_checked'
            stats['supervisor_controls']=3
        elif mode=='old':
            # Old records and fresh regeneration through the new gateway.
            for d in (B/'examples',P/'examples'):
                for f in sorted(d.glob('*.record.json')):
                    req=load(d/f.name.replace('.record.json','.json'));old=load(f);assert g.verify_record(req,old,60),f;stats['old_records']+=1
                    rec=g.run(req,60);assert rec['status']=='certificate_checked' and g.verify_record(req,rec,60),f;assert rec['result']['certificate']==old['result']['certificate'],f;stats['old_fresh']+=1
            oldq=load(P/'IA_m_v0.3.0-rc4-experimental'/'ejemplo_m09.json');m01={'module':'m01','operation':'linear','problem':{'A':[[1]],'b':[2],'c':[1],'value':2,'p':5}}
            for req in (oldq,m01):
                rec=g.run(req,60);assert rec['status']=='certificate_checked' and g.verify_record(req,rec,60);stats['old_fresh']+=1
            # Previous random bank and independently checked moment bank.
            sys.path.insert(0,str(B/'tests'));sys.path.insert(0,str(P/'tests'));import test_joint as joint;import test_m09 as moment
            for name,req,w in joint.directed():
                ref=joint.reference(req);rec=g.run(req,60);assert rec['status']=='certificate_checked' and g.verify_record(req,rec,60);assert joint.expected(rec['result']['certificate'])==ref;stats['old_joint']+=1
            for req in joint.random_cases():
                ref=joint.reference(req);rec=g.run(req,60);assert rec['status']=='certificate_checked' and g.verify_record(req,rec,60);assert joint.expected(rec['result']['certificate'])==ref;stats['old_joint']+=1
            d=B/'sources'/'Homometria_selector_sondas';orig=load(d/'resultados.json')['examples']
            for f in sorted((d/'instancias').glob('*.json')):
                p=load(f);ad=p['mode']=='adaptive';req={'module':'m07','operation':'phase_probe_adaptive' if ad else 'phase_probe_fixed','problem':{'model':p['model'],**({'bins':p['bins']} if ad else {})}};rec=g.run(req,60);assert rec['status']=='certificate_checked' and g.verify_record(req,rec,60);key=f.stem.removesuffix('_adaptativo');assert rec['result']['certificate'].get('cost')==orig[key]['adaptive_cost' if ad else 'cost'];stats['old_phase']+=1
            for req,want,_,kind in moment.stored():
                rec=g.run(req,60);assert rec['status']=='certificate_checked' and g.verify_record(req,rec,60);assert moment.endpoints(rec['result']['certificate'])==want;stats['old_moment_source']+=1
        else:raise ValueError(mode)
    print(json.dumps(stats,indent=2));write(ROOT/'audit'/f'gateway_{mode}.json',stats)
if __name__=='__main__':main()
