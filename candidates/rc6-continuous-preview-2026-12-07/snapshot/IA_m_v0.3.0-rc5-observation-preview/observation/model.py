"""Finite observation menu + conditional moment polytopes. Exact arithmetic.
Shared contract/transition logic, no search. Phase masks use original Game.
"""
from fractions import Fraction as F
from itertools import product
from hashlib import sha256
from contract import canonical
from schema import rat,parse
from selector import from_dict,dist,contains,plans
from adaptive import Game

MAX_STATES=2400
MAX_PROOFS=1200
MAX_PLANS=4096

def need(ok,msg='invalid observation contract'):
    if not ok:raise ValueError(msg)
def obj(x,keys):need(type(x) is dict and set(x)==set(keys.split()))
def integer(x,lo,hi):need(type(x) is int and lo<=x<=hi);return x
def seq(x,lo,hi):need(type(x) is list and lo<=len(x)<=hi);return x
def name(x):need(type(x) is str and 0<len(x)<=100);return x
def band(x):
    seq(x,2,2);a,b=map(rat,x);need(a<=b);return a,b

def phase_model(d):
    # Reject ignored fields and ambiguous types before original model parsing.
    obj(d,'T nodes hypotheses probes drift setups')
    integer(d['T'],2,1000000);seq(d['nodes'],1,8);seq(d['hypotheses'],2,16)
    for x in d['nodes']+d['hypotheses']:name(x)
    seq(d['setups'],0,12)
    for x in d['setups']:seq(x,2,2);name(x[0]);integer(x[1],0,10**9)
    seq(d['drift'],0,7)
    for x in d['drift']:seq(x,3,3);integer(x[0],0,7);integer(x[1],0,7);integer(x[2],0,10**9)
    seq(d['probes'],0,8)
    for p in d['probes']:
        obj(p,'name u v phase levels setup');name(p['name']);integer(p['u'],0,7);integer(p['v'],0,7)
        seq(p['phase'],len(d['hypotheses']),len(d['hypotheses']))
        for x in p['phase']:integer(x,-10**12,10**12)
        seq(p['setup'],0,12)
        for x in p['setup']:name(x)
        for l in seq(p['levels'],1,4):obj(l,'cost radius');integer(l['cost'],1,10**9);integer(l['radius'],0,10**9)
    M=from_dict(d);need(__import__('math').prod(len(p.levels)+1 for p in M.probes)<=MAX_PLANS,'plan menu limit');return M

def state_id(s):
    mask,used,B=s
    return sha256(canonical([hex(mask),used,[[None if x is None else str(x) for x in b] for b in B]])).hexdigest()

def intersect(a,b):
    l=max(x for x in (a[0],b[0]) if x is not None) if a[0] is not None or b[0] is not None else None
    u=min(x for x in (a[1],b[1]) if x is not None) if a[1] is not None or b[1] is not None else None
    return None if l is not None and u is not None and l>u else (l,u)

class Model:
    def __init__(self,q):
        obj(q,'module operation problem');need(q['module']=='m09' and q['operation']=='moment_probe_plan');p=q['problem'];obj(p,'phase_model phase_bins moments moment_probes tolerance setups')
        self.tol=rat(p['tolerance']);need(self.tol>=0)
        ms=seq(p['moments'],1,16);self.mom=[]
        for m in ms:
            obj(m,'support m1 m2');X,B=parse({'module':'m09','operation':'third_moment_bands','problem':m});need(len(X)<=128,'joint support limit');self.mom.append((X,B))
        self.setups={}
        for x in seq(p['setups'],0,12):
            seq(x,2,2);s=name(x[0]);need(s not in self.setups);self.setups[s]=integer(x[1],0,10**9)
        self.probes=[];self.phase=None
        if p['phase_model'] is not None:
            M=phase_model(p['phase_model']);need(len(M.hypotheses)==len(ms));need(dict(M.setups)==self.setups,'shared setup mismatch');bins=integer(p['phase_bins'],2,24)
            self.phase=Game(M,bins,world_limit=10000,state_limit=MAX_STATES)
            self.hmask=self.phase.hmask;self.all=self.phase.all
            for i,probe in enumerate(M.probes):self.probes.append((probe.name,probe.setup,tuple((l.cost,'phase',self.phase.masks[i,k]) for k,l in enumerate(probe.levels,1))))
        else:
            need(p['phase_bins'] is None);self.hmask=[1<<i for i in range(len(ms))];self.all=(1<<len(ms))-1
        for m in seq(p['moment_probes'],0,8):
            obj(m,'name coordinate setup levels');s=name(m['name']);coord=integer(m['coordinate'],1,2)-1;setup=seq(m['setup'],0,12);need(len(set(setup))==len(setup) and all(t in self.setups for t in setup));levels=[]
            for L in seq(m['levels'],1,4):
                obj(L,'cost radius edges');c=integer(L['cost'],1,10**9);r=rat(L['radius']);need(r>=0);edges=tuple(map(rat,seq(L['edges'],2,25)));need(all(a<b for a,b in zip(edges,edges[1:])))
                # Conservative coverage of every possible noisy reading in declared bands.
                need(edges[0]<=min(B[coord][0] for X,B in self.mom)-r and edges[-1]>=max(B[coord][1] for X,B in self.mom)+r,'bins do not cover declared noisy moments')
                levels.append((c,'moment',(coord,tuple((a-r,b+r) for a,b in zip(edges,edges[1:])))))
            self.probes.append((s,tuple(setup),tuple(levels)))
        need(len(self.probes)<=8 and len({x[0] for x in self.probes})==len(self.probes));need(__import__('math').prod(1+len(x[2]) for x in self.probes)<=MAX_PLANS,'plan menu limit')
        self.root=(self.all,0,((None,None),(None,None)))
    def actions(self,s):return [(i,k) for i,p in enumerate(self.probes) if not s[1]>>i&1 for k in range(1,len(p[2])+1)]
    def cost(self,s,a):
        i,k=a;active={x for j,p in enumerate(self.probes) if s[1]>>j&1 for x in p[1]};p=self.probes[i];return p[2][k-1][0]+sum(self.setups[x] for x in p[1] if x not in active)
    def plan_cost(self,plan):
        active=set();total=0
        for i,k in enumerate(plan):
            if k:
                p=self.probes[i];total+=p[2][k-1][0];active.update(p[1])
        return total+sum(self.setups[x] for x in active)
    def plans(self):return sorted((self.plan_cost(p),p) for p in product(*(range(1+len(x[2])) for x in self.probes)))
    def subproblems(self,s):
        mask,used,B=s
        for h,(X,R) in enumerate(self.mom):
            if not (mask & self.hmask[h]):continue
            b=[intersect(a,r) for a,r in zip(B,R)]
            if None in b:continue
            q={'module':'m09','operation':'third_moment_bands','problem':{'support':list(map(str,X)),'m1':list(map(str,b[0])),'m2':list(map(str,b[1]))}}
            yield q
    def children(self,s,a):
        mask,used,B=s;i,k=a;_,kind,data=self.probes[i][2][k-1];used|=1<<i
        if kind=='phase':
            return [(b,(mask&m,used,B)) for b,m in enumerate(data) if mask&m]
        j,bands=data;out=[]
        for b,R in enumerate(bands):
            z=intersect(B[j],R)
            if z is not None:
                new=list(B);new[j]=z;out.append((b,(mask,used,tuple(new))))
        return out
    def terminal(self,r):return r is None or r[1]-r[0]<=self.tol
    def range_from(self,certs):
        bounds=[(F(c['lower']['value']),F(c['upper']['value'])) for c in certs if c['status']=='bounded']
        return (min(r[0] for r in bounds),max(r[1] for r in bounds)) if bounds else None
