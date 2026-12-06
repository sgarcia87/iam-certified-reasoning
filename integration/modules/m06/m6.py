"""IA_m M6: robust observation under a finite union of overlapping fault models.
Binary, static, once-per-slot observations. Explicit finite transcript weights only.
Python 3.10+, standard library. No claim of unconditional or statistical validity.
"""
from itertools import combinations
from functools import lru_cache

class LimitExceeded(RuntimeError): pass

def bits(mask):
    while mask:
        bit=mask & -mask
        yield bit.bit_length()-1
        mask ^= bit

def bitmask(cols, n):
    if len(cols)!=len(set(cols)) or any(type(j)!=int or not 0<=j<n for j in cols):
        raise ValueError('invalid slots')
    return sum(1<<j for j in cols)

def encode(row): return sum(b<<j for j,b in enumerate(row))

def submasks(mask):
    x=mask
    while True:
        yield x
        if not x: break
        x=(x-1)&mask

def build_masks(scenario,n,limit=500000):
    """Return maximal allowed corruptible masks with explicit cause provenance.
    A selected cause permits arbitrary errors in its slots, not mandatory flips.
    Additional transient slots are independently selected, within a hard budget.
    """
    groups=scenario['groups']; F=scenario['F']; E=scenario['E']
    if len(groups)>16 or len({g['name'] for g in groups})!=len(groups): raise ValueError('groups')
    if any(type(g['name'])!=str or not g['name'] for g in groups): raise ValueError('group name')
    if type(F)!=int or not 0<=F<=len(groups) or type(E)!=int or not 0<=E<=n: raise ValueError('bounds')
    masks=[bitmask(g['slots'],n) for g in groups]
    transient=bitmask(scenario.get('transient_slots',list(range(n))),n)
    out={}; count=0
    for sel in combinations(range(len(groups)),F):
        union=0
        for i in sel: union |= masks[i]
        outside=list(bits(transient & ~union))
        for ts in combinations(outside,min(E,len(outside))):
            count+=1
            if count>limit: raise LimitExceeded('fault mask expansion')
            mask=union|sum(1<<j for j in ts)
            out.setdefault(mask,{'scenario':scenario['name'],'causes':[groups[i]['name'] for i in sel],'transient':list(ts),'mask':mask})
    # At-most budgets: any admissible mask is contained in one of these.
    maximal=[]
    for mask in sorted(out,key=lambda a:(-a.bit_count(),a)):
        if not any(mask & ~old==0 for old in maximal): maximal.append(mask)
    return {m:out[m] for m in maximal}

class Planner:
    def __init__(self,problem,limit=150000):
        self.problem=problem; self.y=tuple(problem['labels']); self.cost=tuple(problem['costs']); self.n=len(self.cost); self.N=len(self.y)
        if not 1<=self.N<=64 or not 1<=self.n<=12: raise ValueError('size')
        if any(type(y) not in (str,int) for y in self.y) or any(type(c)!=int or c<=0 for c in self.cost):raise ValueError('labels/costs')
        if len(problem['rows'])!=self.N or any(len(row)!=self.n or any(type(v)!=int or v not in (0,1) for v in row) for row in problem['rows']):raise ValueError('rows')
        self.rows=tuple(map(encode,problem['rows']));self.full=(1<<self.n)-1
        sc=problem['scenarios']
        if not sc or len(sc)>16 or len({s['name'] for s in sc})!=len(sc) or any(type(s['name'])!=str for s in sc):raise ValueError('scenarios')
        self.models={s['name']:build_masks(s,self.n) for s in sc}
        self.fm={}
        for model in self.models.values():
            for m,w in model.items(): self.fm.setdefault(m,w)
        self.masks=tuple(self.fm)
        # Compress the union for robust candidate filtering; retain model provenance separately.
        self.masks=tuple(m for m in sorted(self.fm,key=lambda a:(-a.bit_count(),a)) if not any(m!=k and m&~k==0 for k in self.fm))
        a=o=0
        for j,v in problem.get('history',[]):
            if type(j)!=int or not 0<=j<self.n or a>>j&1 or type(v)!=int or v not in (0,1):raise ValueError('history')
            a|=1<<j; o|=v<<j
        self.root=(a,o);self.limit=limit;self.calls=0
        # Optional integer joint mass on (state, complete transcript); does not shrink the robust support.
        self.weights={}
        for i,r,w in problem.get('weights',[]):
            if type(i)!=int or not 0<=i<self.N or type(r)!=int or not 0<=r<=self.full or type(w)!=int or w<0:raise ValueError('weights')
            if not any((self.rows[i]^r)&~m==0 for m in self.masks):raise ValueError('weight outside robust support')
            self.weights[r]=self.weights.get(r,0)+w
        self.has_weights='weights' in problem
        if self.has_weights and not sum(self.weights.values()):raise ValueError('zero total mass')
        self.wvalues={};self.wpick={};self.pvalues={};self.ppick={}
        # Per-instance caches: no global retention of old Planner instances.
        self.live=lru_cache(None)(self.live)
        self.mass=lru_cache(None)(self.mass)
        self.collision=lru_cache(None)(self.collision)

    def tick(self):
        self.calls+=1
        if self.calls>self.limit:raise LimitExceeded('Bellman state limit')

    def live(self,a,o):
        return tuple((i,tuple(m for m in self.masks if ((row^o)&a)&~m==0)) for i,row in enumerate(self.rows) if any(((row^o)&a)&~m==0 for m in self.masks))

    def labels(self,a,o):return {self.y[i] for i,ms in self.live(a,o)}

    def by_model(self,a,o):
        return {name:[i for i,row in enumerate(self.rows) if any(((row^o)&a)&~m==0 for m in model)] for name,model in self.models.items()}

    def mass(self,a,o):return sum(w for r,w in self.weights.items() if r&a==o)

    def collision(self,a,o):
        live=self.live(a,o);remaining=self.full^a
        for (i,mi),(k,mk) in combinations(live,2):
            if self.y[i]==self.y[k]:continue
            d=(self.rows[i]^self.rows[k])&remaining
            for u in mi:
                for v in mk:
                    if d&~(u|v):continue
                    r=o|((self.rows[i]^(d&u))&remaining)
                    assert (r^self.rows[i])&~u==0 and (r^self.rows[k])&~v==0
                    return {'states':[i,k],'report':r,'explanations':[self.fm[u],self.fm[v]]}
        return None

    def children(self,a,o,j):
        bit=1<<j
        return [(b,a|bit,o|(b*bit)) for b in (0,1) if self.live(a|bit,o|(b*bit))]

    def worst(self,a,o):
        key=(a,o)
        if key in self.wvalues:return self.wvalues[key]
        self.tick(); L=self.labels(a,o);pick=None
        if len(L)<=1: val=0
        elif self.collision(a,o) is not None:val=None
        else:
            vals=[]
            for j in bits(self.full^a):
                cc=[self.worst(aa,oo) for b,aa,oo in self.children(a,o,j)]
                if all(c is not None for c in cc): vals.append((self.cost[j]+max(cc),j))
            assert vals
            val,pick=min(vals)
        self.wvalues[key]=val;self.wpick[key]=pick;return val

    def weighted(self,a,o,budget,full):
        """(covered mass, accumulated weighted cost), or None if full guarantee impossible.
        Partial mode can stop safely even when no guaranteed plan exists.
        Full mode certifies all allowed transcripts, including zero-mass ones.
        """
        key=(a,o,budget,full)
        if key in self.pvalues:return self.pvalues[key]
        self.tick();L=self.labels(a,o);M=self.mass(a,o);pick=None
        if len(L)<=1:val=(M if L else 0,0)
        elif full and ((w:=self.worst(a,o)) is None or w>budget):val=None
        else:
            val=None if full else (0,0)
            for j in bits(self.full^a):
                if self.cost[j]>budget:continue
                cc=[self.weighted(aa,oo,budget-self.cost[j],full) for b,aa,oo in self.children(a,o,j)]
                if any(c is None for c in cc):continue
                v=(sum(c[0] for c in cc),M*self.cost[j]+sum(c[1] for c in cc))
                if val is None or (v[0],-v[1])>(val[0],-val[1]):val,pick=v,j
        self.pvalues[key]=val;self.ppick[key]=pick;return val

    def make_tree(self,a,o,budget=None,full=False):
        j=self.wpick[(a,o)] if budget is None else self.ppick[(a,o,budget,full)]
        L=self.labels(a,o)
        if len(L)==0:return {'status':'inconsistent'}
        if len(L)==1:return {'status':'identified','label':next(iter(L))}
        if j is None:
            w=self.collision(a,o)
            return {'status':'abstain','candidates':sorted(i for i,ms in self.live(a,o)),'witness':w}
        return {'query':j,'branches':[{'answer':b,'child':self.make_tree(aa,oo,None if budget is None else budget-self.cost[j],full)} for b,aa,oo in self.children(a,o,j)]}

    def plan(self,mode='worst',budget=None):
        a,o=self.root;W=self.worst(a,o)
        if mode not in ('worst','full','partial'):raise ValueError('mode')
        if mode=='worst':
            tree=self.make_tree(a,o);val=None;budget=None
        else:
            if not self.has_weights:raise ValueError('explicit joint weights required')
            if budget is None:budget=W if mode=='full' and W is not None else sum(self.cost)
            if type(budget)!=int or budget<0:raise ValueError('budget')
            val=self.weighted(a,o,budget,mode=='full')
            tree=self.make_tree(a,o,budget,mode=='full') if val is not None else None
        return {'mode':mode,'budget':budget,'minimum_worst':W,'value':list(val) if val is not None else None,'mass':self.mass(a,o),
                'tree':tree,'models':self.by_model(a,o),'collision':self.collision(a,o),'calls':self.calls}

    def execute(self,tree,report):
        """Return conditional verdict and cost; unseen outcomes outside model are inconsistent."""
        a,o=self.root;cost=0
        if type(report)!=int or not 0<=report<=self.full or report&a!=o:raise ValueError('report/history mismatch')
        while 'query' in tree:
            j=tree['query'];b=report>>j&1;cost+=self.cost[j];a|=1<<j;o|=b<<j
            child=next((x['child'] for x in tree['branches'] if x['answer']==b),None)
            if child is None:return {'status':'inconsistent','cost':cost,'asked':a,'ones':o}
            tree=child
        return {**tree,'cost':cost,'asked':a,'ones':o}
