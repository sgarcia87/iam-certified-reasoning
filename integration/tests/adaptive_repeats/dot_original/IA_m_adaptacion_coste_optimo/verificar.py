"""Weighted coordinate reads: explicit-state minimax and exhaustive F_19 replay."""
from itertools import product
from functools import lru_cache
import random,json

def formula(w,e):
    w=sorted(w, reverse=True)
    return (e+1)*sum(w)+e*max(c-sum(w[i+1:]) for i,c in enumerate(w))

def minimax(w,e,q):
    states=list(product(range(q),repeat=len(w)))
    @lru_cache(None)
    def visit(s):
        objectives=set()
        totals=tuple(map(sum,s))
        for x in states:
            if sum(totals[i]-s[i][v] for i,v in enumerate(x))<=e:
                objectives.add(sum(x)%q)
                if len(objectives)>1:break
        if len(objectives)<2:return 0
        options=[]
        for i,c in enumerate(w):
            if totals[i]>=2*e+1:continue
            kids=[]
            for j in range(q):
                if s[i][j] in s[i][:j]:continue
                add=list(s[i]);add[j]+=1
                kids.append(visit(s[:i]+(tuple(sorted(add)),)+s[i+1:]))
            options.append(c+max(kids))
        assert options
        return min(options)
    found=visit(((0,)*q,)*len(w))
    return found,visit.cache_info().currsize

rng=random.Random(6061841)
cases=[]
for k,q,e in [(k,2,e) for k in range(1,5) for e in range(4)]+[(k,3,e) for k in range(1,4) for e in range(3)]:
    for _ in range(2):
        w=[rng.randint(1,11) for _ in range(k)]
        got,n=minimax(w,e,q);want=formula(w,e)
        assert got==want,(w,q,e,got,want)
        cases.append(dict(costs=w,alphabet=q,errors=e,optimum=got,fixed=(2*e+1)*sum(w),states=n))

def transcripts(q,w,e):
    n=0;worst=0
    for u,v in product(range(q),repeat=2):
        vals=((10*u-v)%q,(-u)%q)
        seen={}
        for pos,wrong in [(-1,0)]+list(product(range(5),range(1,q))):
            used=0; remaining=e; chosen=[]; trail=[]; total=0
            for i,truth in enumerate(vals):
                counts=[0]*q
                while max(counts)<=remaining:
                    resp=(truth+(wrong if pos==used else 0))%q
                    used+=1; counts[resp]+=1; total+=w[i];trail.append((i,resp))
                win=counts.index(remaining+1)
                remaining-=sum(counts)-counts[win]
                chosen.append(win)
            a,b=chosen
            assert (-a-10*b)%q==v
            seen[tuple(trail)]=total
        n+=len(seen);worst=max(worst,max(seen.values()))
    return n,worst
n,worst=transcripts(19,[5,2],1)
n2,worst2=transcripts(19,[2,5],1)
assert (worst,worst2)==(17,19)
print(json.dumps(dict(independent_minimax=len(cases),memoized_states=sum(c['states'] for c in cases),
mod19=dict(costs=[5,2],fixed=21,adaptive=worst,transcripts=n,reversed_cost_order=worst2,reversed_transcripts=n2),cases=cases),indent=2))
