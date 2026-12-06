"""Exact worst-case cost for replicated independent affine coordinates.
Either an error budget over individual slots, or a budget of entire bad sources
in a COMPLETE grid (every source supplies every coordinate, same cost per coord).
Not an optimizer for arbitrary catalogues or overlapping common causes.
"""
from collections import Counter
from math import isqrt
import json
from dot_fault_linear import solve
from scalable import relation

MODELS=('individual_substitutions','complete_sources')

def require(ok):
    if not ok: raise ValueError('unsupported repeated-coordinate model or transcript')

def dot(a,b,p):
    return sum(x*y for x,y in zip(a,b))%p

def parse(q):
    keys={'p','A','b','c','R','cost','errors','fault_model'}
    require(type(q) is dict and keys<=set(q)<=keys|{'history'})
    p,A,b,c,R,w,e,model=(q[k] for k in ('p','A','b','c','R','cost','errors','fault_model'))
    require(type(p) is int and 2<=p<=65521 and all(p%d for d in range(2,isqrt(p)+1)))
    require(type(c) is list and 1<=len(c)<=64 and type(A) is list and type(b) is list and len(A)==len(b)<=256)
    require(type(R) is list and 1<=len(R)<=len(c) and all(type(r) is list and len(r)==len(c) and all(type(x) is int for x in r) for r in A+R+[c]))
    require(all(type(x) is int for x in b) and type(w) is list and len(w)==len(R) and all(type(x) is int and 0<x<=10**12 for x in w))
    require(type(e) is int and 0<=e<=8 and model in MODELS)
    H=q.get('history',[]);K=2*e+1
    require(type(H) is list and len(H)<=K*len(R) and all(type(r) is list and len(r)==3 and all(type(x) is int for x in r) and 0<=r[0]<len(R) and 0<=r[1]<K and 0<=r[2]<p for r in H))
    return p,A,b,c,R,w,e,model,H

def bounds(w,e):
    order=sorted(range(len(w)),key=lambda i:(-w[i],i));S=sum(w);tail=S;diff=[]
    for i in order:
        tail-=w[i];diff.append(w[i]-tail)
    return order,diff,(2*e+1)*S,(e+1)*S+e*max(diff)

def progress(p,w,e,model,H,order,offset,mu):
    K=2*e+1;excluded=set();E=e;counts=Counter();slots=[];confirmed=[];i=0;spent=0;status='awaiting'
    def next_slot():
        if status!='awaiting':return None
        return [order[i],next(s for s in range(K) if s not in excluded and all(s!=a for a,_ in slots))]
    for j,s,y in H:
        require(next_slot()==[j,s]);spent+=w[j];slots.append((s,y));counts[y]+=1
        if len(slots)-max(counts.values())>E:
            status='incompatible';continue
        if counts[y]>E:
            bad=[a for a,v in slots if v!=y];E-=len(bad)
            if model=='complete_sources':excluded.update(bad)
            confirmed.append([j,y]);i+=1;slots=[];counts.clear()
            if i==len(order):status='identified'
    lower=e-E+len(slots)-max(counts.values(),default=0)
    return {'status':status,'confirmed':confirmed,'remaining_errors':E,'excluded_sources':sorted(excluded),'next_slot':next_slot(),'spent':spent,'mismatch_lower':lower,'value':(offset+sum(mu[j]*v for j,v in confirmed))%p if status=='identified' else None}

def plan(q):
    p,A,b,c,R,w,e,model,H=parse(q);n=len(c);k=len(R)
    x=solve(A,b,n,p);require(x is not None)
    # Right-inverse directions show that every vector of reports is possible
    # before errors, even conditional on the trusted premises A*x=b.
    D=[]
    for i in range(k):
        h=solve(A+R,[0]*len(A)+[int(i==j) for j in range(k)],n,p);require(h is not None);D.append(h)
    coef=relation(A+R,c,p);require(coef is not None)
    lam,mu=coef[:len(A)],coef[len(A):];require(all(mu))
    offset=dot(lam,b,p);order,diff,fixed,optimal=bounds(w,e)
    return {'kind':'optimal_repeated_coordinates','origin':x,'directions':D,'premise_multipliers':lam,'reading_multipliers':mu,'offset':offset,'order':order,'suffix_differences':diff,'fixed_cost':fixed,'minimum_worst':optimal,'progress':progress(p,w,e,model,H,order,offset,mu)}

def replay_check(p,w,e,model,H,order,offset,mu):
    """Independent block replay. Never invokes the generator or its scheduler."""
    K=2*e+1;pos=0;faults=set();known=[];used=0;status='identified';next_slot=None;extra=0
    for i in order:
        E=e-used;available=[s for s in range(K) if s not in faults];bag=[];win=None
        for s in available:
            if pos==len(H):
                status='awaiting';next_slot=[i,s];break
            require(H[pos][:2]==[i,s]);bag.append(H[pos][2]);pos+=1
            # A max-count choice minimizes disagreements in this block.
            frequencies=[bag.count(v) for v in set(bag)]
            high=max(frequencies,default=0);extra=len(bag)-high
            if extra>E:status='incompatible';break
            winners=[v for v in set(bag) if bag.count(v)>=E+1]
            if winners:
                require(len(winners)==1);win=winners[0];break
        if status in ('incompatible','awaiting'):break
        require(win is not None)
        known.append([i,win]);used+=sum(v!=win for v in bag)
        if model=='complete_sources':faults.update(s for s,v in zip(available,bag) if v!=win)
        extra=0
    require(pos==len(H))
    return {'status':status,'confirmed':known,'remaining_errors':e-used,'excluded_sources':sorted(faults),'next_slot':next_slot,'spent':sum(w[i] for i,s,y in H),'mismatch_lower':used+extra,'value':(offset+sum(mu[i]*v for i,v in known))%p if status=='identified' else None}

def verify(q,C):
    try:
        p,A,b,c,R,w,e,model,H=parse(q);n=len(c);k=len(R)
        if type(C) is not dict or set(C)!={'kind','origin','directions','premise_multipliers','reading_multipliers','offset','order','suffix_differences','fixed_cost','minimum_worst','progress'} or C['kind']!='optimal_repeated_coordinates':return False
        def vec(z,n):return type(z) is list and len(z)==n and all(type(v) is int and 0<=v<p for v in z)
        x,D,lam,mu=(C[v] for v in ('origin','directions','premise_multipliers','reading_multipliers'))
        if not (vec(x,n) and type(D) is list and len(D)==k and all(vec(h,n) for h in D) and vec(lam,len(A)) and vec(mu,k) and all(mu)):return False
        if any(dot(a,x,p)!=v%p for a,v in zip(A,b)):return False
        for i,h in enumerate(D):
            if any(dot(a,h,p) for a in A) or [dot(r,h,p) for r in R]!=[int(i==j) for j in range(k)]:return False
        if [sum(m*r[j] for m,r in zip(lam+mu,A+R))%p for j in range(n)]!=[v%p for v in c]:return False
        order=sorted(range(k),key=lambda j:(-w[j],j));d=[w[i]-sum(w[j] for j in order[s+1:]) for s,i in enumerate(order)]
        offset=dot(lam,b,p);wanted={'offset':offset,'order':order,'suffix_differences':d,'fixed_cost':(2*e+1)*sum(w),'minimum_worst':(e+1)*sum(w)+e*max(d),'progress':replay_check(p,w,e,model,H,order,offset,mu)}
        return all(json.dumps(C[key],sort_keys=True,allow_nan=False)==json.dumps(val,sort_keys=True,allow_nan=False) for key,val in wanted.items())
    except (ValueError,TypeError,KeyError,IndexError,StopIteration,AssertionError):return False
