"""Finite observation, arbitrary finite alphabets, shared-fault masks.
Queries are static and used at most once. A mask permits arbitrary reports on
its slots; other reports must equal the predictions. No probabilistic claims.
"""
from functools import lru_cache
from itertools import combinations
from collections import defaultdict, Counter
from math import inf


def indices(mask):
    while mask:
        b=mask & -mask; yield b.bit_length()-1; mask ^= b


def maximal(masks):
    return tuple(m for m in sorted(set(masks),key=lambda x:(-x.bit_count(),x))
                 if not any(m!=n and m&~n==0 for n in masks))


class Limit(Exception): pass


class Planner:
    def __init__(self, labels, rows, masks=(0,), limit=100000):
        self.y=tuple(labels); self.rows=tuple(map(tuple,rows)); self.n=len(self.rows)
        self.N=len(self.y); self.full=(1<<self.n)-1; self.allstates=(1<<self.N)-1
        if not self.N or not 1<=self.n<=20 or any(len(row)!=self.N for row in self.rows):
            raise ValueError('bad dimensions')
        if not masks or any(type(m)!=int or m<0 or m>self.full for m in masks):raise ValueError('bad masks')
        self.masks=maximal(masks);self.limit=limit;self.calls=0
        self.labelbits=defaultdict(int)
        for i,y in enumerate(self.y):self.labelbits[y]|=1<<i
        self.parts=[]
        for row in self.rows:
            vals=defaultdict(int)
            for i,v in enumerate(row):vals[v]|=1<<i
            # Index 0..k-1 denotes exact report; index k denotes ANY other report.
            self.parts.append(tuple(vals.items()))
        self.root=(self.full, (self.allstates,)*len(self.masks))
        self.diff={}
        for i,j in combinations(range(self.N),2):
            if self.y[i]==self.y[j]:continue
            d=sum(1<<q for q,row in enumerate(self.rows) if row[i]!=row[j])
            self.diff.setdefault(d,(i,j))
        self.unions=maximal([u|v for u in self.masks for v in self.masks])
        self.requirements=maximal_min([d&~u for d in self.diff for u in self.unions])
        self.solve=lru_cache(None)(self._solve)

    def collision(self,subset=None):
        if subset is None:subset=self.full
        for d,(i,j) in self.diff.items():
            for u in self.masks:
                for v in self.masks:
                    if d&subset&~(u|v):continue
                    # On the queried slots choose report from state j when i can be corrupted.
                    report=[(q,self.rows[q][j] if u>>q&1 else self.rows[q][i]) for q in indices(subset)]
                    assert all(self.rows[q][i]==r or u>>q&1 for q,r in report)
                    assert all(self.rows[q][j]==r or v>>q&1 for q,r in report)
                    return {'states':[i,j],'labels':[self.y[i],self.y[j]],'masks':[u,v],'report':report}
        return None

    def fixed(self):
        if 0 in self.requirements:return None
        for k in range(self.n+1):
            for ids in combinations(range(self.n),k):
                b=sum(1<<q for q in ids)
                if all(b&d for d in self.requirements):return ids
        raise AssertionError('complete catalog must suffice')

    def labels(self,live):
        union=0
        for s in live:union|=s
        return [y for y,b in self.labelbits.items() if b&union]

    def children(self,left,live,q):
        assert left>>q&1
        for r,match in enumerate([b for _,b in self.parts[q]]+[0]):
            nxt=tuple(s if m>>q&1 else s&match for m,s in zip(self.masks,live))
            if any(nxt):yield r,left^(1<<q),nxt

    def _solve(self,left,live):
        self.calls+=1
        if self.calls>self.limit:raise Limit('exact-search limit; no optimality claim')
        labs=self.labels(live)
        if len(labs)<=1:return 0,None
        # plan() first proves disjoint complete transcript supports. Any
        # reachable history then preserves that property on the remaining slots.
        best=(inf,None)
        for q in indices(left):
            ch=list(self.children(left,live,q))
            if not ch or (len(ch)==1 and ch[0][2]==live):continue
            val=1+max(self.solve(a,b)[0] for _,a,b in ch)
            if val<best[0]:best=(val,q)
            if best[0]==1:break
        return best

    def greedy(self):
        assert self.masks==(0,)
        def go(left,live):
            if len(self.labels(live))<=1:return 0
            def imp(b):
                c=Counter(self.y[i] for i in indices(b[0]));n=sum(c.values());return (n*n-sum(t*t for t in c.values()))//2
            opts=[]
            for q in indices(left):
                ch=list(self.children(left,live,q))
                if len(ch)<=1:continue
                ns=[imp(b) for _,_,b in ch]
                opts.append(((max(ns),sum(ns),max(b[0].bit_count() for _,_,b in ch),q),ch))
            if not opts:return inf
            _,ch=min(opts,key=lambda x:x[0]);return 1+max(go(a,b) for _,a,b in ch)
        return go(*self.root)

    def plan(self):
        if (w:=self.collision()) is not None:return {'worst':None,'collision':w,'tree':None}
        v,_=self.solve(*self.root)
        def tree(left,live):
            val,q=self.solve(left,live)
            if q is None:return {'label':self.labels(live)[0]}
            return {'query':q,'branches':[[r,tree(a,b)] for r,a,b in self.children(left,live,q)]}
        assert v<inf
        return {'worst':v,'collision':None,'tree':tree(*self.root)}


def maximal_min(masks):
    out=[]
    for m in sorted(set(masks),key=lambda x:(x.bit_count(),x)):
        if not any(m&k==k for k in out):out.append(m)
    return tuple(out)
