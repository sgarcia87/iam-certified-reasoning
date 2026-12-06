"""Contraste reproducible de seis operaciones de IA_m v0.2.0 y SymPy."""
import argparse, itertools, json, math, random, sys, time
from collections import Counter
from pathlib import Path
from statistics import median
import sympy as sp
from sympy import GF, Matrix, ZZ
from sympy.polys.matrices import DomainMatrix
from sympy.matrices.normalforms import smith_normal_form
from sympy.ntheory.modular import solve_congruence
ap=argparse.ArgumentParser()
ap.add_argument('--base',required=True)
args=ap.parse_args()
base=Path(args.base).resolve()
sys.path[:0]=[str(base/'modules'/x) for x in ('m01','m02','m03','m08')]+[str(base)]
import audit as A
import engine as E
import checker as C
import levantamientos_r as L
import prime_search as P
import prime_verify as V
import iam
rng=random.Random(6061735)
rows=[]
smokes=[]
def put(name,problem,ref,out,check,category=None):
    rows.append(dict(operation=name,problem=problem,sympy=ref,iam=out,certificate_ok=bool(check),category=category))
    if sum(t==name for t,_ in smokes)<4 and check:
        smokes.append((name,problem))

def timed(fn,*a):
    start=time.perf_counter_ns(); res=fn(*a);return res,time.perf_counter_ns()-start

def dot(a,b,p):
    return sum(x*y for x,y in zip(a,b))%p

def sym_solve(a,b,n,p):
    if not a: return [0]*n
    rr,piv=DomainMatrix.from_list([list(row)+[y] for row,y in zip(a,b)],GF(p)).rref()
    if n in piv: return None
    vals=rr.to_list()
    ans=[0]*n
    for i,j in enumerate(piv): ans[j]=int(vals[i][-1])%p
    return ans

def sym_linear(A,b,c,v,p):
    n=len(c);m=len(b)
    x=sym_solve(A,b,n,p)
    if x is None:
        l=sym_solve(list(zip(*A))+[b],[0]*n+[1],m,p)
        return dict(status='inconsistente',lambda_=l)
    l=sym_solve(list(zip(*A)) if A else [[] for _ in c],c,m,p)
    if l is not None:
        val=dot(l,b,p)
        return dict(status='valido' if val==v%p else 'falso',lambda_=l,value=val,model=x)
    z=sym_solve(A+[c],[0]*m+[1],n,p)
    delta=(v-dot(c,x,p))%p
    y=[(u+delta*w)%p for u,w in zip(x,z)]
    t=[(u+w)%p for u,w in zip(y,z)]
    return dict(status='indeterminado',true_model=y,false_model=t,null_direction=z)

perf={}
for d in (4,8,16,32,64):
    p_times=[]; s_times=[]
    for j in range(48):
        p=rng.choice([2,3,7,101,65521])
        I=list(range(d)); rng.shuffle(I); vec=lambda:[rng.randrange(p) for _ in I]
        r=rng.choice([1,max(1,d//2),d-1])
        eqs=[]
        for i,k in enumerate(I[:r]):
            row=vec()
            for l in I[:r]: row[l]=int(k==l)
            eqs.append(row)
        if j%12==0: eqs=[]
        x=vec(); b=[dot(a,x,p) for a in eqs]
        c=[sum((i+1)*a[l] for i,a in enumerate(eqs))%p for l in range(d)]
        g=dot(c,x,p); mode=j%4
        if mode==1: g=(g+1)%p
        if mode==2: c[I[-1]]=(c[I[-1]]+1)%p;g=dot(c,x,p)
        if mode==3: eqs.append(list(eqs[-1])); b.append((b[-1]+1)%p)
        if eqs and j%5==0:
            eqs.append(eqs[0]); b.append(b[0])
        if j%2: z,ts=timed(sym_linear,eqs,b,c,g,p); y,ti=timed(A.linear_certificate,eqs,b,c,g,p)
        else: y,ti=timed(A.linear_certificate,eqs,b,c,g,p); z,ts=timed(sym_linear,eqs,b,c,g,p)
        ok=A.check_linear(eqs,b,c,g,p,y); assert A.check_linear(eqs,b,c,g,p,z)
        assert z['status']==['valido','falso','indeterminado','inconsistente'][mode]
        p_times.append(ti);s_times.append(ts)
        put('linear',dict(A=eqs,b=b,c=c,value=g,p=p),z['status'],y['status'],ok,str(d))
    perf[d]={'ia_m_median_ms':round(median(p_times)/1e6,5),'sympy_median_ms':round(median(s_times)/1e6,5)}
print('linear done',flush=True)

X=sp.Symbol('x')
for j in range(600):
    p=rng.choice([2,3,5,7,11,17,31,101])
    a=rng.randrange(p); mode=j%5
    # f(a)=p*s, f'(a)=d modulo p. Modes cover all lift counts.
    s=(0 if mode in (2,3) else rng.randrange(1,p)); d=(rng.randrange(1,p) if mode in (0,1) else 0)
    poly=sp.Poly(p*s+d*(X-a)+sum(rng.randrange(-p*p,p*p)*(X-a)**i for i in range(2,2+j%7)),X)
    f=[int(poly.nth(i)) for i in range(poly.degree()+1)] if not poly.is_zero else [0]
    v=a+p*((-s*pow(d,-1,p))%p) if mode==0 else a+p*rng.randrange(p)
    if mode==1: v=a+p*(((-s*pow(d,-1,p))%p+1)%p)
    if mode==3 and p>1: v+=1
    lifts=[a+p*k for k in range(p) if int(poly.eval(a+p*k))%(p*p)==0]
    gold='inconsistente' if not lifts else ('valido' if len(lifts)==1 else 'indeterminado') if v%(p*p) in lifts else 'falso'
    y=A.lift_certificate(f,a,p,v);ok=A.check_lift(f,a,p,v,y)
    put('hensel',dict(f=f,a=a,p=p,candidate=v),gold,y['status'],ok,str(len(lifts))+' raíces')
print('hensel done',flush=True)

for j in range(300):
    prem=[[rng.randrange(-50,51),rng.randrange(1,151)] for _ in range(1+j%6)]
    congr=[(0,m//int(sp.gcd(c,m))) for c,m in prem]
    # CRT over possibly non-coprime moduli. Verify small cases by enumeration too.
    ident=solve_congruence(*congr)
    mod=int(ident[1]); tgt=mod if j%2 else rng.randrange(1,300)
    z='paso_local_valido' if mod%tgt==0 else 'refutado'
    if mod<5000:
        q=math.lcm(*(m for c,m in prem))
        if q<5000:
            assert all((y%mod==0)==all(c*y%m==0 for c,m in prem) for y in range(q))
    y=E.congruence(prem,tgt)
    put('congruence',dict(premises=prem,target=tgt),z,y['status'],C.verify_congruence(prem,tgt,y))
print('congruence done',flush=True)

def divisor_index(A,m,M):
    if m==0:return 1
    H=Matrix(A).row_join(M*sp.eye(m))
    S=smith_normal_form(H,domain=ZZ)
    return math.prod(abs(int(S[i,i])) for i in range(m))

for j in range(220):
    p=rng.choice([3,5,7,11]);r=rng.randrange(2,8);q=p**r; M=q//p
    n=rng.randrange(1,6);m=rng.randrange(0,7);a=[rng.randrange(1,p) for _ in range(n)]
    AA=[[rng.randrange(-20,21)* (p if j%3==0 else 1) for _ in range(n)] for _ in range(m)]
    U=[a0+p*rng.randrange(M) for a0 in a]
    rhs=[math.prod(pow(u,e,q) for u,e in zip(U,row))%q for row in AA]
    if m and j%4==0: rhs[-1]=(rhs[-1]*(1+p))%q
    if m and j%11==0: rhs[-1]=(rhs[-1]*2)%q
    ratios=[b*pow(math.prod(pow(u,e,q) for u,e in zip(a,row)),-1,q)%q for row,b in zip(AA,rhs)]
    if any(u%p!=1 for u in ratios): count=0
    else:
        logs=[int(sp.discrete_log(q,u,1+p)) for u in ratios]
        assert all(pow(1+p,v,q)==u for v,u in zip(logs,ratios))
        I=divisor_index(AA,m,M)
        J=divisor_index([row+[v] for row,v in zip(AA,logs)],m,M)
        count=0 if I!=J else M**n*I//M**m
    if M**n<=2000:
        ct=sum(all(math.prod(pow(u,e,q) for u,e in zip(x,row))%q==v for row,v in zip(AA,rhs)) for x in itertools.product(*(range(v,q,p) for v in a)))
        assert ct==count
    problem=dict(p=p,r=r,residuos=a,ecuaciones=[dict(id=str(i),exponentes=row,rhs=v) for i,(row,v) in enumerate(zip(AA,rhs))])
    y=L.solve(problem);put('monomial',problem,count,y.get('numero_soluciones',0),L.verify(problem,y))
print('monomial done',flush=True)

def m8(n,cat):
    ans=P.certify(n); kind=ans['kind']
    y='abstain' if kind=='not_certified' else 'prime' if kind=='prime' else 'neither' if kind=='neither' else 'composite'
    ref='neither' if n<2 else 'prime' if sp.isprime(n) else 'composite'
    put('prime',dict(n=str(n)),ref,y,V.verify(ans,str(n)) if y!='abstain' else False,cat)

for n in [0,1,2,3,4,25,49,341,561,1105,1729,3215031751,341550071728321,3825123056546413051,2**64-59,2**64-1]:
    m8(n,'hasta 64 bits')
for bits in (16,24,32,40,48,56,62,64,80,96,128,160,192,256,384):
    for j in range(12):
        n=(int(sp.nextprime(rng.randrange(2**(bits-1),2**bits-10000))) if j%2==0 else int(sp.nextprime(rng.randrange(2**(bits//2-1),2**(bits//2)-10000))*sp.nextprime(rng.randrange(2**(bits//2-1),2**(bits//2)-10000))) if bits>=32 else (int(sp.nextprime(rng.randrange(2**(bits-1),2**bits-50))) if j%2==0 else rng.randrange(2**(bits-2),2**(bits-1))*2))
        m8(n, 'hasta 64 bits' if n.bit_length()<=64 else 'más de 64 bits')
print('prime done',flush=True)

for j in range(96):
    p=rng.choice([12,20,30,40,63]); n=rng.randrange(2**(p-1),2**p)
    goal=int(sp.nextprime(n)); cap=(1 if j%4==0 else 1000)
    y=P.next_certified(n,cap)
    got=int(y['prime']['n']) if y['kind']=='next' else 'abstain'
    put('next',dict(start=str(n),max_steps=cap),goal if goal-n<=cap else 'abstain',got,V.verify_next(y,str(n)) if got!='abstain' else False)
print('next done',flush=True)

groups={}
for row in rows:
    op=row['operation']; keys=[op]+([op+'/'+row['category']] if op=='prime' else [])
    for k in keys:
        d=groups.setdefault(k,Counter())
        d['n']+=1
        d['agree']+=row['sympy']==row['iam']
        d['missing']+=row['iam']=='abstain' and row['sympy']!='abstain'
        d['wrong']+=row['iam']!='abstain' and row['sympy']!=row['iam']
        d['verified']+=row['certificate_ok']
        d['expected_abstention']+=row['sympy']=='abstain' and row['iam']=='abstain'
ops={'linear':('m01','linear'),'hensel':('m01','lift'),'congruence':('m02','congruence'),'monomial':('m03','lift'),'prime':('m08','prime'),'next':('m08','next')}
merged=[]
for name,prob in smokes:
    m,op=ops[name]
    req=dict(module=m,operation=op,problem=prob)
    z=iam.run(req,timeout=10)
    merged.append({'operation':name,'verified':iam.verify_record(req,z,timeout=10)})
j=dict(sympy=sp.__version__,total=len(rows),groups=groups,timing_cert_generation_ms=perf,integrated_smokes=merged,cases=rows)
Path('resultados.json').write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in j.items() if k!='cases'},ensure_ascii=False))
