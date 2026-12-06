"""Finite-field observation under explicitly declared adversarial failure masks.
Fixed plans only. Exact row witnesses; optional finite hitting-set exclusion proof.
Masks permit any subset of their slots to be wrong, not necessarily every slot.
"""
from itertools import combinations_with_replacement
from math import isqrt
from dot_fault_linear import solve
import scalable as sc

MAX_MASKS=128
MAX_CUTS=256
MAX_WORK=100000


def require(ok):
    if not ok: raise ValueError('invalid robust observation problem/certificate')


def dot(a,b,p):
    require(len(a)==len(b)); return sum(x*y for x,y in zip(a,b))%p


def maximal(sets):
    out=[]
    for s in sorted(set(sets),key=lambda s:(-len(s),tuple(sorted(s)))):
        if not any(s<=t for t in out): out.append(s)
    return out


def parse(q):
    require(type(q) is dict and {'p','A','b','c','R','fail'}<=set(q)<={'p','A','b','c','R','fail','cost','work_limit','max_size'})
    p,A,b,c,R,F=(q[k] for k in ('p','A','b','c','R','fail'))
    require(type(p) is int and 2<=p<=65521 and all(p%j for j in range(2,isqrt(p)+1)))
    require(type(c) is list and 1<=len(c)<=64 and type(A) is list and type(R) is list and type(b) is list and len(A)==len(b)<=256 and len(R)<=512)
    require(all(type(r) is list and len(r)==len(c) and all(type(x) is int for x in r) for r in [*A,*R,c]) and all(type(x) is int for x in b))
    require(type(F) is list and 1<=len(F)<=MAX_MASKS and all(type(s) is list and all(type(i) is int and 0<=i<len(R) for i in s) and len(set(s))==len(s) for s in F))
    F=maximal(frozenset(s) for s in F)
    cost=q.get('cost',[1]*len(R)); work=q.get('work_limit',20000); size=q.get('max_size',64)
    require(type(cost) is list and len(cost)==len(R) and all(type(x) is int and 0<=x<=10**12 for x in cost))
    require(type(work) is int and 0<=work<=MAX_WORK and type(size) is int and 2<=size<=64)
    return p,A,b,c,R,F,cost,work,size


def unions(F):
    pairs={s|t:(s,t) for s,t in combinations_with_replacement(F,2)}
    return maximal(pairs),pairs


def compress(p,A,c,R,U,cost):
    """Projective quotient modulo trusted premises, PLUS survival signature.
    Only same-direction/same-survival-class probes can be substituted in a fixed plan.
    Does not discard any recorded reports in decoding.
    """
    B=sc.basis(A,p); target=sc.reduce(B,c,p); group={}; reduced={}
    for i,r in enumerate(R):
        v=sc.projective(sc.reduce(B,r,p),p)
        if v is None: continue
        sig=(v,tuple(j for j,u in enumerate(U) if i not in u))
        if not sig[1]: continue
        if sig not in group or (cost[i],i)<(cost[group[sig]],group[sig]):
            group[sig]=i
        reduced[i]=list(v)
    ids=sorted(group.values());rows={i:reduced[i] for i in ids};I=frozenset(ids)
    # Drop survivor supersets: their constraint follows from a smaller one.
    survivors=[tuple(sorted(I-u)) for u in U]
    small=[]
    for s in sorted(set(survivors),key=lambda s:(len(s),s)):
        if not any(set(t)<=set(s) for t in small):small.append(s)
    return target,ids,rows,small


def key(S,cost): return len(S),sum(cost[i] for i in S),tuple(sorted(S))


def missing(S,rows,U,target,p):
    for j,u in enumerate(U):
        if any(sc.reduce(sc.basis([rows[i] for i in S if i not in u],p),target,p)): return j
    return None


def pack(C,S):
    """A packing of pairwise disjoint unhit cuts. No optimal packing claim."""
    chosen=[]; seen=set()
    for j in sorted(range(len(C)),key=lambda j:(len(C[j]),tuple(sorted(C[j])),j)):
        if not (C[j]&S or C[j]&seen):chosen.append(j);seen.update(C[j])
    return chosen


def bound(C,S,P,cost):
    z=set(S)
    for j in P:
        require(type(j) is int and 0<=j<len(C) and C[j] and not (z&C[j]))
        # Check disjointness against the ENTIRE previously packed cuts, not
        # merely their cheapest representatives.
        z.update(C[j])
    reps={min(C[j],key=lambda i:(cost[i],i)) for j in P}
    return key(S|reps,cost)


def hitting(C,upper,cost,budget):
    best=set(upper); seen=set(); complete=True
    def visit(S):
        nonlocal best,complete
        k=tuple(sorted(S))
        if k in seen: return
        if budget[0]<=0:complete=False;return
        budget[0]-=1;seen.add(k)
        if bound(C,S,pack(C,S),cost)>=key(best,cost):return
        todo=[j for j,c in enumerate(C) if not c&S]
        if not todo:best=set(S);return
        j=min(todo,key=lambda j:(len(C[j]),j))
        for i in sorted(C[j],key=lambda i:(cost[i],i)):
            visit(S|{i})
            if not complete:return
    visit(set());return sorted(best),complete


def exclusion(C,target,cost,limit):
    """Construct an independently checkable proof excluding every better hit set.
    A leaf packs disjoint unhit cuts; an internal node branches on an unhit cut.
    If the proof does not fit the budget, return None, never a false optimum.
    """
    remaining=[limit]
    def walk(S):
        if remaining[0]<=0:raise OverflowError('proof budget')
        remaining[0]-=1;P=pack(C,S)
        if bound(C,S,P,cost)>=target:return ['bound',P]
        todo=[j for j,c in enumerate(C) if not c&S]
        if not todo:raise ValueError('better hitting set exists')
        j=min(todo,key=lambda j:(len(C[j]),j))
        return ['branch',j,[walk(S|{i}) for i in sorted(C[j])]]
    try:return walk(set())
    except (OverflowError,RecursionError):return None


def check_exclusion(C,target,cost,proof,limit):
    remaining=[limit]
    def walk(S,T):
        remaining[0]-=1;require(remaining[0]>=0 and type(T) is list and T)
        if T[0]=='bound':
            require(len(T)==2 and type(T[1]) is list);return bound(C,S,T[1],cost)>=target
        require(len(T)==3 and T[0]=='branch' and type(T[1]) is int and 0<=T[1]<len(C))
        Q=C[T[1]]; require(Q and not Q&S and type(T[2]) is list and len(T[2])==len(Q))
        return all(walk(S|{i},z) for i,z in zip(sorted(Q),T[2]))
    return walk(set(),proof)


def plan_witnesses(S,A,c,R,U,p):
    W=[]
    for d in maximal(frozenset(S)&u for u in U):
        keep=[i for i in S if i not in d];w=sc.relation(A+[R[i] for i in keep],c,p);require(w is not None)
        W.append({'removed':sorted(d),'coefficients':w})
    return W


def subproblem(q,S,cost):
    return {**{k:q[k] for k in ('p','A','b','c')},'R':[q['R'][i] for i in S],
            'cost':[cost[i] for i in S],'max_size':q.get('max_size',64),'work_limit':q.get('work_limit',20000)}


def plan(q):
    p,A,b,c,R,F,cost,work,size=parse(q); U,pairs=unions(F); n=len(c)
    x=solve(A,b,n,p)
    if x is None:
        w=sc.relation([r+[y] for r,y in zip(A,b)],[0]*n+[1],p);require(w is not None)
        return {'status':'inconsistent','coefficients':w}
    target,ids,rows,small=compress(p,A,c,R,U,cost)
    bad=missing(ids,rows,U,target,p)
    if bad is not None:
        u=U[bad];h=sc.direction(p,A,[r for i,r in enumerate(R) if i not in u],c);z=[(a+d)%p for a,d in zip(x,h)]
        s,t=pairs[u];Y=[dot(r,z if i in s else x,p) for i,r in enumerate(R)]
        return {'status':'impossible','models':[x,z],'report':Y,'masks':[sorted(s),sorted(t)]}
    def record(S,lower,optimal,extra):
        S=sorted(S);return {'status':'optimal' if optimal else 'bounded','indices':S,'cost':sum(cost[i] for i in S),
              'lower':lower,'upper':len(S),'cardinality_optimal':lower==len(S),'premise_model':x,
              'witnesses':plan_witnesses(S,A,c,R,U,p),'representatives':ids,**extra}
    if not any(target):return record([],0,True,{'method':'cuts','cuts':[],'packing':[],'exclusion':['bound',[]]})
    # If survivor constraints are disjoint, the total optimum is the sum of
    # their independent optima (including cost and deterministic index tie).
    if sum(map(len,small))==len(set(i for S in small for i in S)):
        subs=[sc.plan(**subproblem(q,S,cost)) for S in small]
        require(all(z['status'] in ('optimal','bounded') for z in subs))
        I=[S[i] for S,z in zip(small,subs) for i in z['indices']]
        return record(I,sum(z['lower'] for z in subs),all(z['status']=='optimal' for z in subs),{'method':'separable','subplans':subs})
    # Construct a feasible upper bound from one basis per minimal survivor set.
    upper=set()
    for S in small:
        a=sc.feasible(p,target,list(S),[rows[i] for i in S],cost);require(a is not None);upper.update(a)
    # Safe deletion from the constructive upper bound only, not the catalogue.
    for i in sorted(upper,key=lambda i:(cost[i],i),reverse=True):
        if missing(upper-{i},rows,U,target,p) is None:upper.remove(i)
    C=[];cuts=[];budget=[work];optimal=False;proof=None
    while len(C)<MAX_CUTS and budget[0]>0:
        S,done=hitting(C,upper,cost,budget);bad=missing(S,rows,U,target,p)
        if bad is None:
            if key(S,cost)<key(upper,cost):upper=set(S)
            if done:
                proof=exclusion(C,key(upper,cost),cost,work)
                optimal=proof is not None
            break
        u=U[bad]; h=sc.direction(p,A,[R[i] for i in S if i not in u],c)
        cut={i for i in ids if i not in u and dot(R[i],h,p)}
        require(cut and not cut&set(S) and cut not in C)
        C.append(cut);cuts.append({'union':bad,'direction':h})
        if not done:break
    P=pack(C,set());lower=len(upper) if optimal else len(P)
    return record(upper,lower,optimal,{'method':'cuts','cuts':cuts,'packing':P,'exclusion':proof})


def residue(x,p):return type(x) is int and 0<=x<p

def vector(x,n,p):return type(x) is list and len(x)==n and all(residue(z,p) for z in x)

def combination(rows,w,target,p):
    return vector(w,len(rows),p) and all(sum(v*r[j] for v,r in zip(w,rows))%p==t%p for j,t in enumerate(target))

def model(A,b,x,n,p):return vector(x,n,p) and all(dot(r,x,p)==v%p for r,v in zip(A,b))

def compatible_model(q,x,I,Y,F,mask=None):
    p,A,b,c,R=q['p'],q['A'],q['b'],q['c'],q['R']
    if not model(A,b,x,len(c),p):return False
    diff={i for i,y in zip(I,Y) if dot(R[i],x,p)!=y%p}
    return any(diff<=s for s in F) if mask is None else frozenset(mask) in F and diff<=set(mask)


def indices_ok(S,n,ordered=True):
    return type(S) is list and all(type(i) is int and 0<=i<n for i in S) and len(set(S))==len(S) and (not ordered or S==sorted(S))


def verify_plan(q,Z):
    """Check witnesses and a finite exclusion tree; does not call plan/hitting.
    Separable subproblems use the existing independent exact-plan replay.
    """
    try:
        p,A,b,c,R,F,cost,work,size=parse(q);U,_=unions(F);n=len(c)
        require(type(Z) is dict)
        st=Z['status']
        if st=='inconsistent':
            w=Z['coefficients'];return set(Z)=={'status','coefficients'} and combination(A,w,[0]*n,p) and dot(w,b,p)==1
        if st=='impossible':
            require(set(Z)=={'status','models','report','masks'} and type(Z['models']) is list and len(Z['models'])==2 and type(Z['masks']) is list and len(Z['masks'])==2 and vector(Z['report'],len(R),p))
            I=list(range(len(R)));a,d=Z['models']
            return all(indices_ok(s,len(R)) and compatible_model(q,x,I,Z['report'],F,s) for x,s in zip(Z['models'],Z['masks'])) and dot(c,a,p)!=dot(c,d,p)
        require(st in ('optimal','bounded'))
        S=Z['indices'];require(indices_ok(S,len(R)) and model(A,b,Z['premise_model'],n,p))
        require(type(Z['cost']) is int and Z['cost']==sum(cost[i] for i in S) and type(Z['upper']) is int and Z['upper']==len(S) and type(Z['lower']) is int and 0<=Z['lower']<=len(S) and type(Z['cardinality_optimal']) is bool and Z['cardinality_optimal']==(Z['lower']==len(S)))
        W=Z['witnesses'];D=maximal(frozenset(S)&u for u in U)
        require(type(W) is list and len(W)==len(D))
        for d,w in zip(D,W):
            require(set(w)=={'removed','coefficients'} and indices_ok(w['removed'],len(R)) and w['removed']==sorted(d) and combination(A+[R[i] for i in S if i not in d],w['coefficients'],c,p))
        target,ids,rows,small=compress(p,A,c,R,U,cost)
        require(indices_ok(Z['representatives'],len(R)) and Z['representatives']==ids and set(S)<=set(ids))
        common={'status','indices','cost','lower','upper','cardinality_optimal','premise_model','witnesses','representatives','method'}
        if Z['method']=='separable':
            require(set(Z)==common|{'subplans'} and sum(map(len,small))==len(set(i for s in small for i in s)))
            subs=Z['subplans'];require(type(subs) is list and len(subs)==len(small))
            require(all(z['status'] in ('optimal','bounded') and sc.verify(subproblem(q,s,cost),z) for s,z in zip(small,subs)))
            return S==sorted(s[i] for s,z in zip(small,subs) for i in z['indices']) and Z['lower']==sum(z['lower'] for z in subs) and (st=='optimal')==all(z['status']=='optimal' for z in subs)
        require(Z['method']=='cuts' and set(Z)==common|{'cuts','packing','exclusion'})
        C=[]; require(type(Z['cuts']) is list and len(Z['cuts'])<=MAX_CUTS)
        for t in Z['cuts']:
            require(type(t) is dict and set(t)=={'union','direction'} and type(t['union']) is int and 0<=t['union']<len(U))
            h=t['direction'];require(vector(h,n,p) and all(dot(r,h,p)==0 for r in A) and dot(c,h,p)==1)
            u=U[t['union']];Q={i for i in ids if i not in u and dot(R[i],h,p)}; require(Q and Q not in C and Q&set(S));C.append(Q)
        P=Z['packing'];require(type(P) is list); lower=bound(C,set(),P,cost)[0]
        if st=='bounded':return Z['exclusion'] is None and Z['lower']==lower
        return Z['lower']==len(S) and Z['exclusion'] is not None and check_exclusion(C,key(S,cost),cost,Z['exclusion'],max(1,work))
    except (ValueError,TypeError,KeyError,IndexError,AssertionError,ArithmeticError,AttributeError,RecursionError):return False


def parse_report(req):
    require(type(req) is dict and set(req)=={'problem','indices','y'})
    q,I,Y=req['problem'],req['indices'],req['y'];p,A,b,c,R,F,cost,work,size=parse(q)
    require(indices_ok(I,len(R),False) and type(Y) is list and len(Y)==len(I) and all(type(y) is int for y in Y))
    return q,I,Y,p,A,b,c,R,F,maximal(frozenset(I)&s for s in F)


def decode(req):
    q,I,Y,p,A,b,c,R,F,D=parse_report(req);n=len(c);W=[];models={}
    def add(x,d):
        v=dot(c,x,p);s=next(s for s in F if d<=s);models[v]={'state':x,'value':v,'mask':sorted(s)}
    for d in D:
        B=A+[R[i] for i in I if i not in d];v=b+[y for i,y in zip(I,Y) if i not in d]
        x=solve(B,v,n,p)
        if x is None:
            w=sc.relation([r+[y] for r,y in zip(B,v)],[0]*n+[1],p);require(w is not None)
            W.append({'mask':sorted(d),'kind':'conflict','coefficients':w});continue
        add(x,d);w=sc.relation(B,c,p)
        if w is None:
            h=sc.direction(p,B,[],c);add([(a+z)%p for a,z in zip(x,h)],d)
        else:W.append({'mask':sorted(d),'kind':'value','coefficients':w})
        if len(models)>1:return {'status':'ambiguous','models':list(models.values())[:2]}
    if not models:return {'status':'incompatible','branches':W}
    m=next(iter(models.values()));return {'status':'identified','value':m['value'],'model':m,'branches':W}


def verify_decode(req,Z):
    try:
        q,I,Y,p,A,b,c,R,F,D=parse_report(req);n=len(c);require(type(Z) is dict)
        st=Z['status']
        def witness(m):
            return type(m) is dict and set(m)=={'state','value','mask'} and residue(m['value'],p) and indices_ok(m['mask'],len(R)) and compatible_model(q,m['state'],I,Y,F,m['mask']) and dot(c,m['state'],p)==m['value']
        if st=='ambiguous':
            M=Z['models'];return set(Z)=={'status','models'} and type(M) is list and len(M)==2 and all(witness(m) for m in M) and M[0]['value']!=M[1]['value']
        if st=='identified':require(set(Z)=={'status','value','model','branches'} and residue(Z['value'],p) and witness(Z['model']) and Z['value']==Z['model']['value'])
        else:require(st=='incompatible' and set(Z)=={'status','branches'})
        W=Z['branches'];require(type(W) is list and len(W)==len(D));count=0
        for d,w in zip(D,W):
            require(set(w)=={'mask','kind','coefficients'} and indices_ok(w['mask'],len(R)) and w['mask']==sorted(d))
            B=A+[R[i] for i in I if i not in d];v=b+[y for i,y in zip(I,Y) if i not in d];a=w['coefficients']
            if w['kind']=='conflict':require(combination(B,a,[0]*n,p) and dot(a,v,p)==1)
            else:require(w['kind']=='value' and st=='identified' and combination(B,a,c,p) and dot(a,v,p)==Z['value']);count+=1
        return count>0 if st=='identified' else count==0
    except (ValueError,TypeError,KeyError,IndexError,AssertionError,ArithmeticError,AttributeError,RecursionError):return False
