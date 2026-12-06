"""Compile six-sign paired signed histograms to a compact M9 moment model.
The model is exact for any joint law of the signs, not a finite catalogue of laws.
Each auxiliary requires six local atoms: (central sum, auxiliary sign).
"""
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'m9'))
from certificates import fault_cases, union_intervals, verify_faults, q

CATEGORIES=list(product((-2,0,2),(-1,1)))
BINS=(-3,-1,1,3)

def validate(reports,causes,budget,m):
    if type(m) is not int or not 1<=m<=4:raise ValueError('1..4 auxiliaries for Q12')
    if len(reports)>12 or len(causes)>10:raise ValueError('M9 limits')
    for key,H in reports.items():
        if type(key) is not int or key not in range(2*m) or len(H)!=4:raise ValueError('report')
        for l,h in H:
            if not 0<=q(l)<=q(h)<=1:raise ValueError('interval')
    if type(budget) is not int or not 0<=budget<=len(causes):raise ValueError('budget')
    if any(not c or len(set(c))!=len(c) or not set(c)<=set(reports) for c in causes):raise ValueError('cause')

def compile_model(reports,causes,budget,m=3,compact=True):
    validate(reports,causes,budget,m)
    if compact:
        atoms=[(a,c,v) for a in range(m) for c,v in CATEGORIES]
        # z_{a,c,v}=local_probability(c,v)/m; each auxiliary block has mass 1/m.
        target=[1 if c else -1 for a,c,v in atoms]
        base=[{'row':[int(a==j) for a,c,v in atoms],'value':str(Q(1,m))} for j in range(m)]
        for j in range(1,m):
            for k in (-2,0,2):
                base.append({'row':[(int(a==j)-int(a==0))*int(c==k) for a,c,v in atoms],'value':0})
        def row(i,b):
            a=i//2;s=(-1)**i
            return [m*int(j==a and c+s*v==b) for j,c,v in atoms]
    else:
        # Use six actual signs when m=3 or 4; unused auxiliaries are harmless.
        if m>4:raise ValueError('expanded reference capped at 4 auxiliaries')
        atoms=list(product((-1,1),repeat=6));target=[u[0]*u[1] for u in atoms];base=[]
        def row(i,b):return [int(u[0]+u[1]+(-1)**i*u[2+i//2]==b) for u in atoms]
    sources={}
    for i,H in sorted(reports.items()):
        E=[];I=[]
        for b,(l,h) in zip(BINS,H):
            r=row(i,b);l,h=q(l),q(h)
            if l==h:E.append({'row':r,'value':str(l)})
            else:I.append({'row':r,'lo':str(l),'hi':str(h)})
        sources[str(i)]={'equalities':E,'intervals':I}
    return {'base':{'target':target,'equalities':base,'intervals':[]},'sources':sources,'causes':[[str(i) for i in c] for c in causes],'budget':budget}

def lift(x,m):
    """Glue certified local marginals along their common central marginal.
    Mixed central sum is realized by (+1,-1); all original probes depend only
    on the sum, so this loses no observable/target information.
    """
    x=list(map(q,x))[:6*m]
    assert len(x)==6*m and min(x)>=0 and sum(x)==1
    tables=[{k:m*x[6*j+i] for i,k in enumerate(CATEGORIES)} for j in range(m)]
    center={c:sum(tables[0][c,v] for v in (-1,1)) for c in (-2,0,2)}
    assert sum(center.values())==1
    for t in tables:assert all(sum(t[c,v] for v in (-1,1))==z for c,z in center.items())
    law={}
    for c,z in center.items():
        if not z:continue
        pair={-2:(-1,-1),0:(1,-1),2:(1,1)}[c]
        for v in product((-1,1),repeat=m):
            w=z
            for j,a in enumerate(v):w*=tables[j][c,a]/z
            if w:law[pair+v+(1,)*max(0,4-m)]=w
    assert sum(law.values())==1
    return law

def verify_lift(law,reports,dropped,goal):
    assert sum(law.values())==1 and min(law.values())>=0
    assert sum(u[0]*u[1]*w for u,w in law.items())==q(goal)
    for i,H in reports.items():
        if str(i) in dropped:continue
        h=measure(law,i)
        assert all(q(l)<=a<=q(r) for a,(l,r) in zip(h,H))

def measure(law,i):
    h=[Q(0)]*4
    for u,w in law.items():h[(u[0]+u[1]+(-1)**i*u[2+i//2]+3)//2]+=w
    return h

def event_only(reports,causes,budget,m=3):
    """Sharp projection of just the extreme-event probabilities.
    The per-report interval uses normalization and all four input bin bounds,
    but drops the separate bin information (a relaxation of full histograms).
    """
    from itertools import combinations
    validate(reports,causes,budget,m)
    drops={frozenset(x for j in ids for x in causes[j]) for b in range(budget+1) for ids in combinations(range(len(causes)),b)}
    R=[]
    for d in drops:
        H=[(Q(0),Q(1))]*(2*m);ok=True
        for i,v in reports.items():
            if i in d:continue
            l,h=zip(*[(q(a),q(b)) for a,b in v]);lo=max(Q(0),l[0]+l[3],1-h[1]-h[2]);hi=min(Q(1),h[0]+h[3],1-l[1]-l[2]);H[i]=(lo,hi)
            if lo>hi:ok=False;break
        if not ok:continue
        lo=max([Q(0)]+[H[i][0]+H[i+1][0] for i in range(0,2*m,2)])
        hi=min([Q(1)]+[H[i][1]+H[i+1][1] for i in range(0,2*m,2)])
        if lo<=hi:R.append((2*lo-1,2*hi-1))
    return union_intervals(R)

def certify(reports,causes,budget,m=3,compact=True):
    from faults import solve_faults
    model=compile_model(reports,causes,budget,m,compact)
    cert=solve_faults(model)
    if cert['status']=='uncertified':return model,cert,0
    assert verify_faults(model,cert)
    endpoints=0
    if compact:
        for b in cert['branches']:
            r=b['bounds']
            if r['status']=='infeasible':continue
            for direction,val in [('minimum',r['lo']),('maximum',r['hi'])]:
                P=lift(r[direction]['primal'],m)
                verify_lift(P,reports,b['dropped'],val);endpoints+=1
    return model,cert,endpoints

def contains(outer,inner):
    O=[tuple(map(q,r)) for r in outer]
    return all(any(a<=q(c)<=q(d)<=b for a,b in O) for c,d in inner)
