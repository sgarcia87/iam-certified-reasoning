"""Small explicit geometry witness, independent of the bitset census."""
from itertools import product,combinations
from functools import lru_cache
import json
P=11
A=(0,1,2,3,4,5); B=(0,1,2,3,5,7)
E=((0,1),(2,3),(4,5),(0,4),(0,5),(1,2),(1,3),(2,4),(3,5))
X=list(product(range(P),repeat=2))
M={frozenset(s) for s in E}|{frozenset([i]) for i in range(6)}|{frozenset()}

def make(slopes):
    @lru_cache(None)
    def candidates(I,y):
        return tuple(x for x in X if frozenset(i for i,a in zip(I,y) if (x[0]+slopes[i]*x[1])%P!=a) in M)
    def collision(I,y):
        C=candidates(I,y)
        if C:
            x=C[0];z=next((z for z in C if z[1]!=x[1]),None)
            if z is not None:return [x,z]
    def bad_answer(I,y,i):
        for a in range(P):
            c=collision(I+(i,),y+(a,))
            if c:return [a,c]
    return candidates,bad_answer

def produce():
    ca,bad=make(A);I=(2,3,4,5);policy=[]
    for y in [(0,0,0,0),(0,0,0,1)]+[(0,0,1,t) for t in range(P)]:
        i=next(i for i in (0,1) if bad(I,y,i) is None)
        policy.append([y,i])
    cb,bad=make(B);lower=[]
    # First two distinct rows may always be answered zero. For any third,
    # pick a third answer 0 or 1 for which every fourth choice has a trap.
    for i,j in combinations(range(6),2):
        for k in range(6):
            if k in (i,j):continue
            for a in (0,1):
                fourth=[]
                for l in range(6):
                    if l in (i,j,k):continue
                    for b in range(P):
                        I=(i,j,k,l);y=(0,0,a,b)
                        rest=[(m,bad(I,y,m)) for m in range(6) if m not in I]
                        if all(w for m,w in rest):
                            fourth.append([l,b,rest]);break
                if len(fourth)==3:
                    lower.append([i,j,k,a,fourth]);break
            else:raise AssertionError((i,j,k))
    return dict(p=P,slopes_A=A,slopes_B=B,allowed_pairs=E,upper_first_four=[2,3,4,5],upper_policy=policy,lower=lower)

if __name__=='__main__':print(json.dumps(produce(),indent=2))
