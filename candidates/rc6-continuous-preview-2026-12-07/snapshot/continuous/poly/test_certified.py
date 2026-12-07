from fractions import Fraction as F
from itertools import combinations
from random import Random
from copy import deepcopy
from pathlib import Path
import json
from certify import parse,problem,verify,cost,all_plans,canonical
from produce import solve,produce

ROOT=Path(__file__).parent

def w(v):return [str(x) for x in v]
def example(eta):
    return {'target':[0,1,8],'prior':[], 'error':{'lower':['-1/10']*2,'upper':['1/10']*2,
       'constraints':[{'a':[1,-1],'bound':str(eta)},{'a':[-1,1],'bound':str(eta)}]},
       'probes':[{'a':[0,1,2],'error':[1,0],'cost':2},{'a':[0,1,4],'error':[0,1],'cost':3}], 'tolerance':'1/2'}

# Independent two-dimensional geometry: enumerate vertices in the original error
# plane, take the hull of pairwise differences, intersect with the ray of signal differences.
def vertices(rows):
    out=set()
    for (a,b,c),(d,e,f) in combinations(rows,2):
        det=a*e-b*d
        if not det:continue
        x=(c*e-b*f)/det;y=(a*f-c*d)/det
        if all(a*x+b*y<=c for a,b,c in rows):out.add((x,y))
    return sorted(out)
def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
def hull(points):
    p=sorted(set(points));lo=[];hi=[]
    for x in p:
        while len(lo)>=2 and cross(lo[-2],lo[-1],x)<=0:lo.pop()
        lo.append(x)
    for x in reversed(p):
        while len(hi)>=2 and cross(hi[-2],hi[-1],x)<=0:hi.pop()
        hi.append(x)
    return lo[:-1]+hi[:-1]
def geometry_width(q,S):
    l=list(map(F,q['error']['lower']));u=list(map(F,q['error']['upper']))
    rows=[(F(1),F(0),u[0]),(F(-1),F(0),-l[0]),(F(0),F(1),u[1]),(F(0),F(-1),-l[1])]
    rows += [(F(r['a'][0]),F(r['a'][1]),F(r['bound'])) for r in q['error']['constraints']]
    pts=vertices(rows);assert len(pts)>=3
    dmax=F(q['prior'][0]['hi'])-F(q['prior'][0]['lo']);a=[F(r['a'][1])-F(r['a'][0]) for r in q['probes']]
    if len(S)==1:
        i=S[0]
        if a[i]:dmax=min(dmax,(max(p[i] for p in pts)-min(p[i] for p in pts))/abs(a[i]))
    if len(S)==2:
        D=hull([(x-u,y-v) for x,y in pts for u,v in pts]);assert len(D)>=3
        # Signal difference a*d belongs to centrally symmetric D. Along each
        # oriented edge, cross(edge start,end,a*d)>=0.
        for U,V in zip(D,D[1:]+D[:1]):
            c=cross(U,V,(F(0),F(0)));s=cross(U,V,tuple(a))-c
            assert c>=0
            if s<0:dmax=min(dmax,c/(-s))
    return dmax*abs(F(q['target'][1])-F(q['target'][0]))

# Exact independent oracle for full 3-point simplex and standard box/shared models.
def hex_width(q,S,shared):
    rows=[(F(a),F(b),F(1)) for a,b in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1)]]
    def strip(v,r):
        a,b=F(v[1])-F(v[0]),F(v[2])-F(v[0]);rows.extend([(a,b,r),(-a,-b,r)])
    for i in S:strip(q['probes'][i]['a'],2*F(q['error']['upper'][i] if not shared else q['error']['upper'][0]))
    if shared and S:
        v=q['probes'][S[0]]['a']
        for i in S[1:]:strip([x-y for x,y in zip(q['probes'][i]['a'],v)],F(0))
    a,b=F(q['target'][1])-F(q['target'][0]),F(q['target'][2])-F(q['target'][0]);return max(a*x+b*y for x,y in vertices(rows))

front=[]
for i in range(41):
    eta=F(i,200);q=example(eta);p=parse(q);w0=solve(problem(p,(0,1)))[0]
    assert w0==F(1,5)+4*eta,(eta,w0)
    c=produce(q);assert verify(q,c);assert c['status']==('optimal' if eta<=F(3,40) else 'infeasible'),(eta,c)
    if c['status']=='optimal':assert c['cost']==5 and c['width']==str(w0)
    front.append({'eta':str(eta),'width':str(w0),'status':c['status']})
print('41 exact frontier cases; threshold 3/40 inclusive.',flush=True)

rng=Random(71209);checks=plans=mutations=0
for _ in range(100):
    l=F(rng.randrange(0,4),5);u=F(rng.randrange(int(l*5)+1,6),5)
    q={'target':[rng.randrange(-5,6),rng.randrange(-5,6)],'prior':[{'a':[0,1],'lo':str(l),'hi':str(u)}],
      'error':{'lower':['-1/2','-1/3'],'upper':['1/3','1/2'],
       'constraints':[{'a':[1,1],'bound':str(F(rng.randrange(1,7),10))},{'a':[-1,1],'bound':str(F(rng.randrange(1,7),10))}]},
      'probes':[{'a':[rng.randrange(-3,4),rng.randrange(-3,4)],'error':[int(i==j) for j in range(2)],'cost':rng.randrange(1,5)} for i in range(2)],'tolerance':str(F(rng.randrange(0,16),10))}
    p=parse(q);valid=[]
    for S in all_plans(p):
        exact=geometry_width(q,S);r=solve(problem(p,S));assert r is not None and r[0]==exact,(q,S,r,exact)
        checks+=1
        if exact<=p[6]:valid.append((cost(p,S),S,exact))
    cert=produce(q);assert verify(q,cert);plans+=1
    if valid:
        c,s,v=min(valid,key=lambda a:(a[0],a[1]));assert cert['status']=='optimal' and (cert['cost'],tuple(cert['selected']),F(cert['width']))==(c,s,v)
        for change in ('primal','dual','cost','width','request_hash'):
            bad=deepcopy(cert)
            if change=='primal':bad[change][0]=str(F(bad[change][0])+1)
            elif change=='dual':bad[change][0]='-1'
            elif change=='cost':bad[change]+=1
            elif change=='width':bad[change]=str(F(bad[change])+1)
            else:bad[change]='0'*64
            assert not verify(q,bad),change;mutations+=1
        if cert['cheaper']:
            bad=deepcopy(cert);bad['cheaper'].pop();assert not verify(q,bad);mutations+=1
            bad=deepcopy(cert);bad['cheaper'][0]['collision'][0]=0.0;assert not verify(q,bad);mutations+=1
    else:
        assert cert['status']=='infeasible'
        bad=deepcopy(cert);bad['collision'][0]=str(F(bad['collision'][0])+1);assert not verify(q,bad);mutations+=1
print(f'{checks} independent geometric width comparisons; {plans} plan optima or impossibilities; {mutations} invalid certificates rejected.',flush=True)

# Direct recheck of source-like three-point cases in the generalized model.
hexchecks=0
for _ in range(250):
    M=[[rng.randrange(-5,6) for _ in range(3)] for i in range(3)];H=[rng.randrange(-5,6) for _ in range(3)]
    eps=F(rng.randrange(0,5),10);S=tuple(i for i in range(3) if rng.getrandbits(1))
    for shared in (False,True):
        k=1 if shared else 3
        q={'target':H,'prior':[],'error':{'lower':[str(-eps)]*k,'upper':[str(eps)]*k,'constraints':[]},'probes':[
           {'a':M[i],'error':[1] if shared else [int(i==j) for j in range(k)],'cost':1} for i in range(3)],'tolerance':0}
        p=parse(q);r=solve(problem(p,S));ref=hex_width(q,S,shared);assert r is not None and r[0]==ref,(q,S,r,ref);hexchecks+=1
print(f'{hexchecks} additional exact 3-point hexagon comparisons.',flush=True)

# Five-probe plans: independent enumeration of the whole menu with the
# geometric reference, not the LP producer or its cheaper-plan filter.
large_menus=large_candidates=full_cheaper=compressed_cheaper=0
for _ in range(30):
    m=5;eps=[F(rng.randrange(0,5),10) for i in range(m)]
    q={'target':[rng.randrange(-5,6) for i in range(3)],'prior':[],
       'error':{'lower':w([-e for e in eps]),'upper':w(eps),'constraints':[]},
       'probes':[{'a':[rng.randrange(-5,6) for j in range(3)],'error':[int(i==j) for j in range(m)],'cost':rng.randrange(1,5)} for i in range(m)],
       'tolerance':str(F(rng.randrange(0,31),10))}
    p=parse(q);refs=[]
    for S in all_plans(p):
        width=hex_width(q,S,False);large_candidates+=1
        if width<=p[6]:refs.append((cost(p,S),S,width))
    cert=produce(q);assert verify(q,cert);large_menus+=1
    if refs:
        c,s,v=min(refs,key=lambda a:(a[0],a[1]));assert cert['status']=='optimal' and (cert['cost'],tuple(cert['selected']),F(cert['width']))==(c,s,v)
        full_cheaper+=sum(cost(p,t)<c for t in all_plans(p));compressed_cheaper+=len(cert['cheaper'])
        if cert['cheaper']:
            bad=deepcopy(cert);bad['cheaper'].pop();assert not verify(q,bad);mutations+=1
    else:assert cert['status']=='infeasible'
print(f'{large_menus} five-probe menu optima; {large_candidates} enumerated reference plans; {full_cheaper} cheaper subsets reduced to {compressed_cheaper} maximal witnesses.',flush=True)

# Edge cases and no unsupported impossibility from an empty prior.
q=example(F(0)); q['prior']=[{'a':[0,1,2],'lo':3,'hi':4}];assert produce(q)['status']=='abstain'
q=example(F(0));q['error']['constraints'].append({'a':[0,0],'bound':-1});assert produce(q)['status']=='abstain'
q=example(F(0));c=produce(q);assert verify(q,c)
bad=deepcopy(q);bad['tolerance']=0.5;assert not verify(bad,c)
bad=deepcopy(q);bad['probes'][0]['a']=[0,1];assert not verify(bad,c)
bad=deepcopy(c);bad['primal'][0]=float(F(bad['primal'][0]));assert not verify(q,bad)
q={'target':[7],'prior':[],'error':{'lower':[],'upper':[],'constraints':[]},'probes':[],'tolerance':0};c=produce(q);assert verify(q,c) and c['cost']==0 and c['width']=='0'
print('6 edge controls passed (including empty priors, exact zero-probe plan and malformed inputs).',flush=True)

out={'frontier':front,'geometry_width_comparisons':checks,'geometric_plan_comparisons':plans,'rejected_certificate_mutations':mutations,'hexagon_comparisons':hexchecks,'edge_controls':6,'five_probe_menu_comparisons':large_menus,'five_probe_reference_plans':large_candidates,'all_cheaper_subsets':full_cheaper,'maximal_cheaper_witnesses':compressed_cheaper}
(ROOT/'results.json').write_text(json.dumps(out,indent=2)+'\n')
for n,e in [('shared',F(0)),('threshold',F(3,40)),('above_threshold',F(2,25)),('independent',F(1,5))]:
    q=example(e);(ROOT/'examples').mkdir(exist_ok=True)
    (ROOT/'examples'/f'{n}.json').write_text(json.dumps(q,indent=2)+'\n');(ROOT/'examples'/f'{n}.certificate.json').write_text(json.dumps(produce(q),indent=2)+'\n')
