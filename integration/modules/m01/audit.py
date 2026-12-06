#!/usr/bin/env python3
"""Exact certificates for two finite domains and the lemniscatic reflection.
Standard library only. Formalization of manuscript is manual, not an NLP test.
"""
from pathlib import Path
from collections import Counter
from math import isqrt, factorial
from zipfile import ZipFile
import hashlib, json, random

ROOT=Path(__file__).resolve().parent

def require(ok, msg='verification failed'):
    if not ok: raise ValueError(msg)

def prime(p): return p>=2 and all(p%d for d in range(2,isqrt(p)+1))
def dot(a,b,p): return sum(x*y for x,y in zip(a,b))%p
def peval(f,x):
    z=0
    for a in reversed(f): z=z*x+a
    return z

def rref(A,b,p,n):
    """Returns RREF, row transformation T, pivot indices."""
    m=len(A); R=[[v%p for v in row]+[y%p]+[int(i==j) for j in range(m)] for i,(row,y) in enumerate(zip(A,b))]
    r=0;piv=[]
    for c in range(n):
        k=next((k for k in range(r,m) if R[k][c]),None)
        if k is None:continue
        R[r],R[k]=R[k],R[r]
        v=pow(R[r][c],-1,p);R[r]=[v*x%p for x in R[r]]
        for k in range(m):
            if k!=r and R[k][c]:
                v=R[k][c];R[k]=[(x-v*y)%p for x,y in zip(R[k],R[r])]
        piv.append(c);r+=1
    return R,piv

def linear_certificate(A,b,c,v,p):
    n=len(c);R,piv=rref(A,b,p,n);r=len(piv);m=len(A)
    for row in R[r:]:
        if row[n]:return dict(status='inconsistente',lambda_=row[n+1:])
    x=[0]*n
    for i,j in enumerate(piv):x[j]=R[i][n]
    u=[c[j]%p for j in piv]
    lam=[sum(u[i]*R[i][n+1+j] for i in range(r))%p for j in range(m)]
    res=[(c[j]-sum(u[i]*R[i][j] for i in range(r)))%p for j in range(n)]
    if not any(res):
        value=dot(lam,b,p)
        return dict(status='valido' if value==v%p else 'falso',lambda_=lam,value=value,model=x)
    j=next(j for j in range(n) if res[j]); z=[0]*n;z[j]=1
    for i,k in enumerate(piv):z[k]=-R[i][j]%p
    inv=pow(dot(c,z,p),-1,p);z=[a*inv%p for a in z]
    y=[(a+(v-dot(c,x,p))*d)%p for a,d in zip(x,z)]
    w=[(a+d)%p for a,d in zip(y,z)]
    return dict(status='indeterminado',true_model=y,false_model=w,null_direction=z)

def check_linear(A,b,c,v,p,C):
    """Independent checker: no RREF, no search. Simple modular products."""
    n=len(c);m=len(A);s=C['status']
    require(prime(p) and len(b)==m and all(len(row)==n for row in A),'bad input')
    def model(x):return len(x)==n and all(isinstance(t,int) and 0<=t<p for t in x) and all(dot(row,x,p)==y%p for row,y in zip(A,b))
    def comb(l):
        require(len(l)==m);return [sum(l[i]*A[i][j] for i in range(m))%p for j in range(n)]
    if s=='inconsistente':
        l=C['lambda_'];require(not any(comb(l)) and dot(l,b,p)!=0)
    elif s in ('valido','falso'):
        l=C['lambda_'];require(comb(l)==[t%p for t in c] and model(C['model']))
        require(C['value']==dot(l,b,p)==dot(c,C['model'],p))
        require((C['value']==v%p)==(s=='valido'))
    elif s=='indeterminado':
        y,w,z=(C[k] for k in ('true_model','false_model','null_direction'))
        require(model(y) and model(w) and dot(c,y,p)==v%p and dot(c,w,p)!=v%p)
        require(len(z)==n and all(dot(row,z,p)==0 for row in A) and dot(c,z,p)==1)
    else: raise ValueError('unknown status')
    return True

def lift_certificate(f,a,p,candidate):
    q=peval(f,a);require(q%p==0)
    s=q//p%p;d=peval([i*f[i] for i in range(1,len(f))],a)%p
    t=(candidate-a)//p%p if (candidate-a)%p==0 else None
    if d:
        root=(-s*pow(d,-1,p))%p;models=[a+p*root];status='valido' if t==root else 'falso'
    elif s:
        models=[];status='inconsistente'
    elif t is None:
        models=[a];status='falso'
    else:
        models=[a+p*t,a+p*((t+1)%p)];status='indeterminado'
    return dict(status=status,s=s,d=d,models=models)

def check_lift(f,a,p,candidate,C):
    require(prime(p) and 0<=a<p and peval(f,a)%p==0)
    # Compute the two Taylor invariants from evaluations, not symbolic differentiation.
    s=peval(f,a)//p%p;d=((peval(f,a+p)-peval(f,a))//p)%p
    require((C['s'],C['d'])==(s,d))
    require(all(x%p==a and peval(f,x)%(p*p)==0 for x in C['models']))
    pred=lambda x:(x-candidate)%(p*p)==0
    st=C['status']; W=C['models'];t=(candidate-a)//p%p if (candidate-a)%p==0 else None
    if st=='inconsistente': require(not W and d==0 and s!=0)
    elif st=='valido':require(len(W)==1 and d!=0 and pred(W[0]))
    elif st=='falso':require(len(W)==1 and not pred(W[0]) and (d!=0 or (s==0 and d==0 and t is None)))
    elif st=='indeterminado':require(d==0 and s==0 and len(W)==2 and pred(W[0]) and not pred(W[1]))
    else:raise ValueError('unknown status')
    return True

def derivatives(N):
    """D^2(a^k)=k(k-1)a^(k-2)-k(k+1)a^(k+2).
    A_(2r+1) is coefficient of a in (D^2)^r a. All even A_n vanish.
    """
    A={};poly={1:1}
    for n in range(1,N+1,2):
        if n%4==1:A[n]=poly.get(1,0)
        nxt={}
        for k,v in poly.items():
            if k>1:nxt[k-2]=nxt.get(k-2,0)+k*(k-1)*v
            nxt[k+2]=nxt.get(k+2,0)-k*(k+1)*v
        poly={k:v for k,v in nxt.items() if v}
    return A

def reflection_certificate(A,p,e,n):
    """If degree n works at k1 modulo p^(e-1), derive its unique lift
    among the p lifts (when derivative invertible). Compare with degree 1.
    """
    mod=p**e;base=p**(e-1); k=A[p-2]%mod
    l=factorial(n)*A[p-1-n]%mod; r=pow(k,n,mod)*A[n]%mod
    require((l-r)%base==0)
    d=n*pow(k,n-1,p)*A[n]%p;require(d!=0,'nonunit derivative')
    E=((l-r)//base)%p;delta=E*pow(d,-1,p)%p;k_n=(k+base*delta)%mod
    return dict(p=p,exponent=e,n=n,kappa_degree1=k,kappa_degree_n=k_n,lhs=l,rhs_at_degree1=r,defect=E,derivative=d,delta=delta,incompatible=k!=k_n)

def check_reflection(A,C):
    p,e,n=(C[k] for k in ('p','exponent','n'));base=p**(e-1);mod=p**e
    k=C['kappa_degree1'];kn=C['kappa_degree_n'];l=factorial(n)*A[p-1-n]%mod
    require(k==A[p-2]%mod and 0<=kn<mod and kn%base==k%base)
    require(C['lhs']==l and C['rhs_at_degree1']==pow(k,n,mod)*A[n]%mod)
    require(C['defect']==((l-C['rhs_at_degree1'])//base)%p and (l-C['rhs_at_degree1'])%base==0)
    # Verify the uniqueness of the solution within the p lifts by enumeration.
    # No Taylor formula used by the checker.
    roots=[k%base+base*t for t in range(p) if pow(k%base+base*t,n,mod)*A[n]%mod==l]
    require(roots==[kn] and C['incompatible']==(kn!=k))
    require(C['delta']==((kn-k)//base)%p)
    require(C['derivative']==n*pow(k,n-1,p)*A[n]%p)
    return True

def original_cases():
    with ZipFile(ROOT/'original_dot.zip') as z:
        for line in z.read('SHA256SUMS').decode().splitlines():
            h,f=line.split(maxsplit=1);require(hashlib.sha256(z.read(f.strip().lstrip('*'))).hexdigest()==h)
        return [json.loads(l) for l in z.read('casos.jsonl').decode().splitlines()]

def run():
    certs=[];counts=Counter();total=0
    for i,case in enumerate(original_cases()):
        p=case['p'];f=case['family']
        if f=='levantamiento':
            args=(case['f'],case['a'],p,case['candidate']);C=lift_certificate(*args);check_lift(*args,C)
        elif f=='observabilidad':
            args=(case['A'],case['b'],case['c'],case['v'],p);C=linear_certificate(*args);check_linear(*args,C)
        else: raise ValueError(f)
        require(C['status']==case['status']==case['baseline_exact']);counts[C['status']]+=1;total+=1
        certs.append({'case_index':i,'family':f,'certificate':C})
    # High-dimensional generated cases, with known expected outcomes. Not a natural-language benchmark.
    rng=random.Random(31058);large=[]
    for n in (16,32,64,96):
        for i in range(24):
            p=rng.choice([7,19,101]);A=[[rng.randrange(p) for _ in range(n)] for _ in range(n//2)]
            x=[rng.randrange(p) for _ in range(n)];b=[dot(row,x,p) for row in A]
            j=i%4
            if j==0:
                A.append(A[0][:]);b.append((b[0]+1)%p);c=A[0][:];v=b[0];expected='inconsistente'
            elif j in (1,2):
                l=[rng.randrange(p) for _ in A];c=[sum(t*row[k] for t,row in zip(l,A))%p for k in range(n)]
                v=(dot(c,x,p)+int(j==2))%p;expected='valido' if j==1 else 'falso'
            else:
                # Explicit free coordinate ensures c is outside row space.
                for row in A:row[-1]=0
                b=[dot(row,x,p) for row in A];c=[0]*(n-1)+[1];v=rng.randrange(p);expected='indeterminado'
            C=linear_certificate(A,b,c,v,p);require(C['status']==expected);check_linear(A,b,c,v,p,C)
            large.append(dict(p=p,A=A,b=b,c=c,v=v,expected=expected,certificate=C))
    A=derivatives(3000);require([A[n] for n in (1,5,9,13,17)]==[1,-12,3024,-4390848,21224560896]);ps=[p for p in range(3,3001,4) if prime(p)]
    reflections=[];hist=Counter();indices=0;failed=0;first=Counter();interval=Counter()
    for p in ps:
        mod=p*p;k=A[p-2]%mod;f=1;prev=0;bad=[]
        for n in range(1,p-1,4):
            for i in range(prev+1,n+1):f=f*i%mod
            prev=n;diff=(f*A[p-1-n]-pow(k,n,mod)*A[n])%mod
            require(diff%p==0,'mod p reflection fails');indices+=1
            if diff:bad.append(n);failed+=1
        first[str(bad[0]) if bad else 'none']+=1
        interval[('<=1000' if p<=1000 else '1001-3000')+(' fail' if bad else ' pass')]+=1
        hist['fail' if bad else 'pass']+=1
        record=dict(p=p,first_failure=bad[0] if bad else None,number_failed=len(bad))
        if bad:
            C=reflection_certificate(A,p,2,bad[0]);require(C['incompatible']);check_reflection(A,C);record['certificate']=C
        elif p in (7,11):
            mod3=p**3;k3=A[p-2]%mod3
            bad3=[n for n in range(1,p-1,4) if (factorial(n)*A[p-1-n]-pow(k3,n,mod3)*A[n])%mod3]
            require(bad3);C=reflection_certificate(A,p,3,bad3[0]);require(C['incompatible']);check_reflection(A,C);record['level3_certificate']=C
        reflections.append(record)
    result=dict(original_cases=total,original_statuses=dict(counts),original_disagreements=0,large_generated_cases=len(large),largest_dimension=96,large_disagreements=0,primes=len(ps),reflection_indices=indices,failed_indices=failed,reflection_mod_p2=dict(hist),first_failed_degree=dict(first),by_interval=dict(interval),exceptions=[x for x in reflections if x['first_failure'] is None],p19=next(x for x in reflections if x['p']==19))
    for name,obj in [('certificates_dot.json',certs),('certificates_large.json',large),('reflection_scan.json',reflections),('results.json',result)]:
        (ROOT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':run()
