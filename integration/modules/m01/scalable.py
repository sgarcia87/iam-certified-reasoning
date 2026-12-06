"""Exact affine observation planning: projective compression and bounded search.
Cardinality, then nonnegative integer cost, then sorted original indices.
The low-order optimizer is Dot's one/two-reading algorithm. Verification uses
an alternative sorted-group algorithm and direct certificate identities.
"""
from itertools import combinations
from math import isqrt, comb
from dot_pair import plan as dot_plan


def require(ok):
    if not ok:
        raise ValueError('invalid observation problem')


def validate(p,A,b,c,R,cost,max_size,work_limit):
    require(type(p) is int and 2<=p<=65521 and all(p%q for q in range(2,isqrt(p)+1)))
    require(type(c) is list and 1<=len(c)<=64)
    require(type(A) is list and type(R) is list and type(b) is list and len(A)==len(b)<=256 and len(R)<=50000)
    require(all(type(row) is list and len(row)==len(c) and all(type(v) is int for v in row) for row in [*A,*R,c]) and all(type(v) is int for v in b))
    if cost is None:cost=[1]*len(R)
    require(type(cost) is list and len(cost)==len(R) and all(type(v) is int and v>=0 for v in cost))
    require(type(max_size) is int and 2<=max_size<=64 and type(work_limit) is int and 0<=work_limit<=5000000)
    return cost


def reduce(B,r,p):
    v=[x%p for x in r]
    for i,w in B.items():
        if v[i]:
            a=v[i];v=[(x-a*y)%p for x,y in zip(v,w)]
    return v


def insert(B,r,p):
    v=reduce(B,r,p)
    if not any(v):return False
    i=next(i for i,x in enumerate(v) if x);a=pow(v[i],-1,p)
    v=[x*a%p for x in v]
    for j,w in list(B.items()):
        if w[i]:
            a=w[i];B[j]=[(x-a*y)%p for x,y in zip(w,v)]
    B[i]=v
    return True


def basis(rows,p):
    B={}
    for r in rows:insert(B,r,p)
    return B


def projective(v,p):
    if not any(v):return None
    a=pow(next(x for x in v if x),-1,p)
    return tuple(x*a%p for x in v)


def relation(rows,target,p):
    """Return multipliers of original rows, or None, by tracked elimination."""
    B={};n=len(rows)
    for j,row in enumerate(rows):
        v=[x%p for x in row];w=[0]*n;w[j]=1
        for i,(r,s) in B.items():
            a=v[i]
            if a:
                v=[(x-a*y)%p for x,y in zip(v,r)];w=[(x-a*y)%p for x,y in zip(w,s)]
        if any(v):
            i=next(i for i,x in enumerate(v) if x);a=pow(v[i],-1,p)
            B[i]=([x*a%p for x in v],[x*a%p for x in w])
    v=[x%p for x in target];w=[0]*n
    for i,(r,s) in B.items():
        a=v[i]
        if a:
            v=[(x-a*y)%p for x,y in zip(v,r)];w=[(x+a*y)%p for x,y in zip(w,s)]
    return None if any(v) else w


def prepare(p,A,b,c,R,cost):
    B=basis([r+[v] for r,v in zip(A,b)],p);d=len(c)
    if d in B:return None,None,None
    K={i:r[:-1] for i,r in B.items()}
    t=reduce(K,c,p);groups={}
    for i,row in enumerate(R):
        u=projective(reduce(K,row,p),p)
        if u is not None and (u not in groups or (cost[i],i)<(cost[groups[u]],groups[u])):groups[u]=i
    reps=sorted((i,list(u)) for u,i in groups.items())
    return t,[i for i,u in reps],[u for i,u in reps]


def low_dot(p,anchors,t,rows,cost):
    z=dot_plan(p,anchors,[0]*len(anchors),t,rows,cost)
    if z['estado'] in ('identificado','plan'):return tuple(z['lecturas'])
    return None


def low_sorted(p,anchors,t,rows,cost):
    """Alternative verifier: batch-sort slopes by residual direction, cost, index.
    No online two-entry table from Dot. Uses explicit RREF contraction.
    """
    B=basis(anchors,p);t=reduce(B,t,p)
    if not any(t):return ()
    j=next(j for j,x in enumerate(t) if x);inv=pow(t[j],-1,p)
    singles=[];groups={}
    for i,r in enumerate(rows):
        v=reduce(B,r,p);a=v[j]*inv%p;s=[(x-a*y)%p for x,y in zip(v,t)]
        if not any(s):
            if a:singles.append((cost[i],i))
            continue
        u=pow(next(x for x in s if x),-1,p);key=tuple(x*u%p for x in s)
        groups.setdefault(key,[]).append((cost[i],i,a*u%p))
    if singles:return (min(singles)[1],)
    best=None
    for g in groups.values():
        g.sort();a=g[0]
        b=next((x for x in g if x[2]!=a[2]),None)
        if b is not None:
            z=(a[0]+b[0],tuple(sorted((a[1],b[1]))))
            if best is None or z<best:best=z
    return None if best is None else best[1]


def key(S,cost):return len(S),sum(cost[i] for i in S),tuple(S)


def feasible(p,t,ids,rows,cost):
    """Find a constructive rank upper bound, not an optimal-cost assertion."""
    B={};S=[];rr=[]
    for j in sorted(range(len(ids)),key=lambda j:(cost[ids[j]],ids[j])):
        if insert(B,rows[j],p):
            S.append(ids[j]);rr.append(rows[j])
            if not any(reduce(B,t,p)):
                a=relation(rr,t,p);assert a is not None
                return tuple(sorted(i for i,v in zip(S,a) if v))
    return None


def search(p,t,ids,rows,cost,max_size,work_limit,low):
    """Returns a plan, cardinality lower bound, completed optimality flag, work.
    For k>=3 scan each independent prefix of k-2 rows and solve the remaining
    two-row problem in its quotient. A prefix can occur only once per support.
    Work is a conservative count of prefix and suffix rows, not CPU time.
    """
    if not any(t):return (),0,True,0
    costs=[cost[i] for i in ids];U=len(ids)
    z=low(p,[],t,rows,costs)
    if z is not None:return tuple(ids[j] for j in z),len(z),True,0
    best=feasible(p,t,ids,rows,cost)
    if best is None:return None,None,True,0
    lower=3;spent=0
    # The rank bound supplies an upper plan even when no further search is allowed.
    for k in range(3,min(max_size,len(best))+1):
        for prefix in combinations(range(U-2),k-2):
            start=prefix[-1]+1;need=len(prefix)+U-start
            if spent+need>work_limit:return best,lower,False,spent
            spent+=need
            anchors=[rows[j] for j in prefix]
            if len(basis(anchors,p))<len(prefix):continue
            z=low(p,anchors,t,rows[start:],costs[start:])
            if z is not None:
                # Prior completed cardinalities exclude solutions of size <k.
                assert len(z)==2
                S=tuple(ids[j] for j in prefix)+tuple(ids[start+j] for j in z)
                if key(S,cost)<key(best,cost):best=S
        if len(best)==k:return best,k,True,spent
        lower=k+1
    return best,lower,False,spent


def make_plan(p,A,b,c,R,cost,S,lower,optimal,spent,U):
    a=relation(A+[R[i] for i in S],c,p);assert a is not None
    w,v=a[:len(A)],a[len(A):];assert all(v)
    return {'status':'optimal' if optimal else 'bounded','indices':list(S),'cost':sum(cost[i] for i in S),'lower':lower,'upper':len(S),'cardinality_optimal':lower==len(S),'premise_multipliers':w,'reading_multipliers':v,'offset':sum(x*y for x,y in zip(w,b))%p,'directions':U,'search_work':spent}


def direction(p,A,R,c):
    B=basis([r+[0] for r in A+R]+[c+[1]],p);d=len(c)
    assert d not in B
    h=[0]*d
    for i,r in B.items():h[i]=r[-1]
    return h


def plan(p,A,b,c,R,cost=None,max_size=4,work_limit=500000):
    cost=validate(p,A,b,c,R,cost,max_size,work_limit)
    t,ids,rows=prepare(p,A,b,c,R,cost)
    if t is None:
        w=relation([r+[v] for r,v in zip(A,b)],[0]*len(c)+[1],p);assert w is not None
        return {'status':'inconsistent','premise_multipliers':w}
    S,l,opt,spent=search(p,t,ids,rows,cost,max_size,work_limit,low_dot)
    if S is None:return {'status':'impossible','direction':direction(p,A,R,c),'directions':len(ids)}
    return make_plan(p,A,b,c,R,cost,S,l,opt,spent,len(ids))


def verify(problem,cert):
    """Check direct algebraic witnesses; for optimal/bounded plans replay the
    finite search with independent low_sorted (not Dot's optimizer).
    Optimality replay is not a succinct certificate; it consumes comparable work.
    """
    try:
        p,A,b,c,R=[problem[k] for k in ('p','A','b','c','R')]
        ms=problem.get('max_size',4);wl=problem.get('work_limit',500000)
        require(set(problem)<={'p','A','b','c','R','cost','max_size','work_limit'})
        cost=validate(p,A,b,c,R,problem.get('cost'),ms,wl)
        require(type(cert) is dict)
        def residue(v):return type(v) is int and 0<=v<p
        def vec(w,n):return type(w) is list and len(w)==n and all(residue(x) for x in w)
        def dot(r,h):return sum(x*y for x,y in zip(r,h))%p
        if cert.get('status')=='inconsistent':
            w=cert['premise_multipliers']
            return set(cert)=={'status','premise_multipliers'} and vec(w,len(A)) and all(dot(w,[r[j] for r in A])==0 for j in range(len(c))) and dot(w,b)==1
        t,ids,rows=prepare(p,A,b,c,R,cost)
        if t is None:return False
        if cert.get('status')=='impossible':
            h=cert['direction'];return set(cert)=={'status','direction','directions'} and type(cert['directions']) is int and cert['directions']==len(ids) and vec(h,len(c)) and all(dot(r,h)==0 for r in A+R) and dot(c,h)==1
        if set(cert)!={'status','indices','cost','lower','upper','cardinality_optimal','premise_multipliers','reading_multipliers','offset','directions','search_work'}:return False
        if cert['status'] not in ('optimal','bounded'):return False
        S=cert['indices'];w=cert['premise_multipliers'];v=cert['reading_multipliers']
        if type(S) is not list or any(type(i) is not int or not 0<=i<len(R) for i in S) or S!=sorted(set(S)):return False
        if not vec(w,len(A)) or not vec(v,len(S)) or not all(v):return False
        if not all((sum(x*r[j] for x,r in zip(w,A))+sum(x*R[i][j] for x,i in zip(v,S))-c[j])%p==0 for j in range(len(c))):return False
        if not residue(cert['offset']) or cert['offset']!=dot(w,b):return False
        if any(type(cert[k]) is not int for k in ('cost','lower','upper','directions','search_work')) or type(cert['cardinality_optimal']) is not bool:return False
        z,l,opt,spent=search(p,t,ids,rows,cost,ms,wl,low_sorted)
        if z is None:return False
        return (S==list(z) and cert['cost']==sum(cost[i] for i in S) and cert['lower']==l and cert['upper']==len(z) and cert['cardinality_optimal']==(l==len(z)) and cert['status']==('optimal' if opt else 'bounded') and cert['directions']==len(ids) and cert['search_work']==spent)
    except (KeyError,ValueError,TypeError,IndexError,AssertionError,ArithmeticError):return False


def evaluate(problem,certificate,readings):
    """Recover target from selected readings, conditional on the supplied premises."""
    require(verify(problem,certificate) and certificate['status'] in ('optimal','bounded'))
    require(type(readings) is list and len(readings)==certificate['upper'] and all(type(v) is int for v in readings))
    return (certificate['offset']+sum(x*y for x,y in zip(certificate['reading_multipliers'],readings)))%problem['p']


def observed_problem(problem,previous,observations):
    """Append exact reports from the same catalogue. May include a report not
    selected in the previous plan; redundant or conflicting reports are allowed.
    A report is an assumption, not authenticated measurement provenance.
    """
    require(verify(problem,previous) and previous['status'] in ('optimal','bounded'))
    require(type(observations) is list)
    R=problem['R'];seen=set();rows=[];b=[]
    for item in observations:
        require(type(item) is list and len(item)==2)
        i,v=item
        require(type(i) is int and 0<=i<len(R) and type(v) is int and i not in seen)
        seen.add(i);rows.append(R[i]);b.append(v)
    return {**problem,'A':problem['A']+rows,'b':problem['b']+b}


def advance(problem,previous,observations):
    return plan(**observed_problem(problem,previous,observations))


def verify_advance(problem,previous,observations,result):
    try:return verify(observed_problem(problem,previous,observations),result)
    except (ValueError,TypeError,KeyError,IndexError,AssertionError):return False
