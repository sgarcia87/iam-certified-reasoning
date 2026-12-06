"""Exact certificate verification. No solver and no third-party dependency."""
from fractions import Fraction as Q
from hashlib import sha256
import json

def q(x):
    if isinstance(x, bool) or not isinstance(x, (int,str,Q)):
        raise ValueError('use integer or rational string, not float')
    return Q(x)

def dot(x,y):
    if len(x)!=len(y): raise ValueError('dimension mismatch')
    return sum((a*b for a,b in zip(x,y)),Q(0))

def canonical(problem):
    """Probability variables, equality constraints, interval constraints -> standard form.
    Equality rows are observations with known means, intervals contain true means.
    Adds normalization. Each upper/lower bound gets its own nonnegative slack.
    """
    if set(problem)!={'target','equalities','intervals'}: raise ValueError('problem schema')
    g=list(map(q,problem['target']));n=len(g)
    if not 1<=n<=4096:raise ValueError('1..4096 states')
    a=[[Q(1)]*n];b=[Q(1)]
    for r in problem['equalities']:
        if set(r)!={'row','value'} or len(r['row'])!=n:raise ValueError('equality')
        a.append(list(map(q,r['row'])));b.append(q(r['value']))
    for r in problem['intervals']:
        if set(r)!={'row','lo','hi'} or len(r['row'])!=n:raise ValueError('interval')
        v=list(map(q,r['row']));lo,hi=q(r['lo']),q(r['hi'])
        if lo>hi:raise ValueError('reversed interval')
        for row,rhs in [(v,hi),([-x for x in v],-lo)]:
            for old in a:old.append(Q(0))
            a.append(row+[Q(0)]*(len(g)-n)+[Q(1)])
            b.append(rhs);g.append(Q(0))
    return a,b,g,n

def digest(A,b,c):
    return sha256(json.dumps([[list(map(str,r)) for r in A],list(map(str,b)),list(map(str,c))],separators=(',',':')).encode()).hexdigest()

def verify_lp(A,b,c,cert):
    """Certifies min c.x, Ax=b, x>=0 or infeasibility by Farkas.
    Checks rational equalities and inequalities exactly; not a replay of solver.
    """
    try:
        if not isinstance(cert,dict) or cert.get('digest')!=digest(A,b,c):return False
        if len(A)!=len(b) or any(len(r)!=len(c) for r in A):return False
        t=cert['status']; y=list(map(q,cert['dual']))
        if len(y)!=len(b):return False
        aty=[dot(y,col) for col in zip(*A)]
        if t=='infeasible':
            return set(cert)=={'status','digest','dual'} and min(aty)>=0 and dot(y,b)<0
        if t!='optimal' or set(cert)!={'status','digest','dual','primal','value'}:return False
        x=list(map(q,cert['primal']));v=q(cert['value'])
        return (len(x)==len(c) and min(x)>=0 and all(dot(r,x)==v0 for r,v0 in zip(A,b))
                and all(a<=b for a,b in zip(aty,c)) and dot(c,x)==v==dot(b,y))
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,AttributeError):return False

def verify_bounds(problem,cert):
    try:
        A,b,g,n=canonical(problem)
        status=cert['status']
        if status=='infeasible':
            return set(cert)=={'status','certificate'} and cert['certificate']['status']=='infeasible' and verify_lp(A,b,g,cert['certificate'])
        if status not in ('identified','interval') or set(cert)!={'status','lo','hi','minimum','maximum'}:return False
        L,U=cert['minimum'],cert['maximum'];lo,hi=q(cert['lo']),q(cert['hi'])
        return (L['status']==U['status']=='optimal' and verify_lp(A,b,g,L) and verify_lp(A,b,[-v for v in g],U)
                and q(L['value'])==lo<=hi==-q(U['value']) and (status=='identified')==(lo==hi))
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,AttributeError):return False

def verify_support(A,b,c,s):
    try:
        if set(s)!={'status','indices','witnesses','zeros'} or s['status']!='support':return False
        S=set();n=len(c)
        for j,r in enumerate(s['witnesses']):
            obj=[-Q(i not in S) for i in range(n)] if j else [Q(0)]*n
            if r['status']!='optimal' or not verify_lp(A,b,obj,r):return False
            T={i for i,v in enumerate(r['primal']) if q(v)>0}
            if j and not T-S:return False
            S |= T
        obj=[-Q(i not in S) for i in range(n)];r=s['zeros']
        return sorted(S)==s['indices'] and r['status']=='optimal' and q(r['value'])==0 and verify_lp(A,b,obj,r)
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):return False


def exact_rank(rows,n):
    # Column-oriented elimination, independent from planner's row basis.
    a=[list(col) for col in zip(*rows)] if rows else [[] for _ in range(n)]
    k=0
    for j in range(len(rows)):
        i=next((i for i in range(k,n) if a[i][j]),None)
        if i is None:continue
        a[k],a[i]=a[i],a[k]
        v=a[k][j];a[k]=[x/v for x in a[k]]
        for i in range(k+1,n):
            v=a[i][j]
            if v:a[i]=[x-v*y for x,y in zip(a[i],a[k])]
        k+=1
        if k==n:break
    return k

def verify_plan(problem,catalogue,cert):
    from itertools import combinations
    try:
        A,b,c,n=canonical(problem)
        if set(cert)!={'status','indices','support','rejected'} or len(catalogue)>10:return False
        if any(len(r)!=n for r in catalogue) or not verify_support(A,b,c,cert['support']):return False
        S=cert['support']['indices'];d=len(S);red=lambda v:[v[i] for i in S]
        R=list(map(red,A));g=red(c)
        C=[red(list(map(q,r))+[Q(0)]*(len(c)-n)) for r in catalogue]
        rejected=[]
        for k in range(len(C)+1):
            for ids in combinations(range(len(C)),k):
                rows=R+[C[i] for i in ids];rank=exact_rank(rows,d);aug=exact_rank(rows+[g],d)
                if rank==aug:
                    return cert['status']=='resolved' and cert['indices']==list(ids) and cert['rejected']==rejected
                rejected.append([list(ids),rank,aug])
        return cert['status']=='impossible' and cert['indices'] is None and cert['rejected']==rejected
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError):return False

def fault_cases(model):
    """Independent mask enumeration of all allowed dropped-source sets."""
    if set(model)!={'base','sources','causes','budget'}:raise ValueError('fault schema')
    base=model['base'];canonical(base)
    sources=model['sources'];causes=model['causes'];k=model['budget']
    if not isinstance(sources,dict) or not 0<=len(sources)<=12 or len(causes)>10 or type(k) is not int or not 0<=k<=len(causes):raise ValueError('fault limits')
    for key,v in sources.items():
        if not isinstance(key,str) or set(v)!={'equalities','intervals'}:raise ValueError('source schema')
        canonical({'target':base['target'],**v})
    if any(not isinstance(c,list) or not c or len(set(c))!=len(c) or not set(c)<=set(sources) for c in causes):raise ValueError('cause schema')
    drops=set()
    for m in range(1<<len(causes)):
        if bin(m).count('1')<=k:
            drops.add(tuple(sorted({s for i,c in enumerate(causes) if m>>i&1 for s in c})))
    return sorted(drops)

def retained(model,dropped):
    base=model['base'];e=list(base['equalities']);inter=list(base['intervals'])
    for key,v in sorted(model['sources'].items()):
        if key not in dropped:e+=v['equalities'];inter+=v['intervals']
    return {'target':base['target'],'equalities':e,'intervals':inter}

def union_intervals(ranges):
    out=[]
    for a,b in sorted(ranges):
        if out and a<=out[-1][1]:out[-1][1]=max(out[-1][1],b)
        else:out.append([a,b])
    return [list(map(str,v)) for v in out]

def verify_faults(model,cert):
    try:
        if set(cert)!={'status','branches','ranges'}:return False
        drops=fault_cases(model)
        if [tuple(r['dropped']) for r in cert['branches']]!=drops:return False
        intervals=[]
        for drop,r in zip(drops,cert['branches']):
            if set(r)!={'dropped','bounds'}:return False
            c=r['bounds']
            if not verify_bounds(retained(model,drop),c):return False
            if c['status']!='infeasible':intervals.append((q(c['lo']),q(c['hi'])))
        U=union_intervals(intervals)
        status='infeasible' if not U else 'identified' if len(U)==1 and U[0][0]==U[0][1] else 'set'
        return cert['status']==status and cert['ranges']==U
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,AttributeError):return False
