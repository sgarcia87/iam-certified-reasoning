"""Independent exact checker: no optimizer, no imports from generator."""
from fractions import Fraction as F
from itertools import combinations,product
import json,sys,copy
S=(-4,4,-5,5,-6,6); N=set(range(6)); R=F(3,11)

def check(rec):
    assert tuple(map(F,rec['slopes']))==S and list(map(F,rec['errors']))==[1]*6 and F(rec['radius'])==R
    # Verify a complete adversarial response tree: two initial zero replies,
    # normalized triple, every fourth choice, every fifth choice.
    triples=set();leaves=0
    for tr in rec['lower']:
        T=tuple(tr['triple']);assert T==tuple(sorted(set(T))) and len(T)==3 and set(T)<=N and T not in triples;triples.add(T)
        seen=set();h=dict(zip(T,(F(0),F(0),F(tr['third_reply']))))
        for branch in tr['branches']:
            k=branch['fourth'];assert k in N-set(T)-seen;seen.add(k);g={**h,k:F(branch['reply'])};last=set()
            for leaf in branch['leaves']:
                l=leaf['last'];assert l in N-set(g)-last;last.add(l);y={**g,l:F(leaf['reply'])};vs=[]
                assert len(leaf['worlds'])==2
                for world in leaf['worlds']:
                    b=world['bad'];u,v=F(world['u']),F(world['v']);assert type(b)==int and 0<=b<3
                    assert all(abs(a-u-S[i]*v)<=1 for i,a in y.items() if i//2!=b)
                    vs.append(v)
                assert abs(vs[0]-vs[1])>=2*R;leaves+=1
            assert last==N-set(g)
        assert seen==N-set(T)
    assert triples==set(combinations(sorted(N),3)) and leaves==120
    # Check upper bound for fixed first-four set I={0,1,2,5}. If both
    # remaining choices allow a gap >2R, there are four possible signs.
    # Each certificate is a nonnegative linear combination of raw inequalities
    # in t,w and four worlds (two for each fifth query). It gives 0<0 or 0<=negative.
    upper=rec['upper'];T=(0,1,2);k=5;I=T+(k,);assert tuple(upper['triple'])==T and upper['fourth']==k
    done=set();terms=0
    for cert in upper['certificates']:
        signs=tuple(cert['signs']);assert signs in set(product((-1,1),repeat=2))-done;done.add(signs)
        rows=[]
        for j,(l,sg) in enumerate(zip((3,4),signs)):
            missing=next(iter(N-set(I)-{l}));common=missing^1
            faults=sorted(set(range(3))-{common//2})
            def row(report,worlds):
                a=[0]*10
                for i,c in report.items():a[i]=c
                for h,coef in worlds.items():a[2+4*j+h]=coef
                return tuple(a)
            def band(a,rhs):rows.extend([(a,F(rhs),False),(tuple(-x for x in a),F(rhs),False)])
            for i in I:
                for z,f in enumerate(faults):
                    if i//2!=f:band(row({0:-1} if i==2 else {1:-1} if i==5 else {},{2*z:1,2*z+1:S[i]}),1)
            if l==common:band(row({},{0:1,1:S[common],2:-1,3:-S[common]}),2)
            rows.append((row({},{1:sg,3:-sg}),-2*R,True))
        coeff=list(map(F,cert['multipliers']));assert len(coeff)==len(rows) and all(c>=0 for c in coeff)
        assert all(sum(c*a[i] for c,(a,b,st) in zip(coeff,rows))==0 for i in range(10))
        rhs=sum(c*b for c,(a,b,st) in zip(coeff,rows));strict=any(c>0 and st for c,(a,b,st) in zip(coeff,rows))
        assert rhs<0 or rhs==0 and strict
        terms+=sum(c!=0 for c in coeff)
    assert done==set(product((-1,1),repeat=2))
    return dict(triples=len(triples),fourth_branches=60,leaf_collisions=leaves,upper_sign_cases=len(done),nonzero_multipliers=terms)

def main():
    r=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'witness.json'));out=check(r)
    muts=[]
    q=copy.deepcopy(r);q['lower'].pop();muts.append(q)
    q=copy.deepcopy(r);q['lower'][0]['branches'].pop();muts.append(q)
    q=copy.deepcopy(r);q['lower'][0]['branches'][0]['leaves'].pop();muts.append(q)
    q=copy.deepcopy(r);q['lower'][0]['branches'][0]['leaves'][0]['worlds'][0]['v']='999';muts.append(q)
    q=copy.deepcopy(r);q['lower'][0]['branches'][0]['leaves'][0]['reply']='999';muts.append(q)
    q=copy.deepcopy(r);q['upper']['certificates'].pop();muts.append(q)
    q=copy.deepcopy(r);q['upper']['certificates'][0]['multipliers']=['0']*len(q['upper']['certificates'][0]['multipliers']);muts.append(q)
    q=copy.deepcopy(r);q['upper']['certificates'][0]['multipliers'][0]='-1';muts.append(q)
    q=copy.deepcopy(r);q['radius']='1/4';muts.append(q)
    for i,q in enumerate(muts):
        try:check(q)
        except AssertionError:continue
        raise AssertionError(('accepted mutation',i))
    print(json.dumps({**out,'invalid_mutations_rejected':len(muts)},indent=2))
if __name__=='__main__':main()
