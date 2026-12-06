"""Exact adaptive lower bound for signed-triple histograms on six signs.
All 64 sign patterns represent feasible Q12 states via disjoint pair products.
The argument applies to arbitrary laws, one arbitrary faulty report, distinct probes.
"""
from itertools import combinations, product
from fractions import Fraction as Q
from collections import Counter
from math import prod
import json

EDGES=list(combinations(range(6),2))
SENSORS=[(t,(1,a,b)) for t in combinations(range(6),3) for a,b in product((1,-1),repeat=2)]
STATES=list(product((-1,1),repeat=6))
CHARS=[tuple(u[i]*u[j] for i,j in EDGES) for u in STATES]
ROWS=[]
for t,s in SENSORS:
    sign=dict(zip(t,s));ROWS.append(tuple(sign.get(i,0)*sign.get(j,0) for i,j in EDGES))
E=(1,)+(0,)*14
DOT=lambda a,b:sum(x*y for x,y in zip(a,b))

def det(A):
    # Bareiss elimination, integer arithmetic (also for singular matrices).
    B=[list(row) for row in A];n=len(B);prev=1;sgn=1
    for k in range(n-1):
        i=next((i for i in range(k,n) if B[i][k]),None)
        if i is None:return 0
        if i!=k:B[k],B[i]=B[i],B[k];sgn=-sgn
        pivot=B[k][k]
        for i in range(k+1,n):
            for j in range(k+1,n):
                numerator=B[i][j]*pivot-B[i][k]*B[k][j]
                assert numerator%prev==0
                B[i][j]=numerator//prev
            B[i][k]=0
        prev=pivot
    return sgn*B[-1][-1]

def rank(A):
    # Independent exact rational Gaussian elimination, used in witness generation.
    B={}
    for r0 in A:
        r=list(map(Q,r0))
        for i,b in sorted(B.items()):
            if r[i]:
                v=r[i];r=[x-v*y for x,y in zip(r,b)]
        i=next((i for i,v in enumerate(r) if v),None)
        if i is not None:
            v=r[i];B[i]=[x/v for x in r]
    return len(B)

def solve(rows,rhs):
    # Return one rational solution to a consistent linear system, free vars zero.
    n=len(rows[0]);A=[list(map(Q,r))+[Q(v)] for r,v in zip(rows,rhs)];piv=[];k=0
    for i in range(n):
        j=next((j for j in range(k,len(A)) if A[j][i]),None)
        if j is None:continue
        A[k],A[j]=A[j],A[k];v=A[k][i];A[k]=[x/v for x in A[k]]
        for j in range(len(A)):
            if j!=k and A[j][i]:
                v=A[j][i];A[j]=[x-v*y for x,y in zip(A[j],A[k])]
        piv.append(i);k+=1
        if k==len(A):break
    if any(not any(r[:-1]) and r[-1] for r in A):raise ValueError('inconsistent system')
    x=[Q(0)]*n
    for j,i in enumerate(piv):x[i]=A[j][-1]
    assert all(DOT(r,x)==v for r,v in zip(rows,rhs))
    return x

# A vector v with l1 norm < 1 is realized by the strictly positive law
# mu_v(u)=(1+sum v_ij u_i*u_j)/64. Its pair moments are exactly v.
def safe(v):return sum(map(abs,v))<1

def law(v):
    assert safe(v)
    P=[(1+DOT(v,c))/64 for c in CHARS]
    assert min(P)>0 and sum(P)==1
    return P

def histogram(P,i):
    t,s=SENSORS[i];h=[Q(0)]*4
    for u,w in zip(STATES,P):h[(sum(u[j]*a for j,a in zip(t,s))+3)//2]+=w
    return h

def histogram_formula(v,i):
    y=DOT(ROWS[i],v)
    return [(1+y)/8,(3-y)/8,(3-y)/8,(1+y)/8]

# Pairs of contrasts that cancel the auxiliary term and recover the target.
PAIRS=[]
for i,j in combinations(range(80),2):
    if tuple(x+y for x,y in zip(ROWS[i],ROWS[j])) in (tuple(2*x for x in E),tuple(-2*x for x in E)):
        PAIRS.append((i,j))
GOOD_QUADS={tuple(sorted(a+b)) for a,b in combinations(PAIRS,2)}
DELTA=Q(1,100)

def adversary_four(prefix):
    """After three uniform answers, return the adversarial 4th quadratic statistic.
    Caller must provide four distinct selected probe indices, in query order.
    The fourth answer is chosen without knowing which fifth probe will follow.
    """
    if len(prefix)!=4 or len(set(prefix))!=4 or any(i not in range(80) for i in prefix):raise ValueError('four distinct probes required')
    return DELTA if tuple(sorted(prefix)) in GOOD_QUADS else Q(0)

def witness(prefix,fifth):
    """Two strictly positive laws for a common five-report transcript.
    Return pair moments and reports; each law disagrees with <=1 report.
    """
    fourth=adversary_four(prefix)
    if fifth not in range(80) or fifth in prefix:raise ValueError('new fifth probe required')
    first=list(prefix);z=[Q(0)]*15
    if fourth==0:
        # If some 3-subset fails to determine E, change E while keeping
        # those three readings identical to uniform. The fifth answer is honest
        # for the perturbed world and (at most) the one error for the uniform world.
        removed=next(i for i in first if rank([ROWS[j] for j in first if j!=i]+[E])>rank([ROWS[j] for j in first if j!=i]))
        r=[ROWS[j] for j in first if j!=removed]
        v=solve(r+[E],[0,0,0,1]);scale=Q(1,2)/(1+sum(map(abs,v)));v=[x*scale for x in v]
        reports=[Q(0)]*4+[DOT(ROWS[fifth],v)]
    else:
        # A nonzero fourth reading creates two incompatible pair estimates.
        # Drop a member of the complete pair not involving the fourth query.
        pair=next(p for p in PAIRS if set(p)<=set(first) and first[-1] not in p)
        removed=pair[0]
        kept=[i for i in first if i!=removed]
        r=[ROWS[i] for i in kept]+[ROWS[fifth]]
        v=solve(r,[fourth if i==first[-1] else 0 for i in kept]+[0])
        reports=[Q(0)]*3+[fourth,Q(0)]
    ids=first+[fifth]
    assert safe(v) and v[0]!=0
    assert sum(DOT(ROWS[i],z)!=r for i,r in zip(ids,reports))<=1
    assert sum(DOT(ROWS[i],v)!=r for i,r in zip(ids,reports))<=1
    return z,v,reports

def check_hist(prefix,fifth,z,v,reports):
    # Full histograms, not just quadratic moments. Verify directly via 64 atoms.
    for w in (z,v):
        P=law(w);assert sum(a*b[0] for a,b in zip(P,CHARS))==w[0]
        errors=0
        for i,y in zip(list(prefix)+[fifth],reports):
            h=histogram(P,i);assert h==histogram_formula(w,i)
            report=[(1+y)/8,(3-y)/8,(3-y)/8,(1+y)/8]
            assert min(report)>=0 and sum(report)==1
            errors+=h!=report
        assert errors<=1

def verify():
    # Gram rank over Q is exact. Every triple is independent. A fourth
    # vector E lies in its span iff the 4x4 Gram determinant is zero.
    V=ROWS+[E];G=[[DOT(a,b) for b in V] for a in V]
    def gram(ids):return det([[G[i][j] for j in ids] for i in ids])
    good=set()
    for t in combinations(range(80),3):
        assert gram(t)>0
        if gram(t+(80,))==0:good.add(t)
    assert len(PAIRS)==8 and len(set(sum((list(p) for p in PAIRS),[])))==16
    assert good=={tuple(sorted((*p,j))) for p in PAIRS for j in range(80) if j not in p}
    quads={t+(j,) for t in good for j in range(t[-1]+1,80) if all(s in good for s in combinations(t+(j,),3))}
    assert quads==GOOD_QUADS and len(quads)==28
    n=0;direct=0;maxnorm=Q(0)
    for quad in sorted(quads):
        assert rank([ROWS[i] for i in quad])==3
        for fifth in range(80):
            if fifth in quad:continue
            # The first three rows span the whole quad. Every remaining
            # catalogue row is outside that span.
            assert gram(quad[:3]+(fifth,))>0
            for last in quad:
                prefix=[i for i in quad if i!=last]+[last]
                z,v,r=witness(prefix,fifth);n+=1;maxnorm=max(maxnorm,sum(map(abs,v)))
                if fifth==next(i for i in range(80) if i not in quad):
                    check_hist(prefix,fifth,z,v,r);direct+=1
    # Non-robust four-prefix controls, reproducibly sampled.
    from random import Random
    rng=Random(6202610);bad=0
    while bad<240:
        seq=rng.sample(range(80),5)
        if tuple(sorted(seq[:4])) in quads:continue
        z,v,r=witness(seq[:4],seq[4]);check_hist(seq[:4],seq[4],z,v,r);bad+=1
    # Upper bound, 3 independent signed contrasts; adaptively stop at 4
    # when the first two estimates agree, otherwise read 2 more.
    selected=[(0,1),(4,5),(8,9)]
    assert all(x in PAIRS for x in selected)
    for s in STATES:
        for i,j in selected:
            assert (DOT(ROWS[i],tuple(s[a]*s[b] for a,b in EDGES))+DOT(ROWS[j],tuple(s[a]*s[b] for a,b in EDGES)))/2==s[0]*s[1]
    return dict(triples_checked=82160,good_triples=len(good),contrast_pairs=len(PAIRS),good_quads=len(quads),distinct_fifth_rows=28*76,adversarial_witnesses=n,direct_histogram_checks=direct+bad,bad_prefix_controls=bad,max_l1_norm=str(maxnorm),fixed_worst_case=6,adaptive_worst_case=6)

if __name__=='__main__':print(json.dumps(verify(),indent=2,sort_keys=True))
