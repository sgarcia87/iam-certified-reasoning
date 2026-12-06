"""Finite robust adaptive observation, exact minimax cost. Python 3.10+ stdlib.
A faulty source may give arbitrary allowed outputs, independently across its slots.
Healthy sources together may make at most E transient errors. Unknown state and
fault set are retained as possibilities, never as a calibrated probability.
"""
from itertools import combinations
from functools import lru_cache

class LimitExceeded(RuntimeError): pass

class Planner:
    def __init__(self, problem, limit=120000):
        self.p=problem; self.y=tuple(problem['labels']); self.q=tuple(map(tuple,problem['queries']))
        self.s=tuple(problem['sources']); self.c=tuple(problem['costs']); self.a=tuple(map(tuple,problem['alphabets']))
        self.E=problem['errors']; self.F=problem['faults']; self.N=len(self.y); self.Q=len(self.q)
        if not (1<=self.N<=64 and 0<=self.Q<=16 and len(self.s)==len(self.c)==len(self.a)==self.Q): raise ValueError('size')
        if type(self.E)!=int or not 0<=self.E<=self.Q or type(self.F)!=int or not 0<=self.F<=len(set(self.s)): raise ValueError('bounds')
        if not all(type(c)==int and c>0 for c in self.c): raise ValueError('cost')
        if not all(type(v) in (str,int) for v in self.y) or not all(type(v)==str for v in self.s): raise ValueError('labels/source names')
        if not all(type(v) in (str,int) for a in self.a for v in a): raise ValueError('alphabet values')
        if type(limit)!=int or limit<1: raise ValueError('limit')
        for q,a in zip(self.q,self.a):
            if len(q)!=self.N or len(a)!=len(set(a)) or not a or not set(q)<=set(a): raise ValueError('query alphabet')
        sources=sorted(set(self.s)); faults=[frozenset(c) for k in range(self.F+1) for c in combinations(sources,k)]
        if self.N*len(faults)>4096: raise LimitExceeded('latent-world limit')
        self.worlds=tuple((i,f) for i in range(self.N) for f in faults)
        self.bad=tuple(tuple(s in f for _,f in self.worlds) for s in self.s)
        self.pred=tuple(tuple(q[i] for i,_ in self.worlds) for q in self.q)
        self.root=((1<<self.Q)-1,(self.E,)*len(self.worlds)); self.limit=limit; self.values={}; self.choice={}
        for query, answer in problem.get('history',[]):
            if not (0<=query<self.Q and self.root[0]>>query&1 and answer in self.a[query]): raise ValueError('history')
            self.root=self.step(*self.root,query,answer)
    def step(self,mask,rem,j,v):
        if not mask>>j&1: raise ValueError('used slot')
        return mask^(1<<j),tuple(max(-1,e-int(not b and a!=v)) if e>=0 else -1 for e,b,a in zip(rem,self.bad[j],self.pred[j]))
    def labels(self,rem): return {self.y[i] for (i,_),e in zip(self.worlds,rem) if e>=0}
    def pair(self,mask,rem):
        live=[k for k,e in enumerate(rem) if e>=0]
        for ii,k in enumerate(live):
            x,f=self.worlds[k]
            for l in live[ii+1:]:
                y,g=self.worlds[l]
                if self.y[x]==self.y[y]: continue
                diff=[j for j in range(self.Q) if mask>>j&1 and self.s[j] not in f|g and self.q[j][x]!=self.q[j][y]]
                if len(diff)>rem[k]+rem[l]: continue
                # Assign a common transcript; choose y's prediction for at most rem[k] disagreements.
                use_y=set(diff[:rem[k]]); out=[]
                for j in range(self.Q):
                    if not mask>>j&1: continue
                    v=self.q[j][y] if (j in use_y or (self.s[j] in f and self.s[j] not in g)) else self.q[j][x]
                    out.append([j,v])
                return {'states':[x,y],'fault_sets':[sorted(f),sorted(g)],'remaining_transient':[rem[k],rem[l]],'future':out}
        return None
    def worst(self,mask,rem):
        key=(mask,rem)
        if key in self.values: return self.values[key]
        if len(self.values)>=self.limit: raise LimitExceeded('Bellman state limit')
        labels=self.labels(rem)
        if len(labels)<=1: val=0; pick=None
        elif self.pair(mask,rem) is not None: val=None; pick=None
        else:
            vals=[]
            for j in range(self.Q):
                if not mask>>j&1: continue
                children=[self.step(mask,rem,j,v) for v in self.a[j]]
                children=[r for r in children if self.labels(r[1])]
                costs=[self.worst(*r) for r in children]
                if all(c is not None for c in costs): vals.append((self.c[j]+max(costs),j))
            if not vals: raise AssertionError('pair criterion contradicts full observation')
            val,pick=min(vals)
        if len(self.values)>=self.limit: raise LimitExceeded('Bellman state limit')
        self.values[key]=val; self.choice[key]=pick
        return val
    def plan(self):
        mask,rem=self.root; labels=self.labels(rem)
        v=self.worst(mask,rem)
        status='inconsistent' if not labels else 'determinate' if len(labels)==1 else 'impossible' if v is None else 'resolvable'
        def tree(m,r):
            k=(m,r); j=self.choice[k]
            if j is None:
                labels=self.labels(r)
                return {'label':next(iter(labels))} if len(labels)==1 else {'inconsistent':True} if not labels else {'witness':self.pair(m,r)}
            return {'query':j,'branches':[{'answer':a,'child':tree(*s)} for a in self.a[j] if self.labels((s:=self.step(m,r,j,a))[1])]}
        return {'problem':self.p,'status':status,'minimum_worst':v,'tree':tree(mask,rem),
                'bellman':[{'mask':m,'remaining':list(r),'value':v} for (m,r),v in self.values.items()]}
