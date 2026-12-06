"""Independent exhaustive verifier: enumerate physical causes, errors and full reports.
No imports of the solver. Small finite problems only; independently re-optimize.
"""
from itertools import combinations,product
from functools import lru_cache


def subsets(seq,k):
    for i in range(k+1): yield from combinations(seq,i)

def catalogue(p):
    n=len(p['costs']); support={}; per={}; histories={}
    for s in p['scenarios']:
        d={}
        for selected in subsets(s['groups'],s['F']):
            bad=set(j for g in selected for j in g['slots'])
            for flips in subsets(sorted(bad),len(bad)):
                for transient in subsets([j for j in s.get('transient_slots',list(range(n))) if j not in bad],s['E']):
                    for i,row in enumerate(p['rows']):
                        report=sum((int(v) ^ int(j in flips or j in transient))*(2**j) for j,v in enumerate(row))
                        d.setdefault(report,set()).add(i)
        per[s['name']]=d
        for report,ids in d.items(): support.setdefault(report,set()).update(ids)
    history=tuple(p.get('history',[]))
    support={r:ids for r,ids in support.items() if all((r//2**j)%2==v for j,v in history)}
    return support,per

def verify(problem,cert,precomputed=None):
    try:
        support,per=catalogue(problem) if precomputed is None else precomputed
        n=len(problem['costs']); y=problem['labels']; c=problem['costs']; mode=cert['mode']; budget=cert['budget']
        root=tuple(sorted(problem.get('history',[]))); init=tuple(sorted(support)); cols=tuple(j for j in range(n) if j not in {j for j,v in root})
        weights={}
        for i,r,w in problem.get('weights',[]):weights[r]=weights.get(r,0)+w
        def labels(R):return {y[i] for r in R for i in support[r]}
        def mass(R):return sum(weights.get(r,0) for r in R)
        def branch(R,j,b):return tuple(r for r in R if (r//2**j)%2==b)
        def remove(C,j):return tuple(k for k in C if k!=j)
        def live_states(R):return set().union(*(support[r] for r in R)) if R else set()
        @lru_cache(None)
        def worst(R,C):
            if len(labels(R))<=1:return 0
            # A common complete transcript for different labels rules out a full plan.
            if any(len({y[i] for i in support[r]})>1 for r in R):return None
            costs=[]
            for j in C:
                cc=[worst(branch(R,j,b),remove(C,j)) for b in (0,1) if branch(R,j,b)]
                if all(v is not None for v in cc):costs.append(c[j]+max(cc))
            return min(costs) if costs else None
        @lru_cache(None)
        def weighted(R,C,B,full):
            L=labels(R);M=mass(R)
            if len(L)<=1:return (M if L else 0,0)
            vals=[] if full else [(0,0)]
            for j in C:
                if c[j]>B:continue
                cc=[weighted(branch(R,j,b),remove(C,j),B-c[j],full) for b in (0,1) if branch(R,j,b)]
                if all(v is not None for v in cc):vals.append((sum(v[0] for v in cc),M*c[j]+sum(v[1] for v in cc)))
            return max(vals,key=lambda v:(v[0],-v[1])) if vals else None
        def check_witness(w,R):
            if w is None:return not any(len({y[i] for i in support[r]})>1 for r in R)
            r=w['report'];i,k=w['states'];ex=w['explanations']
            if r not in R or i not in support[r] or k not in support[r] or y[i]==y[k] or len(ex)!=2:return False
            for i,rec in zip([i,k],ex):
                s=next(s for s in problem['scenarios'] if s['name']==rec['scenario'])
                names=rec['causes'];ts=rec['transient']; groups={g['name']:g['slots'] for g in s['groups']}
                if len(names)!=len(set(names)) or len(names)>s['F'] or not set(names)<=set(groups):return False
                bad=set(j for g in names for j in groups[g])
                if len(ts)!=len(set(ts)) or len(ts)>s['E'] or not set(ts)<=set(s.get('transient_slots',range(n))) or set(ts)&bad:return False
                allowed=bad|set(ts)
                if sum(2**j for j in allowed)!=rec['mask']:return False
                if any((r//2**j)%2!=v and j not in allowed for j,v in enumerate(problem['rows'][i])):return False
            return True
        def tree(t,R,C):
            L=labels(R);M=mass(R)
            if 'query' not in t:
                s=t['status']
                if s=='identified':
                    if len(L)!=1 or t['label']!=next(iter(L)):raise ValueError('unsound label')
                    return 0,M,0,True
                if s=='inconsistent':
                    if L:raise ValueError('unsound inconsistency')
                    return 0,0,0,True
                if s!='abstain' or len(L)<=1 or set(t['candidates'])!=live_states(R) or not check_witness(t['witness'],R):raise ValueError('bad abstention')
                return 0,0,0,False
            j=t['query'];bs=t['branches'];children={b['answer']:b['child'] for b in bs}
            if j not in C or len(bs)!=len(children) or set(children)!={b for b in (0,1) if branch(R,j,b)}:raise ValueError('bad branches')
            cs=[tree(v,branch(R,j,b),remove(C,j)) for b,v in children.items()]
            return c[j]+max(v[0] for v in cs),sum(v[1] for v in cs),M*c[j]+sum(v[2] for v in cs),all(v[3] for v in cs)
        W=worst(init,cols)
        if cert['minimum_worst']!=W or cert['mass']!=mass(init) or not check_witness(cert['collision'],init):return False
        expected_models={s:sorted(set(i for r,ids in d.items() if all((r//2**j)%2==v for j,v in root) for i in ids)) for s,d in per.items()}
        if cert['models']!=expected_models:return False
        if mode=='worst':
            if cert['value'] is not None or budget is not None:return False
            actual=tree(cert['tree'],init,cols)
            return (W is None and not actual[3] and actual[0]==0) or (W is not None and actual[0]==W and actual[3])
        if mode not in ('full','partial') or type(budget)!=int or budget<0:return False
        val=weighted(init,cols,budget,mode=='full')
        if val is None:return cert['tree'] is None and cert['value'] is None
        if cert['value']!=list(val):return False
        actual=tree(cert['tree'],init,cols)
        return actual[0]<=budget and tuple(actual[1:3])==val and (mode=='partial' or actual[3])
    except (KeyError,ValueError,TypeError,IndexError,StopIteration,AssertionError):return False
