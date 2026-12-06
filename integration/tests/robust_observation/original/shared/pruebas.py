from itertools import product,combinations
from collections import Counter
import json,random
from fuentes import analyze,decode

def dot(a,b,p):
    return sum(x*y for x,y in zip(a,b))%p

def read(R,x,p):
    return tuple(dot(r,x,p) for r in R)

def output_valid(R,x,indices,y,F,p):
    differ={i for i,j in zip(indices,y) if dot(R[i],x,p)!=j%p}
    return any(differ<=M for M in F)

def verify_plan_cert(z,p,A,b,c,R,F):
    S=z['indices']
    D=[set(w['removed']) for w in z['witnesses']]
    if not all(any((f|g)&set(S)<=d for d in D) for f in F for g in F):return False
    if not all(any(d<=(f|g)&set(S) for f in F for g in F) for d in D):return False
    for d,w in zip(D,z['witnesses']):
        rows=A+[R[i] for i in S if i not in d]
        l=w['coefficients']
        if len(l)!=len(rows) or any(dot(l,[r[j] for r in rows],p)!=v%p for j,v in enumerate(c)):return False
    return True

def verify_decoder(z,p,A,b,c,R,F,I,Y):
    Q=set(I)
    if z['status']=='ambiguo':
        return len(z['models'])==2 and all(read(A,x,p)==tuple(b) and dot(c,x,p)==v and output_valid(R,x,I,Y,F,p) for v,x in z['models'].items())
    if not all(any(f&Q<=set(w['mask']) for w in z['branches']) for f in F):return False
    if not all(any(set(w['mask'])<=f&Q for f in F) for w in z['branches']):return False
    valid=0
    for w in z['branches']:
        keep=[(R[i],v) for i,v in zip(I,Y) if i not in w['mask']]
        rows=A+[r for r,v in keep]; targets=b+[v for r,v in keep]; l=w['coefficients']
        if len(l)!=len(rows):return False
        coeff=[dot(l,[r[j] for r in rows],p) for j in range(len(c))]
        val=dot(l,targets,p)
        if w['kind']=='value':
            if z['status']!='identificado' or val!=z['value'] or coeff!=[v%p for v in c]:return False
            valid+=1
        elif w['kind']!='conflict' or any(coeff) or not val:return False
    return (valid>0 and read(A,z['model'],p)==tuple(b) and dot(c,z['model'],p)==z['value'] and output_valid(R,z['model'],I,Y,F,p)) if z['status']=='identificado' else not valid

rng=random.Random(6061742)
opt=Counter();dec=Counter()
for j in range(600):
    p=rng.choice([2,3,5,7]);n=rng.randrange(1,4);N=rng.randrange(8)
    vec=lambda:[rng.randrange(p) for _ in range(n)]
    A=[vec() for _ in range(rng.randrange(4))];x=vec();b=list(read(A,x,p))
    if A and j%13==0:b[0]=(b[0]+1)%p
    c=vec(); R=[vec() for _ in range(N)];cost=[rng.randrange(7) for _ in R]
    F=[set()]+[{i for i in range(N) if rng.random()<.4} for _ in range(rng.randrange(1,5))]
    states=[x for x in product(range(p),repeat=n) if read(A,x,p)==tuple(b)]
    reps={(dot(c,x,p),read(R,x,p)) for x in states}
    pairs={frozenset(i for i,(l,r) in enumerate(zip(s,t)) if l!=r) for (a,s),(b0,t) in combinations(reps,2) if a!=b0}
    bad=[S for S in pairs]
    wanted=None
    for k in range(N+1):
        good=[(sum(cost[i] for i in S),list(S)) for S in combinations(range(N),k)
              if not any((set(S)&H)<=f|g for H in bad for f in F for g in F)]
        if good:wanted=min(good);break
    z=analyze(p,A,b,c,R,F,cost)
    expect='inconsistente' if not states else 'imposible' if wanted is None else 'optimo'
    assert z['status']==expect,(z,expect)
    opt[expect]+=1
    if expect=='optimo':
        assert (z['cost'],z['indices'])==wanted and verify_plan_cert(z,p,A,b,c,R,F)
    elif expect=='imposible':
        x,x2=z['models']; I=z['indices']; Y=z['report']
        assert all(read(A,t,p)==tuple(b) and output_valid(R,t,I,Y,F,p) for t in (x,x2)) and dot(c,x,p)!=dot(c,x2,p)
    else:
        l=z['coefficients'];assert all(dot(l,[r[i] for r in A],p)==0 for i in range(n)) and dot(l,b,p)==1
    for k in range(3):
        I=[i for i in range(N) if rng.random()<.75]
        y=[rng.randrange(p) for _ in I]
        if states and k:
            x=rng.choice(states);f=rng.choice(F)
            y=[rng.randrange(p) if i in f and k==2 else dot(R[i],x,p) for i in I]
        M={dot(c,x,p) for x in states if output_valid(R,x,I,y,F,p)}
        z=decode(p,A,b,c,R,F,I,y)
        expect='incompatible' if not M else 'identificado' if len(M)==1 else 'ambiguo'
        assert z['status']==expect and verify_decoder(z,p,A,b,c,R,F,I,y),(j,k,p,A,b,c,R,F,I,y,expect,z)
        if len(M)==1: assert M=={z['value']}
        dec[expect]+=1

p=19;c=[0,1]
R=[[10,-1],[-1,0],[1,1],[1,2],[1,3],[1,4]]
F=[{0,1},{2,3},{4,5}];I=list(range(6))
z=analyze(p,[],[],c,R,F); assert len(z['indices'])==6 and verify_plan_cert(z,p,[],[],c,R,F)
bad=analyze(p,[],[],c,R[:4],[{0,1},{2,3}]);assert bad['status']=='imposible'
common=analyze(p,[],[],c,R,F+[{0,1,2,3}]);assert common['status']=='imposible'
base=[2,11]; y=list(read(R,base,p)); y[0]=4; y[1]=5
example=decode(p,[],[],c,R,F,I,y)
assert example['value']==11 and verify_decoder(example,p,[],[],c,R,F,I,y)
count=0
for f in F:
    for a,b in product(range(p),repeat=2):
        bad_y=list(read(R,base,p))
        for i,v in zip(sorted(f),[a,b]):bad_y[i]=v
        z1=decode(p,[],[],c,R,F,I,bad_y); assert z1['value']==11
        count+=1
for x in product(range(p),repeat=2):
    for f in F:
        bad_y=list(read(R,x,p))
        for i in f:bad_y[i]=(bad_y[i]+i+1)%p
        z1=decode(p,[],[],c,R,F,I,bad_y); assert z1['value']==x[1]
        count+=1
large=analyze(19,[],[],[1,0],[[1,0],[0,1]]*48,[set(range(i,96,3)) for i in range(3)])
assert large['status']=='factible' and verify_plan_cert(large,19,[],[],[1,0],[[1,0],[0,1]]*48,[set(range(i,96,3)) for i in range(3)])
print(json.dumps(dict(plan_tests=sum(opt.values()),plans=opt,transcript_tests=sum(dec.values()),transcripts=dec,group_reports_F19=count,minimum_group_plan=z['indices'],failed_four=bad,common_dependency='imposible',example=dict(report=y,value=example['value']),large_plan=96,large_status=large['status']),ensure_ascii=False,indent=2))
