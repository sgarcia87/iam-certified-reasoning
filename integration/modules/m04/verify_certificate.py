"""Independent certificate checker: plain state tuples, no import of the planner.
A certificate is conditional on the supplied finite table, not a proof of its provenance.
"""
from collections import defaultdict
import json

if not __debug__:
    raise RuntimeError("certificate checks require assertions enabled (no python -O)")


def verify(cert, problem=None):
    """If problem is provided, require exact match to the externally trusted input."""
    try:
        p=cert['problem']
        if problem is not None and json.dumps(p,sort_keys=True)!=json.dumps(problem,sort_keys=True):return False
        assert set(p)=={'target','rows','costs','weights'}
        y,R,C,W=(p[k] for k in ('target','rows','costs','weights'))
        n,m=len(y),len(R)
        assert 1<=n<=64 and 0<=m<=16 and len(C)==m and len(W)==n
        assert all(type(v) in (int,str) for v in y)
        assert all(len(r)==n and all(type(v) in (int,str) for v in r) for r in R)
        assert all(type(v)==int and v>0 for v in C+W)
        assert type(cert['mass'])==int and cert['mass']==sum(W)
        def states(mask):
            assert type(mask)==int and 0<mask<1<<n
            return tuple(i for i in range(n) if mask&(1<<i))
        def mask(S):return sum(1<<i for i in S)
        def pure(S):return len({y[i] for i in S})==1
        def actions(S):
            for q,r in enumerate(R):
                d=defaultdict(list)
                for i in S:d[r[i]].append(i)
                if len(d)>1:yield q,{v:tuple(t) for v,t in d.items()}
        assert set(cert['proof'])=={'worst','expected'}
        low={}; avg={}
        for k,v in cert['proof']['worst']:
            assert k not in low and (v is None or type(v)==int and v>=0)
            states(k);low[k]=v
        for k,b,v in cert['proof']['expected']:
            assert type(b)==int and b>=0 and type(v)==int and v>=0 and (k,b) not in avg
            states(k);avg[(k,b)]=v
        # All edges decrease candidate count; each local equality therefore
        # proves the bound by induction, including every alternative action.
        for k,v in sorted(low.items(),key=lambda z:z[0].bit_count()):
            S=states(k)
            if pure(S):assert v==0;continue
            options=[]
            for q,parts in actions(S):
                vals=[low[mask(t)] for t in parts.values()]
                if None not in vals:options.append(C[q]+max(vals))
            assert v==(min(options) if options else None)
        for (k,b),v in sorted(avg.items(),key=lambda z:z[0][0].bit_count()):
            S=states(k)
            assert low[k] is not None and low[k]<=b
            if pure(S):assert v==0;continue
            options=[]
            for q,parts in actions(S):
                remaining=b-C[q]; children=[mask(t) for t in parts.values()]
                if remaining>=0 and all(low[t] is not None and low[t]<=remaining for t in children):
                    options.append(C[q]*sum(W[i] for i in S)+sum(avg[t,remaining] for t in children))
            assert options and v==min(options)
        root=(1<<n)-1
        w=low[root]
        assert cert['minimum_worst']==w and (w is None or type(cert['minimum_worst'])==int)
        budget=cert['budget']
        assert budget is None or type(budget)==int and budget>=0
        status=cert['status']
        if status=='impossible':
            i,j=cert['witness']
            assert type(i)==type(j)==int and 0<=i<n and 0<=j<n
            assert w is None and y[i]!=y[j] and all(r[i]==r[j] for r in R) and not avg
            return True
        if status=='over_budget':
            assert w is not None and budget is not None and budget<w and not avg
            return True
        assert status=='solved' and w is not None and budget is not None and budget>=w
        def walk(tree,S):
            if 'label' in tree:
                assert set(tree)=={'label'} and type(tree['label']) in (int,str) and all(y[i]==tree['label'] for i in S)
                return (0,0)
            assert set(tree)=={'query','branches'}
            q=tree['query'];assert type(q)==int and 0<=q<m
            B=dict(next(parts for j,parts in actions(S) if j==q))
            seen=set();children=[]
            for item in tree['branches']:
                assert set(item)=={'value','child'}
                v=item['value'];assert type(v) in (int,str) and v in B and v not in seen
                seen.add(v);children.append(walk(item['child'],B[v]))
            assert seen==set(B)
            return C[q]+max(k[0] for k in children),C[q]*sum(W[i] for i in S)+sum(k[1] for k in children)
        wc,num=walk(cert['tree'],tuple(range(n)))
        assert wc<=budget and type(cert['numerator'])==int and num==cert['numerator']==avg[root,budget]
        return True
    except (AssertionError, KeyError, ValueError, TypeError, IndexError, AttributeError, StopIteration, RecursionError):
        return False
