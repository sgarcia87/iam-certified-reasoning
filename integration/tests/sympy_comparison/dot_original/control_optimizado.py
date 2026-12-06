"""SymPy same-output control with one augmented RREF; and one prime abstention diagnosis."""
import argparse,json,sys,time,platform
from pathlib import Path
from statistics import median
import sympy as sp
from sympy.polys.matrices import DomainMatrix
from sympy import GF
p=argparse.ArgumentParser()
p.add_argument('--base',required=True)
a=p.parse_args()
base=Path(a.base).resolve()
sys.path[:0]=[str(base/'modules'/x) for x in ('m01','m08')]
import audit
from prime_search import next_certified, pocklington
from prime_verify import verify

def dot(a,b,p):
    return sum(x*y for x,y in zip(a,b))%p

def sympy_one(A,b,c,v,p):
    n=len(c);m=len(b)
    if m:
        M=[list(a)+[b[i]]+[int(i==j) for j in range(m)] for i,a in enumerate(A)]
        R,piv=DomainMatrix.from_list(M,GF(p)).rref()
        R=[[int(z)%p for z in row] for row in R.to_list()]
    else: R,piv=[],()
    if n in piv: return dict(status='inconsistente',lambda_=R[piv.index(n)][n+1:])
    pp=[j for j in piv if j<n]; r=len(pp)
    model=[0]*n
    for i,j in enumerate(pp): model[j]=R[i][n]
    rest=[(c[j]-sum(c[k]*R[i][j] for i,k in enumerate(pp)))%p for j in range(n)]
    if not any(rest):
        v0=dot(c,model,p)
        return dict(status='valido' if v%p==v0 else 'falso',value=v0,model=model,
                    lambda_=[sum(c[k]*R[i][n+1+j] for i,k in enumerate(pp))%p for j in range(m)])
    j=next(j for j,w in enumerate(rest) if w)
    inv=pow(rest[j],-1,p)
    z=[0]*n;z[j]=inv
    for i,k in enumerate(pp): z[k]=-R[i][j]*inv%p
    y=[(x+(v-dot(c,model,p))*w)%p for x,w in zip(model,z)]
    return dict(status='indeterminado',true_model=y,false_model=[(x+w)%p for x,w in zip(y,z)],null_direction=z)

data=json.loads(Path('resultados.json').read_text())
rr=[[r for r in data['cases'] if r['operation']=='linear' and r['category']==str(d)] for d in (4,8,16,32,64)]
def ns(fn,kw):
    before=time.perf_counter_ns(); res=fn(**kw); return res,time.perf_counter_ns()-before
times={}
for d,cases in zip((4,8,16,32,64),rr):
    x=[];y=[]
    for k in range(3):
        for j,r in enumerate(cases):
            kw=r['problem'].copy();kw['v']=kw.pop('value')
            if (j+k)%2:
                C,t=ns(audit.linear_certificate,kw);S,u=ns(sympy_one,kw)
            else:
                S,u=ns(sympy_one,kw);C,t=ns(audit.linear_certificate,kw)
            assert C['status']==S['status']==r['iam']
            if k==0:
                assert audit.check_linear(**kw,C=C) and audit.check_linear(**kw,C=S)
            x.append(t);y.append(u)
    times[d]={'ia_m_median_ms':round(median(x)/1e6,5),'sympy_median_ms':round(median(y)/1e6,5),'factor_sympy_over_ia_m':round(median(y)/median(x),2)}
r=next(r for r in data['cases'] if r['operation']=='next' and r['iam']=='abstain' and r['sympy']!='abstain')
start=r['problem']['start'];ans=next_certified(start)
n=int(ans['pending']); limited={int(k):int(v) for k,v in sp.factorint(n-1,limit=10000).items()};full={int(k):int(v) for k,v in sp.factorint(n-1).items()}
fixed=pocklington(n,hints=full)
assert fixed and verify(fixed,str(n))
out=dict(timing_ms=times,python=platform.python_version(),sympy=sp.__version__,repetitions=3,next_abstention=dict(start=start,pending=n,limited_factorization=limited,full_factorization=full,verified_with_hints=True,certificate=fixed))
Path('control_optimizado.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v if k!='next_abstention' else {u:w for u,w in v.items() if u!='certificate'} for k,v in out.items()},indent=2))
