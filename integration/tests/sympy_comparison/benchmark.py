"""Matched-output benchmark. Run with assertions enabled and a quiet CPU.
Uses original Dot linear case list when --dot-results is provided; fresh dense
cases use fixed seed. NumPy comparison is exact int64 elimination for p<=100000.
No model inference. Timings are local, not correctness certificates.
"""
import argparse, itertools, json, os, platform, random, sys, time
from collections import Counter
from pathlib import Path
from statistics import median
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'modules/m01'),str(ROOT)]
import audit, linear_batch
import numpy as np
import sympy as sp
from sympy import GF
from sympy.polys.matrices import DomainMatrix
from sympy.external.gmpy import GROUND_TYPES

def sym_reduce(A,b,p,n,method='auto'):
    m=len(A)
    if not m:return [],[]
    M=[[v%p for v in a]+[b[i]%p]+[int(i==j) for j in range(m)] for i,a in enumerate(A)]
    R,piv=DomainMatrix.from_list(M,GF(p)).rref(method=method)
    R=[[int(v)%p for v in row] for row in R.to_list()]
    return R,[j for j in piv if j<n]

from numpy_linear import rref as numpy_reduce

def pre(A,b,c,v,p,reduce):return linear_batch.prepared(A,b,p,len(c),reduce)(c,v)

def sym_one(A,b,c,v,p,method='auto'):
    # Dot's matched-output construction: a single augmented RREF including I.
    return pre(A,b,c,v,p,lambda A,b,p,n:sym_reduce(A,b,p,n,method))

def fresh(seed=48202026):
    rng=random.Random(seed)
    for d in (4,8,16,32,64):
        for j in range(48):
            p=rng.choice([2,3,7,101,65521]);r=rng.choice([1,d//2,d-1]);mode=j%4
            # Dense independent rows: start with a random identity pivot block,
            # then random invertible row operations and column permutation.
            A=[[int(i==k) for k in range(r)]+[rng.randrange(p) for _ in range(d-r)] for i in range(r)]
            for _ in range(3*r):
                i,k=rng.randrange(r),rng.randrange(r)
                if i!=k:
                    w=rng.randrange(p);A[i]=[(a+w*b)%p for a,b in zip(A[i],A[k])]
            order=list(range(d));rng.shuffle(order);A=[[row[k] for k in order] for row in A]
            x=[rng.randrange(p) for _ in range(d)];b=[audit.dot(a,x,p) for a in A]
            weights=[rng.randrange(p) for _ in A];c=[sum(w*a[i] for w,a in zip(weights,A))%p for i in range(d)];v=audit.dot(c,x,p)
            if mode==1:v=(v+1)%p
            if mode==2:
                k=order.index(d-1);c[k]=(c[k]+1)%p;v=audit.dot(c,x,p)
            if mode==3:A.append(A[0].copy());b.append((b[0]+1)%p)
            if j%5==0:A+= [A[0].copy()];b+=[b[0]]
            yield dict(A=A,b=b,c=c,value=v,p=p),['valido','falso','indeterminado','inconsistente'][mode]

def dot_cases():
    # The original frozen linear-case generator, seed 6061735, from Dot.
    rng=random.Random(6061735)
    for d in (4,8,16,32,64):
        for j in range(48):
            p=rng.choice([2,3,7,101,65521]);I=list(range(d));rng.shuffle(I)
            vec=lambda:[rng.randrange(p) for _ in I]
            r=rng.choice([1,max(1,d//2),d-1]);eqs=[]
            for k in I[:r]:
                row=vec()
                for l in I[:r]:row[l]=int(k==l)
                eqs.append(row)
            if j%12==0:eqs=[]
            x=vec();b=[audit.dot(a,x,p) for a in eqs]
            c=[sum((i+1)*a[l] for i,a in enumerate(eqs))%p for l in range(d)]
            g=audit.dot(c,x,p);mode=j%4
            if mode==1:g=(g+1)%p
            if mode==2:c[I[-1]]=(c[I[-1]]+1)%p;g=audit.dot(c,x,p)
            if mode==3:eqs.append(list(eqs[-1]));b.append((b[-1]+1)%p)
            if eqs and j%5==0:eqs.append(eqs[0]);b.append(b[0])
            yield dict(A=eqs,b=b,c=c,value=g,p=p),['valido','falso','indeterminado','inconsistente'][mode]

def get_cases(path):
    return [(x['problem'],x['iam']) for x in json.loads(Path(path).read_text())['cases'] if x['operation']=='linear']

def measured(fn,check):
    t=time.perf_counter_ns();C=fn();g=time.perf_counter_ns()-t
    t=time.perf_counter_ns();assert check(C);v=time.perf_counter_ns()-t
    return C,g,v

def single(cases,reps=3):
    rng=random.Random(107);summary={};raw=[]
    for q,gold in cases:
        args=(q['A'],q['b'],q['c'],q['value'],q['p']);d=len(q['c']);check=lambda C:audit.check_linear(*args,C)
        methods={'iam':lambda:audit.linear_certificate(*args),'sympy_auto':lambda:sym_one(*args),'sympy_dense':lambda:sym_one(*args,method='GJ_dense'),'numpy_exact':lambda:pre(*args,numpy_reduce)}
        for _ in range(reps):
            keys=list(methods);rng.shuffle(keys)
            for k in keys:
                C,g,v=measured(methods[k],check);assert C['status']==gold,(q,k,C,gold)
                raw.append(dict(n=d,method=k,generation_ns=g,verification_ns=v))
    for d in sorted({x['n'] for x in raw}):
        s={}
        for k in sorted({x['method'] for x in raw}):
            rows=[x for x in raw if x['n']==d and x['method']==k]
            s[k]=dict(generation_ms=median(x['generation_ns'] for x in rows)/1e6,combined_ms=median(x['generation_ns']+x['verification_ns'] for x in rows)/1e6,n=len(rows))
        summary[str(d)]=s
    return summary,raw

def batch():
    rng=random.Random(39391);rows=[];cases=list(fresh());groups=0;claims_count=0;mutations=0
    for d in (16,32,64):
        for j,(q,gold) in enumerate([z for z in cases if len(z[0]['c'])==d][:12]):
            p=q['p'];A=q['A'];b=q['b'];claims=[]
            for k in range(32):
                if k%2:
                    weights=[rng.randrange(p) for _ in A];c=[sum(w*a[i] for w,a in zip(weights,A))%p for i in range(d)]
                else:c=[rng.randrange(p) for _ in range(d)]
                claims.append(dict(c=c,value=rng.randrange(p)))
            prob=dict(A=A,b=b,p=p,n=d,claims=claims)
            args=lambda c:(A,b,c['c'],c['value'],p)
            def repeated():return {'certificates':[audit.linear_certificate(*args(c)) for c in claims]}
            def cached(reducer):
                f=linear_batch.prepared(A,b,p,d,reducer)
                return {'certificates':[f(c['c'],c['value']) for c in claims]}
            methods={'iam_repeat':repeated,'iam_batch':lambda:linear_batch.solve(prob),'sympy_batch':lambda:cached(sym_reduce),'numpy_batch':lambda:linear_batch.solve(dict(prob,backend='numpy'))}
            gold=[z['status'] for z in repeated()['certificates']];keys=list(methods);rng.shuffle(keys)
            for k in keys:
                C,g,v=measured(methods[k],lambda C:linear_batch.verify(prob,C));assert [x['status'] for x in C['certificates']]==gold
                rows.append(dict(n=d,method=k,generation_ns=g,verification_ns=v))
            C=linear_batch.solve(prob);C['certificates'][0]={};assert not linear_batch.verify(prob,C);mutations+=1
            C=linear_batch.solve(prob);C['certificates'].pop();assert not linear_batch.verify(prob,C);mutations+=1
            groups+=1;claims_count+=len(claims)
    result={}
    for d in (16,32,64):
        result[str(d)]={}
        for k in sorted({x['method'] for x in rows}):
            rr=[x for x in rows if x['n']==d and x['method']==k];result[str(d)][k]={'generation_ms':median(x['generation_ns'] for x in rr)/1e6,'combined_ms':median(x['generation_ns']+x['verification_ns'] for x in rr)/1e6,'n':len(rr)}
    return dict(groups=groups,claims=claims_count,mutations_rejected=mutations,summary=result,raw=rows)

def enumeration():
    rng=random.Random(3636);count=0
    for _ in range(120):
        n=rng.randrange(1,5);p=rng.choice([2,3,5,7]);m=rng.randrange(0,n+2);A=[[rng.randrange(-p,p) for _ in range(n)] for _ in range(m)];b=[rng.randrange(p) for _ in A]
        pts=[x for x in itertools.product(range(p),repeat=n) if all(audit.dot(row,x,p)==v%p for row,v in zip(A,b))]
        claims=[dict(c=[rng.randrange(-p,p) for _ in range(n)],value=rng.randrange(p)) for _ in range(10)];prob=dict(n=n,A=A,b=b,p=p,claims=claims);C=linear_batch.solve(prob);assert linear_batch.verify(prob,C)
        C2=linear_batch.solve(dict(prob,backend='numpy'));assert linear_batch.verify(dict(prob,backend='numpy'),C2) and C2==C
        for q,z in zip(claims,C['certificates']):
            vals={audit.dot(q['c'],x,p) for x in pts};v=q['value'];expected='inconsistente' if not vals else 'valido' if vals=={v} else 'falso' if v not in vals else 'indeterminado';assert expected==z['status'];count+=1
    return count

def main():
    a=argparse.ArgumentParser();a.add_argument('--dot-results');a.add_argument('--output',default='benchmark_results.json');args=a.parse_args()
    results=dict(python=platform.python_version(),sympy=sp.__version__,numpy=np.__version__,ground_types=GROUND_TYPES,platform=platform.platform(),repetitions=3,enumerated_claims=enumeration())
    fixed=list(dot_cases())
    if args.dot_results:assert fixed==get_cases(args.dot_results)
    s,r=single(fixed);results['dot']={'summary':s,'raw':r};print('Dot cases done',flush=True)
    s,r=single(list(fresh()));results['fresh']={'summary':s,'raw':r};print('fresh cases done',flush=True)
    results['batch']=batch();print('batch done',flush=True)
    Path(args.output).write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
