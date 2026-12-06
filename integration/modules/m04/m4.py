"""M4: exact cost-sensitive adaptive observation on a finite deterministic table.
Python 3.10+, standard library. All cost/probability arithmetic is integral.
"""
from collections import defaultdict


class LimitExceeded(RuntimeError):
    """No exact verdict was obtained within the configured computational cap."""


def valid_value(x):
    return type(x) in (str, int)


def validate(target, rows, costs, weights):
    n, m = len(target), len(rows)
    if not (1 <= n <= 64 and 0 <= m <= 16):
        raise ValueError('scope: 1–64 states, 0–16 observations')
    if not all(valid_value(x) for x in target):
        raise ValueError('target values must be int or str (not bool)')
    if any(len(r) != n or not all(valid_value(x) for x in r) for r in rows):
        raise ValueError('invalid observation row')
    if len(costs) != m or len(weights) != n or any(type(x) != int or x <= 0 for x in [*costs, *weights]):
        raise ValueError('costs and prior weights must be positive integers')


class Planner:
    def __init__(self, target, rows, costs=None, weights=None, max_entries=100000):
        costs = [1]*len(rows) if costs is None else list(costs)
        weights = [1]*len(target) if weights is None else list(weights)
        validate(target, rows, costs, weights)
        if type(max_entries) != int or max_entries < 1:
            raise ValueError('max_entries must be a positive integer')
        self.y, self.rows = tuple(target), tuple(map(tuple,rows))
        self.costs, self.weights = tuple(costs), tuple(weights)
        self.n, self.m = len(target), len(rows)
        self.root = (1 << self.n)-1
        self.max_entries = max_entries
        self.wtab, self.etab = {}, {}
        self._mass_cache, self._parts_cache = {}, {}
        self.label_masks = self._masks(self.y)
        self.row_masks = [self._masks(row) for row in self.rows]

    @staticmethod
    def _masks(row):
        masks = defaultdict(int)
        for i,v in enumerate(row):
            masks[v] |= 1<<i
        return tuple(masks.items())

    def mass(self,s):
        if s not in self._mass_cache:
            self._mass_cache[s]=sum(w for i,w in enumerate(self.weights) if s>>i&1)
        return self._mass_cache[s]

    def pure(self,s):
        return any(s & mask == s for _,mask in self.label_masks)

    def parts(self,s,q):
        if (s,q) not in self._parts_cache:
            self._parts_cache[s,q]=tuple((v,s&mask) for v,mask in self.row_masks[q] if s&mask)
        return self._parts_cache[s,q]

    def actions(self,s):
        for q in range(self.m):
            b=self.parts(s,q)
            if len(b)>1:
                yield q,b

    def cap(self):
        if len(self.wtab)+len(self.etab) >= self.max_entries:
            raise LimitExceeded('exact planning table limit reached; no certificate issued')

    def worst(self,s):
        if s in self.wtab:
            return self.wtab[s]
        if self.pure(s):
            best=0
        else:
            best=None
            for q,b in self.actions(s):
                kids=[self.worst(t) for _,t in b]
                if any(k is None for k in kids):
                    continue
                v=self.costs[q]+max(kids)
                best=v if best is None else min(best,v)
        self.cap()
        self.wtab[s]=best
        return best

    def expected_numerator(self,s,budget):
        """min sum_i weight_i * remaining cost_i, with path cost <= budget."""
        key=(s,budget)
        if key in self.etab:
            return self.etab[key][0]
        w=self.worst(s)
        if w is None or w>budget:
            best=(None,None)
        elif self.pure(s):
            best=(0,None)
        else:
            best=(None,None)
            for q,b in self.actions(s):
                c=self.costs[q]
                if c>budget or any(self.worst(t) is None or self.worst(t)>budget-c for _,t in b):
                    continue
                vals=[self.expected_numerator(t,budget-c) for _,t in b]
                assert all(v is not None for v in vals)
                num=c*self.mass(s)+sum(vals)
                if best[0] is None or (num,q)<best:
                    best=(num,q)
        self.cap()
        self.etab[key]=best
        return best[0]

    def tree(self,s,b):
        if self.pure(s):
            return {'label':next(v for v,m in self.label_masks if s&m==s)}
        num,q=self.etab[(s,b)]
        assert num is not None
        return {'query':q,'branches':[{'value':v,'child':self.tree(t,b-self.costs[q])} for v,t in self.parts(s,q)]}

    def witness(self):
        seen={}
        for i,y in enumerate(self.y):
            sig=tuple(row[i] for row in self.rows)
            if sig in seen and self.y[seen[sig]]!=y:
                return [seen[sig],i]
            seen[sig]=i
        return None

    def plan(self,budget=None):
        """Default: minimize worst cost, then expected cost with that global budget.
        An explicit integer budget optimizes expected cost subject to that cap.
        budget=sum(costs) suffices for unconstrained minimum expected cost.
        """
        if budget is not None and (type(budget)!=int or budget<0):
            raise ValueError('budget must be a nonnegative integer')
        w=self.worst(self.root)
        out={'problem':{'target':list(self.y),'rows':[list(r) for r in self.rows],
                        'costs':list(self.costs),'weights':list(self.weights)},
             'minimum_worst':w,'budget':budget,'mass':sum(self.weights)}
        if w is None:
            out.update(status='impossible',witness=self.witness())
        elif budget is not None and budget<w:
            out.update(status='over_budget')
        else:
            b=w if budget is None else budget
            e=self.expected_numerator(self.root,b)
            assert e is not None
            out.update(status='solved',budget=b,numerator=e,tree=self.tree(self.root,b))
        # Tables include all alternatives evaluated, not only the selected tree.
        # Export only reachable proof obligations for this root and budget.
        wkeys=set(); ekeys=set()
        def wvisit(s):
            if s in wkeys:return
            wkeys.add(s)
            if not self.pure(s):
                for _,parts in self.actions(s):
                    for _,t in parts:wvisit(t)
        def evisit(s,b):
            if (s,b) in ekeys:return
            ekeys.add((s,b))
            if self.pure(s):return
            for q,parts in self.actions(s):
                c=self.costs[q]
                if c<=b and all(self.worst(t) is not None and self.worst(t)<=b-c for _,t in parts):
                    for _,t in parts:evisit(t,b-c)
        wvisit(self.root)
        if out['status']=='solved': evisit(self.root,out['budget'])
        out['proof']={'worst':[[s,self.wtab[s]] for s in sorted(wkeys)],
                      'expected':[[s,b,self.etab[(s,b)][0]] for s,b in sorted(ekeys)]}
        return out
