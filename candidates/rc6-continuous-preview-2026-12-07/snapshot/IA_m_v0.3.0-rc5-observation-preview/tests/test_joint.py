"""Independent history-based reference: LP vertices + direct phase worlds.
No observation.Model, joint solver, masks, or Bellman certificate reused in oracle.
"""
from pathlib import Path
import sys,json,random,itertools,copy,math
from functools import lru_cache
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));import iam_observation as new
sys.path.insert(0,str(ROOT/'IA_m_v0.3.0-rc5-m09-preview/tests'))
from test_m09 import oracle as lp
from joint import produce,check
from phase import check as phase_check
from contract import canonical

def reference(q):
    p=q['problem'];ms=p['moments'];pm=p['phase_model'];ps=[];s=dict(p['setups']);tol=F(p['tolerance'])
    if pm is not None:
        T=pm['T'];B=p['phase_bins'];half=F(T,2*B)
        def arc(u,v,c,r,x):
            d=(x[v]-x[u]-c)%T;return d<=r or T-d<=r
        worlds=[(0,*a) for a in itertools.product(range(T),repeat=len(pm['nodes'])-1) if all(arc(u,v,0,D,(0,*a)) for u,v,D in pm['drift'])]
        for probe in pm['probes']:
            levels=[]
            for L in probe['levels']:levels.append((L['cost'],B,('phase',probe,L['radius'])))
            ps.append((probe['setup'],levels))
    for probe in p['moment_probes']:
        levels=[]
        for L in probe['levels']:levels.append((L['cost'],len(L['edges'])-1,('moment',probe['coordinate']-1,F(L['radius']),tuple(map(F,L['edges'])))))
        ps.append((probe['setup'],levels))
    @lru_cache(None)
    def moment(i,bb):
        return lp(list(map(F,ms[i]['support'])),bb)
    @lru_cache(None)
    def bounds(hist):
        ans=[]
        for h,m in enumerate(ms):
            bb=[list(map(F,m[f'm{j}'])) for j in (1,2)];phase=[]
            for i,k,b in hist:
                dat=ps[i][1][k-1][2]
                if dat[0]=='moment':
                    _,j,r,edges=dat;bb[j]=[max(bb[j][0],edges[b]-r),min(bb[j][1],edges[b+1]+r)]
                else:
                    _,probe,r=dat;phase.append((probe['u'],probe['v'],(2*b+1)*half-probe['phase'][h],r+half))
            if any(lo>hi for lo,hi in bb):continue
            if phase and not any(all(arc(u,v,c,r,x) for u,v,c,r in phase) for x in worlds):continue
            v=moment(h,tuple(map(tuple,bb)))
            if v is not None:ans.append(v)
        return None if not ans else (min(x[0] for x in ans),max(x[1] for x in ans))
    def success(h):
        a=bounds(h);return a is None or a[1]-a[0]<=tol
    def add(h,i,k,b):return tuple(sorted(h+((i,k,b),)))
    @lru_cache(None)
    def v(h):
        if success(h):return 0
        used={i for i,k,b in h};active={g for i in used for g in ps[i][0]};vs=[]
        for i,(groups,levels) in enumerate(ps):
            if i in used:continue
            for k,(price,nb,_) in enumerate(levels,1):
                children=[v(add(h,i,k,b)) for b in range(nb)];cost=price+sum(s[g] for g in groups if g not in active)
                if None not in children:vs.append(cost+max(children))
        return min(vs) if vs else None
    @lru_cache(None)
    def fixed(h,actions):
        if success(h):return True
        if not actions:return False
        i,k=actions[0];return all(fixed(add(h,i,k,b),actions[1:]) for b in range(ps[i][1][k-1][1]))
    best=None
    for plan in itertools.product(*(range(len(x[1])+1) for x in ps)):
        actions=tuple((i,k) for i,k in enumerate(plan) if k);c=sum(ps[i][1][k-1][0] for i,k in actions)+sum(s[g] for g in {g for i,k in actions for g in ps[i][0]})
        if (best is None or c<best) and fixed((),actions):best=c
    b=bounds(());return b,None if b is None else v(()),None if b is None else best

def request(mom,probes=(),phase=None,bins=None,tol='0',setups=()):
    return {'module':'m09','operation':'moment_probe_plan','problem':{'phase_model':phase,'phase_bins':bins,'moments':mom,'moment_probes':list(probes),'tolerance':tol,'setups':list(setups)}}
def prob(x,a,b):return {'support':x,'m1':a,'m2':b}
def mp(name,j,edges,r=0,c=1,setup=()):return {'name':name,'coordinate':j,'setup':list(setup),'levels':[{'edges':edges,'radius':r,'cost':c}]}
def pp(name,ph,u=0,v=0,r=0,c=1,setup=()):return {'name':name,'u':u,'v':v,'phase':ph,'levels':[{'cost':c,'radius':r}],'setup':list(setup)}
def pm(h,p,n=1,d=(),s=(),T=12):return {'T':T,'nodes':[str(x) for x in range(n)],'hypotheses':[str(x) for x in range(h)],'probes':p,'drift':list(d),'setups':list(s)}
def singleton(t):return prob([t],[t,t],[t*t,t*t])
def expected(c):return (None if c['range'] is None else tuple(map(F,c['range'])),c['adaptive_cost'],None if c['fixed'] is None else c['fixed'].get('cost'))

def directed():
    phase=pm(4,[pp('A',[0,0,6,6]),pp('B',[0,6,0,0]),pp('C',[0,0,0,6])])
    m1=prob([0,2],[0,1],[0,2]);m2=prob([-1,1],[0,1],[1,1]);a=pp('A',[0,6]);mean=mp('mean',1,[0,'1/2',1]);sq=mp('square',2,[0,'1/4','1/2','3/4',1,'5/4','3/2','7/4',2]);p=pm(2,[a]);
    bridge=pm(2,[pp('shared',[0,0],v=1),pp('contrast',[0,6],v=1),pp('direct',[0,6],c=3)],n=2)
    out=[('joint',json.loads((ROOT/'examples/joint.json').read_text()),(2,2)),('joint_adaptive',request([m1,m2],[mean,sq],p,6,'1/2'),(2,3)),('property_not_identity',request([singleton(t) for t in (0,0,1,1)],phase=phase,bins=6),(1,1)),('adaptive_four',request([singleton(t) for t in (0,1,1,0)],phase=phase,bins=6),(2,3)),('bridge',request([singleton(0),singleton(1)],phase=bridge,bins=6),(2,2)),('incompatible',request([prob([0],[1,1],[0,0])]),(None,None)),('no_plan',request([prob([0,1],[0,1],[0,1])]),(None,None)),('already',request([singleton(2),singleton(2)]),(0,0)),('closed_boundary',request([prob([0,1],[0,1],[0,1])],[mp('mean',1,[0,'1/2',1])],tol='1/2'),(1,1)),('shared_setup',request([m1,m2],[mp('mean',1,[0,'1/2',1],setup=['rig']),mp('square',2,[0,'1/4','1/2','3/4',1,'5/4','3/2','7/4',2],setup=['rig'])],pm(2,[pp('A',[0,6],setup=['rig'])],s=[['rig',3]]),6,'1/2',setups=[['rig',3]]),(5,6))]
    return out

def random_cases():
    r=random.Random(301209)
    for i in range(72):
        h=r.choice([1,2,3]);mom=[]
        for j in range(h):
            X=sorted(r.sample(range(-2,4),r.randint(1,4)));l,u=sorted(r.sample(range(-2,5),2));a,b=sorted(r.sample(range(0,11),2));mom.append(prob(X,[l,u],[a,b]))
        setup=[['rig',r.randint(0,2)]];probes=[];phase=None;bins=None
        if h>1 and i%3!=0:
            n=r.choice([1,2]);phase=pm(h,[pp('P'+str(k),[r.randrange(12) for _ in range(h)],r.randrange(n),r.randrange(n),r.randrange(2),r.randint(1,3),['rig'] if k==0 else []) for k in range(r.randint(1,2))],n=n,d=[[0,1,r.randint(0,3)]] if n==2 and i%2 else [],s=setup);bins=3
        for k in range(1 if i%2 else 2):
            j=r.choice([1,2]);l=min(m['m'+str(j)][0] for m in mom);u=max(m['m'+str(j)][1] for m in mom);rad=F(r.randrange(2),2);mid=F(l+u,2)
            probes.append(mp('M'+str(k),j,[str(F(l)-rad),str(mid),str(F(u)+rad)],str(rad),r.randint(1,4),['rig'] if k==0 else []))
            if i%9==0:probes[-1]['levels'].append({'cost':3,'radius':0,'edges':[str(l),str(mid),str(u)]})
        yield request(mom,probes,phase,bins,str(F(r.randrange(12),2)),setup)

def main():
    results=[];muts=0;bad_inputs=0;phase_rows=[];random_ok=0;random_status={}
    with new.Gateway(mode='persistent') as g:
        for name,q,want in directed():
            wantref=reference(q);r=g.run(q,45);assert r['status']=='certificate_checked',(name,r);c=r['result']['certificate'];assert expected(c)==wantref and expected(c)[1:]==want,(name,expected(c),wantref,want)
            assert g.verify_record(q,r,45)
            results.append({'name':name,'range':c['range'],'adaptive':c['adaptive_cost'],'fixed':None if c['fixed'] is None else c['fixed'].get('cost'),'status':c['status'],'nodes':len(c['nodes']),'proofs':len(c['moment_proofs'])})
            (ROOT/'examples'/f'{name}.json').write_text(json.dumps(q,indent=2)+'\n');(ROOT/'examples'/f'{name}.record.json').write_text(json.dumps(r,separators=(',',':'))+'\n')
            edits=[lambda z:z.__setitem__('root','0'*64),lambda z:z.__setitem__('status','wrong'),lambda z:z.__setitem__('adaptive_cost',-1),lambda z:z['nodes'][z['root']].__setitem__('range',['0','0']),lambda z:z['nodes'].__setitem__('x',{}),lambda z:z['moment_proofs'].__setitem__('x',{})]
            if c['moment_proofs']:
                def corrupt(z):
                    v=next(iter(z['moment_proofs'].values()))
                    if v['status']=='bounded':v['upper']['value']='99999999'
                    else:v['separator']=['0','0','0']
                edits.append(corrupt)
            if c['nodes'][c['root']]['children']:
                edits.append(lambda z:next(iter(z['nodes'][z['root']]['children'].values())).pop())
                edits.append(lambda z:z['nodes'][z['root']]['children'].pop(next(iter(z['nodes'][z['root']]['children']))))
            if c['fixed'] and c['fixed']['lower']:edits.append(lambda z:z['fixed']['lower'].pop())
            for f in edits:
                z=copy.deepcopy(r);f(z['result']['certificate']);assert not g.verify_record(q,z,45),(name,z);muts+=1
            z=copy.deepcopy(r);z['request_hash']='0'*64;assert not g.verify_record(q,z);muts+=1
            print(name,results[-1],flush=True)
        # Random requests compare exact LP vertex oracle and independent history recursion.
        for i,q in enumerate(random_cases()):
            wanted=reference(q);r=g.run(q,45);assert r['status']=='certificate_checked',(i,r);c=r['result']['certificate'];assert expected(c)==wanted,(i,q,expected(c),wanted);assert g.verify_record(q,r,45);random_ok+=1;random_status[c['status']]=random_status.get(c['status'],0)+1
            z=copy.deepcopy(r);z['result']['certificate']['nodes'][c['root']]['value']=False;assert not g.verify_record(q,z);muts+=1
        # All original 12 instances run through the new gateway, separate verification.
        d=ROOT/'sources/Homometria_selector_sondas';orig=json.loads((d/'resultados.json').read_text())['examples']
        for f in sorted((d/'instancias').glob('*.json')):
            p=json.loads(f.read_text());ad=p['mode']=='adaptive';q={'module':'m07','operation':'phase_probe_adaptive' if ad else 'phase_probe_fixed','problem':{'model':p['model'],**({'bins':p['bins']} if ad else {})}}
            r=g.run(q,45);assert r['status']=='certificate_checked',(f.name,r);assert g.verify_record(q,r,45);c=r['result']['certificate'];key=f.stem.removesuffix('_adaptativo');want=orig[key]['adaptive_cost'] if ad else orig[key]['cost'];assert c.get('cost')==want,(f.name,c.get('cost'),want)
            phase_rows.append({'name':f.stem,'status':c['status'],'cost':c.get('cost')});z=copy.deepcopy(r);z['result']['certificate']['status']='wrong';assert not g.verify_record(q,z);muts+=1
        for edit in (lambda q:q['problem']['moment_probes'][0]['levels'][0].__setitem__('edges',[0,1]),lambda q:q['problem']['phase_model']['drift'].append([0,0,0]),lambda q:q['problem'].__setitem__('tolerance',False),lambda q:q['problem']['phase_model']['probes'][0]['levels'][0].__setitem__('radius',1.0),lambda q:q['problem']['phase_model']['probes'][0].__setitem__('extra',1)):
            q=directed()[0][1];edit(q);assert g.run(q)['status']=='abstain';bad_inputs+=1
    out={'directed':results,'independent_random':random_ok,'random_status':random_status,'mutations_rejected':muts,'invalid_requests_abstained':bad_inputs,'phase_gateway':phase_rows}
    print(json.dumps(out,indent=2));(ROOT/'tests/joint_results.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
