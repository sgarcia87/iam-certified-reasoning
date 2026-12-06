"""Independent checks: explicit complete transcripts, not fault-mask filtering.
Also exact finite-horizon verification of deterministic period-20 plans.
"""
from itertools import product,combinations
from functools import lru_cache
from collections import defaultdict, Counter
from m7 import Planner
import random,json

def alphabets(rows):
    return [tuple(dict.fromkeys(r)) for r in rows]

def frozen(v):
    return tuple(map(frozen,v)) if isinstance(v,(tuple,list)) else v

def verify_tree(labels,rows,masks,cert):
    # Independent recursive filter over explicit (state, allowed mask) pairs.
    A=alphabets(rows);n=len(rows); live=[(i,m) for i in range(len(labels)) for m in set(masks)]
    def walk(t,worlds,used):
        if 'label' in t:
            if set(t)!={'label'} or not worlds or {labels[i] for i,m in worlds}!={t['label']}:raise ValueError('bad leaf')
            return 0
        if set(t)!={'query','branches'}:raise ValueError('bad node')
        q=t['query'];
        if type(q)!=int or not 0<=q<n or q in used:raise ValueError('bad query')
        expected={}
        for r in range(len(A[q])+1):
            new=[(i,m) for i,m in worlds if m>>q&1 or (r<len(A[q]) and A[q][r]==rows[q][i])]
            if new:expected[r]=new
        keys=[b[0] for b in t['branches']]
        if len(keys)!=len(set(keys)) or set(keys)!=set(expected):raise ValueError('bad branch set')
        return 1+max(walk(k,expected[r],used|{q}) for r,k in t['branches'])
    try:
        if cert['worst'] is None:
            w=cert['collision']; i,j=w['states'];u,v=w['masks'];report=w['report']
            return (cert['tree'] is None and 0<=i<len(labels) and 0<=j<len(labels) and
                    labels[i]!=labels[j] and w['labels']==[labels[i],labels[j]] and u in masks and v in masks and
                    [q for q,r in report]==list(range(n)) and all((frozen(rows[q][i])==frozen(r) or u>>q&1) and (frozen(rows[q][j])==frozen(r) or v>>q&1) for q,r in report))
        return cert['collision'] is None and walk(cert['tree'],live,set())==cert['worst']
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):return False

def explicit(labels,rows,masks):
    A=alphabets(rows);n=len(rows);worlds=set()
    for i,y in enumerate(labels):
        v=[A[q].index(r[i]) for q,r in enumerate(rows)]
        for m in masks:
            for report in product(*(range(len(A[q])+1) if m>>q&1 else [v[q]] for q in range(n))):worlds.add((y,report))
    W=tuple(sorted(worlds));root=tuple(range(len(W)))
    def fixed():
        for k in range(n+1):
            for qs in combinations(range(n),k):
                d={};ok=True
                for y,t in W:
                    r=tuple(t[q] for q in qs)
                    if r in d and d[r]!=y:ok=False;break
                    d[r]=y
                if ok:return k
        return None
    f=fixed()
    if f is None:return None,None,len(W)
    @lru_cache(None)
    def can(S,left,k):
        if len({W[i][0] for i in S})<=1:return True
        if not k:return False
        for q in left:
            groups=defaultdict(list)
            for i in S:groups[W[i][1][q]].append(i)
            if len(groups)>1 and all(can(tuple(v),tuple(j for j in left if j!=q),k-1) for v in groups.values()):return True
        return False
    for k in range(f+1):
        if can(root,tuple(range(n)),k):return k,f,len(W)
    raise AssertionError('fixed plan must be an adaptive plan')

def check_small():
    rng=random.Random(70920); total=Counter()
    for _ in range(300):
        n=rng.randrange(1,6);N=rng.randrange(2,7)
        ys=[rng.randrange(3) for _ in range(N)]
        rows=[[rng.randrange(rng.randrange(2,5)) for _ in range(N)] for j in range(n)]
        # finite union of arbitrary masks (possible correlated/overlapping causes).
        ms=[0]+[rng.randrange(1<<n) for i in range(rng.randrange(0,4))]
        # Verify using original allowed masks plus maximal masks (which are in original).
        P=Planner(ys,rows,tuple(ms));c=P.plan();f=P.fixed()
        a,b,num=explicit(ys,rows,ms)
        assert (a,b)==(c['worst'],None if f is None else len(f))
        restored=json.loads(json.dumps(c));assert verify_tree(ys,rows,ms,restored)
        total['cases']+=1;total['transcript_label_pairs']+=num;total['possible']+=a is not None
        if a is not None:
            bad=dict(restored,worst=a+1);assert not verify_tree(ys,rows,ms,bad)
        else:
            bad=json.loads(json.dumps(restored));bad['collision']['states'][1]=bad['collision']['states'][0];assert not verify_tree(ys,rows,ms,bad)
        total['mutations_rejected']+=1
    return dict(total)

def check20():
    from experiment import data,rows
    _,G,_=data(20);out=Counter()
    for _,rs in G.items():
        y=[e[1] for e in rs];q=rows(rs)
        if len(set(y))==1:continue
        P=Planner(y,q);c=P.plan();f=P.fixed();assert verify_tree(y,q,[0],json.loads(json.dumps(c)))
        # Independent horizon feasibility (raw rows and tuple of indices).
        @lru_cache(None)
        def can(S,k):
            if len({y[i] for i in S})==1:return True
            if not k:return False
            for row in q:
                g=defaultdict(list)
                for i in S:g[row[i]].append(i)
                if len(g)>1 and all(can(tuple(v),k-1) for v in g.values()):return True
            return False
        d=c['worst'];root=tuple(range(len(y)))
        assert not can(root,d-1) and can(root,d)
        # Direct signatures for fixed subsets, no pair-mask reduction.
        for k in range(len(f)+1):
            found=False
            for sel in combinations(range(len(q)),k):
                seen={}
                for i,a in enumerate(y):
                    sig=tuple(q[j][i] for j in sel)
                    if sig in seen and seen[sig]!=a:break
                    seen[sig]=a
                else:found=True;break
            assert found==(k==len(f))
        out['groups']+=1;out['over32']+=len(y)>32
    return dict(out)

def check_robust20():
    from experiment import data,rows
    from features import TRIPLES
    _,G,_=data(20);out=Counter()
    def pure_signatures(y,rows,qs):
        seen={}
        for i,v in enumerate(y):
            sig=tuple(rows[q][i] for q in qs)
            if sig in seen and seen[sig]!=v:return False
            seen[sig]=v
        return True
    for rs in G.values():
        y=[e[1] for e in rs]
        if len(set(y))==1:continue
        q=rows(rs);a=rows(rs,True)
        out['groups']+=1
        # Any two deletions must leave a target-pure signature to tolerate
        # one arbitrary corrupt symbol per world. Independent signature check.
        for key,R in [('original_one_slot',q),('augmented_one_slot',a)]:
            out[key]+=all(pure_signatures(y,R,[i for i in range(len(R)) if i not in pair])
                          for pair in combinations(range(len(R)),2))
        # With one whole modality allowed to fail, every one of three modalities
        # must individually identify the target, since two may be erased in the
        # comparison of two competing worlds.
        out['augmented_three_modalities']+=all(pure_signatures(y,a,r) for r in (range(6),range(6,10),range(10,len(a))))
    return dict(out)

if __name__=='__main__':print(json.dumps({'small':check_small(),'period20':check20(),'robust_period20':check_robust20()},indent=2))
