"""Independent certificate checker. No import from generator or census."""
import json,sys,copy
from itertools import product,combinations
from collections import Counter

def check(r):
    p=11; A=[0,1,2,3,4,5];B=[0,1,2,3,5,7]
    E={(0,1),(2,3),(4,5),(0,4),(0,5),(1,2),(1,3),(2,4),(3,5)}
    assert r['p']==p and r['slopes_A']==A and r['slopes_B']==B
    assert len(r['allowed_pairs'])==len(E) and {tuple(x) for x in r['allowed_pairs']}==E
    assert r['upper_first_four']==[2,3,4,5]
    U={tuple(y):i for y,i in r['upper_policy']}
    assert len(r['upper_policy'])==len(U)==13
    assert set(U)=={(0,0,0,0),(0,0,0,1)}|{(0,0,1,t) for t in range(p)}
    assert set(U.values())<={0,1}
    # Decode via equality of complete adaptive transcripts across all worlds.
    # Independent raw report enumeration: faults are exact supports with nonzero changes.
    reports=Counter(); transcripts={};num=0
    for u,v in product(range(p),repeat=2):
        truth=[(u+s*v)%p for s in A]
        for support in [()]+[(i,) for i in range(6)]+sorted(E):
            for ds in product(range(1,p),repeat=len(support)):
                y=truth.copy()
                for j,d in zip(support,ds):y[j]=(y[j]+d)%p
                vals=y[2:]; beta=(vals[1]-vals[0])%p;alpha=(vals[0]-2*beta)%p
                z=tuple((a-alpha-s*beta)%p for a,s in zip(vals,A[2:]))
                k=next((x for x in z if x),0)
                if k:z=tuple(x*pow(k,-1,p)%p for x in z)
                i=U[z];key=(tuple(vals),i,y[i])
                assert transcripts.setdefault(key,v)==v,('upper collision',key)
                reports[i]+=1;num+=1
    assert num==p*p*(1+6*(p-1)+len(E)*(p-1)**2)
    # For every possible first two queries and third query there is an adversarial reply,
    # then a reply to every fourth query, then a witnessed collision for every fifth.
    seen=set();collisions=0
    for i,j,k,a,fourths in r['lower']:
        assert 0<=i<j<6 and k in set(range(6))-{i,j} and a in (0,1)
        assert (i,j,k) not in seen;seen.add((i,j,k))
        assert len(fourths)==3 and {row[0] for row in fourths}==set(range(6))-{i,j,k}
        for l,b,rest in fourths:
            assert 0<=b<p and len(rest)==2 and {row[0] for row in rest}==set(range(6))-{i,j,k,l}
            for m,(c,worlds) in rest:
                assert 0<=c<p and len(worlds)==2 and worlds[0][1]!=worlds[1][1]
                for x in worlds:
                    assert len(x)==2 and all(type(z)==int and 0<=z<p for z in x)
                    D=tuple(sorted(t for t,y in zip((i,j,k,l,m),(0,0,a,b,c)) if (x[0]+B[t]*x[1])%p!=y))
                    assert len(D)<2 or D in E
                collisions+=1
    assert seen=={(i,j,k) for i,j in combinations(range(6),2) for k in range(6) if k not in (i,j)}
    # Fixed lower bound: for each omitted row, the other row in its source is shared,
    # with the other four rows split into the two other sources. Explicit collisions.
    for slopes in (A,B):
        for omit in range(6):
            g=omit^1;v=1;u=-slopes[g]%p;truth=[(u+s*v)%p for s in slopes]
            y=[0]*6;indices=[i for i in range(6) if i//2!=omit//2]
            for i in indices[:2]:y[i]=truth[i]
            assert tuple(i for i in range(6) if i!=omit and y[i]!=0) in E
            assert tuple(i for i in range(6) if i!=omit and y[i]!=truth[i]) in E
    return dict(raw_reports=num,distinct_transcripts=len(transcripts),query5_counts=dict(reports),lower_prefixes=len(seen),lower_collisions=collisions,fixed_collisions=12)

def main():
    r=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'testigo.json')); out=check(r)
    changes=[]
    for idx in range(len(r['upper_policy'])):
        z=copy.deepcopy(r);z['upper_policy'][idx][1]=1-z['upper_policy'][idx][1];changes.append(z)
    z=copy.deepcopy(r);z['lower'].pop();changes.append(z)
    z=copy.deepcopy(r);z['lower'][0][4].pop();changes.append(z)
    z=copy.deepcopy(r);z['lower'][0][4][0][2].pop();changes.append(z)
    z=copy.deepcopy(r);z['lower'][0][4][0][2][0][1][1][1][1]=z["lower"][0][4][0][2][0][1][1][0][1];changes.append(z)
    z=copy.deepcopy(r);z['allowed_pairs'].pop();changes.append(z)
    # Accepted policy flips can be valid alternative certificates; report rather than hide.
    accepted=[];rejected=[]
    for i,z in enumerate(changes):
        try:check(z);accepted.append(i)
        except AssertionError:rejected.append(i)
    assert all(i in rejected for i in range(13,18))
    print(json.dumps(dict(**out,mutations=len(changes),rejected=rejected,accepted_alternative_policies=accepted),indent=2))
if __name__=='__main__':main()
