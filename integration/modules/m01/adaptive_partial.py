"""Optimal cost for independent coordinates with incomplete source coverage.
One slot per available (coordinate, source) pair; each coordinate has its own
positive cost, independent of source. One global budget of arbitrary faulty
sources. No common-cause expansion, mixed forms, or continuous noise.
"""
from collections import Counter
import json
import adaptive_repeats as ar


def require(ok):
    if not ok: raise ValueError('invalid partial-source model or transcript')


def parse(q):
    keys={'p','A','b','c','R','cost','errors','sources'}
    require(type(q) is dict and keys<=set(q)<=keys|{'history'})
    # Use the established affine parser with no implied observed slots.
    base={k:q[k] for k in keys-{'sources'}}
    base['fault_model']='complete_sources'
    p,A,b,c,R,w,e,_,_=ar.parse(base)
    S=q['sources'];k=len(R)
    require(type(S) is list and len(S)==k and all(type(s) is list and all(type(j) is int and 0<=j<=10**9 for j in s) and len(set(s))==len(s) for s in S))
    require(sum(map(len,S))<=4096)
    S=[sorted(s) for s in S]; H=q.get('history',[])
    require(type(H) is list and len(H)<=sum(map(len,S)) and all(type(r) is list and len(r)==3 and all(type(v) is int for v in r) and 0<=r[0]<k and r[1] in S[r[0]] and 0<=r[2]<p for r in H))
    return base,p,A,b,c,R,w,e,S,H


def dot(a,b,p):return sum(u*v for u,v in zip(a,b))%p


def replay(S,w,e,H,order,offset,mu,p):
    """Replay the descending-cost policy. A source may be excluded only on proof."""
    bad=set(); known=[]; pos=0; used=0; partial=[]; status='identified'; nxt=None
    for i in order:
        E=e-len(bad); bag=Counter();seen=[]
        for s in S[i]:
            if s in bad:continue
            if pos==len(H):
                status='awaiting';nxt=[i,s];break
            require(H[pos][:2]==[i,s]);y=H[pos][2];pos+=1;used+=w[i];seen.append((s,y));bag[y]+=1
            if len(seen)-max(bag.values())>E:
                status='incompatible';break
            if bag[y]>E:
                known.append([i,y]);bad.update(j for j,v in seen if v!=y);break
        else: raise ValueError('unreachable exhaustion under adequate coverage')
        if status!='identified':partial=seen;break
    require(pos==len(H))
    need=len(bad)+len(partial)-max(Counter(v for _,v in partial).values(),default=0)
    return {'status':status,'confirmed':known,'excluded_sources':sorted(bad),'remaining_errors':e-len(bad),'next_slot':nxt,'spent':used,'mismatch_lower':need,'value':(offset+sum(mu[i]*v for i,v in known))%p if status=='identified' else None}


def check_replay(S,w,e,H,order,offset,mu,p):
    """Independent block checker: uses counts over prefix slices, not scheduler."""
    bad=set();known=[];pos=0;status='identified';nxt=None;extra=0
    for i in order:
        E=e-len(bad);available=[s for s in S[i] if s not in bad];done=False
        for length in range(len(available)+1):
            require(pos+length<=len(H))
            block=H[pos:pos+length]
            require([r[:2] for r in block]==[[i,s] for s in available[:length]])
            vals=[r[2] for r in block];high=max((vals.count(v) for v in set(vals)),default=0)
            extra=length-high
            if extra>E:
                status='incompatible';pos+=length;done=True;break
            if high>E:
                wins=[v for v in set(vals) if vals.count(v)>E];require(len(wins)==1)
                win=wins[0];known.append([i,win]);bad.update(r[1] for r in block if r[2]!=win)
                pos+=length;extra=0;done=True;break
            if pos+length==len(H):
                require(length<len(available));status='awaiting';nxt=[i,available[length]];pos+=length;done=True;break
        require(done)
        if status!='identified':break
    require(pos==len(H))
    return {'status':status,'confirmed':known,'excluded_sources':sorted(bad),'remaining_errors':e-len(bad),'next_slot':nxt,'spent':sum(w[i] for i,s,y in H),'mismatch_lower':len(bad)+extra,'value':(offset+sum(mu[i]*v for i,v in known))%p if status=='identified' else None}


def plan(q):
    base,p,A,b,c,R,w,e,S,H=parse(q)
    a=ar.plan(base); assert ar.verify(base,a)
    # The affine proof (and arithmetic optimum for a virtual complete grid) is
    # reused only after checking actual coverage. It is not a plan for this input.
    short=next((i for i,s in enumerate(S) if len(s)<2*e+1),None)
    if short is not None:
        require(not H)
        x=a['origin'];z=[(u+v)%p for u,v in zip(x,a['directions'][short])]
        left=S[short][:e];right=S[short][e:]
        report=[[i,s,dot(r,z if i==short and s in left else x,p)] for i,r in enumerate(R) for s in S[i]]
        return {'kind':'impossible_partial_coverage','coordinate':short,'models':[x,z],'faults':[left,right],'report':report}
    return {'kind':'optimal_partial_source_policy','affine':a,'coverage':list(map(len,S)),
            'fixed_cost':a['fixed_cost'],'minimum_worst':a['minimum_worst'],
            'progress':replay(S,w,e,H,a['order'],a['offset'],a['reading_multipliers'],p)}


def verify(q,C):
    try:
        base,p,A,b,c,R,w,e,S,H=parse(q);n=len(c)
        require(type(C) is dict)
        if C.get('kind')=='impossible_partial_coverage':
            require(not H and set(C)=={'kind','coordinate','models','faults','report'})
            i=C['coordinate'];require(type(i) is int and 0<=i<len(R) and len(S[i])<2*e+1)
            X,F,Y=C['models'],C['faults'],C['report'];require(type(X) is list and len(X)==2 and type(F) is list and len(F)==2 and type(Y) is list)
            require(all(type(x) is list and len(x)==n and all(type(v) is int and 0<=v<p for v in x) and all(dot(r,x,p)==v%p for r,v in zip(A,b)) for x in X))
            require(dot(c,X[0],p)!=dot(c,X[1],p))
            actual=set(s for ss in S for s in ss)
            require(all(type(f) is list and len(f)<=e and all(type(s) is int and s in actual for s in f) and len(set(f))==len(f) for f in F))
            slots=[(j,s) for j,ss in enumerate(S) for s in ss]
            require(len(Y)==len(slots) and all(type(r) is list and len(r)==3 and all(type(v) is int for v in r) and tuple(r[:2])==slot and 0<=r[2]<p for r,slot in zip(Y,slots)))
            return all(s in f or dot(R[j],x,p)==v for x,f in zip(X,F) for j,s,v in Y)
        require(C.get('kind')=='optimal_partial_source_policy' and set(C)=={'kind','affine','coverage','fixed_cost','minimum_worst','progress'} and all(len(s)>=2*e+1 for s in S))
        a=C['affine'];require(ar.verify(base,a))
        expected={'coverage':list(map(len,S)),'fixed_cost':a['fixed_cost'],'minimum_worst':a['minimum_worst'],
                  'progress':check_replay(S,w,e,H,a['order'],a['offset'],a['reading_multipliers'],p)}
        return all(json.dumps(C[k],sort_keys=True,allow_nan=False)==json.dumps(v,sort_keys=True,allow_nan=False) for k,v in expected.items())
    except (ValueError,TypeError,KeyError,IndexError,AssertionError,StopIteration):return False
