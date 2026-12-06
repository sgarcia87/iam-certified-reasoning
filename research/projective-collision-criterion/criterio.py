"""Exact depth-five criterion for six distinct slope probes, pair faults.
No enumeration of states or reports. F_p, p prime >=7, target slope coordinate.
"""
from itertools import combinations
from collections import defaultdict
from functools import lru_cache
N=tuple(range(6)); BASE=((0,1),(2,3),(4,5)); CROSS=tuple(x for x in combinations(N,2) if x not in BASE)
M=4096; ALL=(1<<M)-1
FLAGS={x:ALL for x in BASE}
FLAGS.update({x:sum(1<<j for j in range(M) if j>>i&1) for i,x in enumerate(CROSS)})

def geometry(p,s):
    assert len(s)==6 and len(set(x%p for x in s))==6
    def residual(I,y):
        i,j,*tail=I; b=(y[j]-y[i])*pow((s[j]-s[i])%p,-1,p)%p;a=(y[i]-s[i]*b)%p
        z=tuple((y[k]-a-s[k]*b)%p for k in tail)
        n=next((x for x in z if x),0)
        if not n:return None
        return tuple(x*pow(n,-1,p)%p for x in z)
    # table I, last: residual line -> bitset of families admitting a collision
    bad={}
    for I in combinations(N,4):
        for last in set(N)-set(I):
            J=tuple(sorted(I+(last,))); d=defaultdict(int)
            for g in J:
                R=tuple(k for k in J if k!=g)
                for pair in combinations(R,2):
                    other=tuple(k for k in R if k not in pair)
                    if pair>other:continue
                    # truth x=0 and z=(-s_g,1), common report z on pair, 0 otherwise
                    y={k:((s[k]-s[g])%p if k in pair else 0) for k in I}
                    line=residual(I,y);assert line is not None
                    d[line]|=FLAGS[pair]&FLAGS[other]
            bad[I,last]=d
    traps={}
    for I in combinations(N,4):
        i,j=sorted(set(N)-set(I));a,b=bad[I,i],bad[I,j]
        traps[I]={v:a[v]&b[v] for v in a.keys()&b.keys() if a[v]&b[v]}
    wins=0; triples={}
    for T in combinations(N,3):
        win0=win1=0
        for k in set(N)-set(T):
            I=tuple(sorted(T+(k,)));y={i:int(i==k) for i in I};ker=residual(I,y);assert ker is not None
            b0=traps[I].get(ker,0);b1=0
            for v,w in traps[I].items():
                if v!=ker:b1|=w
            win0|=ALL^b0;win1|=ALL^b1
        triples[T]=(win0,win1);wins|=win0&win1
    return wins, triples, traps

def exact_min5(p,s,family):
    return bool(geometry(p,s)[0]>>family&1)

if __name__=='__main__':
    import json
    out=[]
    for p,s in [(7,(0,1,2,3,4,5)),(7,(0,1,2,4,3,5)),(11,(0,1,2,3,4,5)),(11,(0,1,2,3,5,7)),(13,(0,1,2,3,4,5)),(19,(0,1,2,3,4,5)),(19,(17,0,1,2,3,4))]:
        w,t,tr=geometry(p,s);out.append(dict(p=p,slopes=s,total=w.bit_count(),dot_witness=bool(w>>2646&1),old_witness=bool(w>>2364&1),winning_by_added=[sum(bool(w>>j&1) for j in range(M) if j.bit_count()==k) for k in range(13)]))
    print(json.dumps(out,indent=2))
