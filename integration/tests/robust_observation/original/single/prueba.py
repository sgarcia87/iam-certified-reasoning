from itertools import combinations, product
from collections import Counter
import json, random
from robusto import plan, compatible

def dot(a,b,p):
    return sum(x*y for x,y in zip(a,b))%p

def sig(R,x,p):
    return tuple(dot(r,x,p) for r in R)

def verify(p,A,b,c,R,t,z):
    if z['status']=='imposible':
        pair=z['collision']; x,y=pair['x'],pair['x2']
        assert sig(A,x,p)==sig(A,y,p)==tuple(b) and dot(c,x,p)!=dot(c,y,p)
        assert sum(a!=b for a,b in zip(sig(R,x,p),sig(R,y,p)))<=2*t
    elif z['status']=='plan':
        S=z['indices']; omissions=list(combinations(S,min(2*t,len(S))))
        assert [tuple(w['omitted']) for w in z['witnesses']]==omissions
        for w in z['witnesses']:
            rows=A+[R[i] for i in S if i not in w['omitted']]; coeff=w['coefficients']
            assert len(coeff)==len(rows)
            assert all(sum(a*r[j] for a,r in zip(coeff,rows))%p==c[j]%p for j in range(len(c)))

rng=random.Random(6061739); counts=Counter(); decode_counts=Counter()
for k in range(800):
    p=rng.choice([2,3,5,7]);d=rng.randrange(1,4); vec=lambda:[rng.randrange(p) for _ in range(d)]
    A=[vec() for _ in range(rng.randrange(4))]; X=vec(); b=list(sig(A,X,p))
    if k%11==0 and A: b[0]=(b[0]+1)%p
    c=vec();R=[vec() for _ in range(rng.randrange(8))];w=[rng.randrange(8) for r in R];t=k%3
    states=[x for x in product(range(p),repeat=d) if sig(A,x,p)==tuple(b)]
    reps={(dot(c,x,p),sig(R,x,p)) for x in states}
    conflicts=set()
    for (v,s),(u,h) in combinations(reps,2):
        if v!=u:conflicts.add(sum(1<<j for j,(a,b0) in enumerate(zip(s,h)) if a!=b0))
    best=None
    for size in range(len(R)+1):
        options=[(sum(w[j] for j in S),list(S)) for S in combinations(range(len(R)),size) if all((g&sum(1<<j for j in S)).bit_count()>2*t for g in conflicts)]
        if options:best=min(options);break
    z=plan(p,A,b,c,R,t,w); verify(p,A,b,c,R,t,z)
    expected='inconsistente' if not states else 'imposible' if best is None else 'plan'
    assert z['status']==expected
    if expected=='plan':assert (z['cost'],z['indices'])==best
    counts[f'{t}/{expected}']+=1
    for j in range(3):
        y=[rng.randrange(p) for r in R] if j==0 or not states else list(sig(R,rng.choice(states),p))
        if j==2 and y:
            i=rng.randrange(len(y));y[i]=(y[i]+1)%p
        vals={v for v,s in reps if sum(a!=b for a,b in zip(s,y))<=t}
        got=compatible(p,A,b,c,R,y,t)
        expected='incompatible' if not vals else 'identificado' if len(vals)==1 else 'ambiguo'
        assert got['status']==expected
        if expected=='identificado':assert vals=={got['value']}
        if expected=='ambiguo':
            for v,x in got['models'].items():
                assert dot(c,x,p)==v and sig(A,x,p)==tuple(b) and sum(a!=b for a,b in zip(sig(R,x,p),y))<=t
        decode_counts[expected]+=1
p=19;c=[0,1];R=[[10,-1],[-1,0],[1,1],[1,2]]
exact=plan(p,[],[],c,R,0);extra=plan(p,[],[],c,R,1); verify(p,[],[],c,R,1,extra)
assert len(exact['indices'])==2 and len(extra['indices'])==4
candidates=list(product(range(p),repeat=2))
test_count=0
for x in candidates:
    y=list(sig(R,x,p))
    for j in range(4):
        for delta in range(1,p):
            bad=list(y);bad[j]=(bad[j]+delta)%p
            a=compatible(p,[],[],c,R,bad,1)
            assert a['status']=='identificado' and a['value']==x[1]
            test_count+=1
example_y=[9,17,14,5]
example=compatible(p,[],[],c,R,example_y,1)
assert example['value']==11
breaks=plan(p,[],[],c,R[:3],1)
x,y=[breaks['collision'][k] for k in ('x','x2')]
verify(p,[],[],c,R[:3],1,breaks)
s=list(sig(R[:3],x,p));h=list(sig(R[:3],y,p))
j=next(j for j in range(3) if s[j]!=h[j]);s[j]=h[j]
collision=compatible(p,[],[],c,R[:3],s,1)
assert collision['status']=='ambiguo'
repeat_rows=[[0,1]]*3
assert len(plan(19,[],[],[0,1],repeat_rows,1)['indices'])==3
assert plan(19,[],[],[0,1],repeat_rows[:1],1)['status']=='imposible'
assert compatible(19,[],[],[0,1],repeat_rows,[11,4,11],1)['value']==11
print(json.dumps(dict(independent_repeat_test=True,plan_tests=sum(counts.values()),plan_categories=counts,transcript_tests=sum(decode_counts.values()),transcript_categories=decode_counts,all_single_faults_F19=test_count,exact_plan=exact['indices'],robust_plan=extra['indices'],example_input=example_y,example_output=example,ambiguous_three_readings=dict(received=s,result=collision)),ensure_ascii=False,indent=2))
