"""Producer and proof replay for M09+homometry. No optimizer in checker.
Every Bellman action and every possible report is covered in a finite DAG.
"""
from functools import lru_cache
from model import Model,need,obj,MAX_STATES,MAX_PROOFS,state_id
from contract import digest,canonical
from verify import check as moment_check
from fractions import Fraction as F

def actkey(a):return f'{a[0]}:{a[1]}'
def wire_range(r):return None if r is None else list(map(str,r))
def outcome(nodes,root,plan):
    """One counterexample history if this pre-paid fixed plan fails; else None."""
    @lru_cache(None)
    def rec(k,i):
        n=nodes[k]
        if n['range'] is None or n['value']==0:return None
        if i==len(plan):return ()
        a=plan[i]
        for b,child in n['children'][actkey(a)]:
            w=rec(child,i+1)
            if w is not None:return ((a[0],a[1],b),)+w
        return None
    return rec(root,0)
def acts(p):return tuple((i,k) for i,k in enumerate(p) if k)
def fixed_proof(M,nodes,root):
    lower=[]
    for c,p in M.plans():
        path=outcome(nodes,root,acts(p))
        if path is None:return {'status':'optimal','cost':c,'plan':list(p),'lower':[x for x in lower if M.plan_cost(x['plan'])<c]}
        lower.append({'plan':list(p),'history':[list(a) for a in path]})
    return {'status':'infeasible','lower':lower}
def fixed_check(M,nodes,root,proof):
    need(type(proof) is dict);st=proof['status']
    allp=dict((p,c) for c,p in M.plans());
    if st=='optimal':
        obj(proof,'status cost plan lower');p=tuple(proof['plan']);need(all(type(i) is int for i in p) and p in allp and type(proof['cost']) is int and proof['cost']==allp[p]);need(outcome(nodes,root,acts(p)) is None);required={p for p,c in allp.items() if c<proof['cost']}
    else:
        need(st=='infeasible');obj(proof,'status lower');required=set(allp)
    seen=set();need(type(proof['lower']) is list)
    for row in proof['lower']:
        obj(row,'plan history');p=tuple(row['plan']);need(all(type(x) is int for x in p) and p in required and p not in seen);seen.add(p);a=acts(p);h=row['history'];need(type(h) is list and len(h)==len(a));k=root
        for x,act in zip(h,a):
            need(type(x) is list and len(x)==3 and all(type(y) is int for y in x) and tuple(x[:2])==act);node=nodes[k];need(node['range'] is not None and node['value']!=0);ch=dict(node['children'][actkey(act)]);need(x[2] in ch);k=ch[x[2]]
        need(nodes[k]['range'] is not None and nodes[k]['value']!=0)
    need(seen==required)

def produce(q):
    from solve import produce as moments
    M=Model(q);nodes={};pool={}
    def visit(s):
        k=state_id(s)
        if k in nodes:return k
        need(len(nodes)<MAX_STATES,'joint state budget');nodes[k]=None;cs=[]
        for z in M.subproblems(s):
            h=digest(z)
            if h not in pool:
                need(len(pool)<MAX_PROOFS,'moment proof budget');pool[h]=moments(z);need(moment_check(z,pool[h]),'M09 producer invalid')
            cs.append(pool[h])
        r=M.range_from(cs);children={};v=None;chosen=None
        if r is not None:
            if M.terminal(r):v=0
            else:
                for a in M.actions(s):
                    rows=[[b,visit(t)] for b,t in M.children(s,a)];children[actkey(a)]=rows
                    feasible=[nodes[j] for b,j in rows if nodes[j]['range'] is not None];need(feasible,'no covered report')
                    if all(n['value'] is not None for n in feasible):
                        c=M.cost(s,a)+max(n['value'] for n in feasible)
                        if v is None or c<v:v=c;chosen=list(a)
        nodes[k]={'range':wire_range(r),'value':v,'action':chosen,'children':children};return k
    root=visit(M.root);n=nodes[root];fixed=None if n['range'] is None else fixed_proof(M,nodes,root)
    return {'status':'incompatible' if n['range'] is None else 'infeasible' if n['value'] is None else 'optimal','root':root,'range':n['range'],'adaptive_cost':n['value'],'fixed':fixed,'nodes':nodes,'moment_proofs':pool}

def check(q,c):
    try:
        M=Model(q);obj(c,'status root range adaptive_cost fixed nodes moment_proofs');nodes=c['nodes'];pool=c['moment_proofs'];need(type(nodes) is dict and type(pool) is dict and len(nodes)<=MAX_STATES and len(pool)<=MAX_PROOFS);seen=set();checked=set()
        def visit(s):
            k=state_id(s)
            if k in seen:return k
            n=nodes[k];obj(n,'range value action children');cs=[]
            for z in M.subproblems(s):
                h=digest(z);cert=pool[h]
                if h not in checked:need(moment_check(z,cert),'invalid M09 witness');checked.add(h)
                cs.append(cert)
            r=M.range_from(cs);need(n['range']==wire_range(r));ch=n['children'];need(type(ch) is dict)
            if r is None or M.terminal(r):
                need(ch=={} and n['action'] is None and (n['value'] is None if r is None else type(n['value']) is int and n['value']==0))
            else:
                aa=M.actions(s);need(set(ch)=={actkey(a) for a in aa});costs={}
                for a in aa:
                    expected=[[b,visit(t)] for b,t in M.children(s,a)];need(canonical(ch[actkey(a)])==canonical(expected),'missing or changed response');feasible=[nodes[j] for b,j in expected if nodes[j]['range'] is not None];need(feasible)
                    if all(x['value'] is not None for x in feasible):costs[a]=M.cost(s,a)+max(x['value'] for x in feasible)
                if costs:
                    val=min(costs.values());need(type(n['value']) is int and n['value']==val);a=n['action'];need(type(a) is list and len(a)==2 and all(type(x) is int for x in a) and costs.get(tuple(a))==val)
                else:need(n['value'] is None and n['action'] is None)
            seen.add(k);return k
        root=visit(M.root);need(root==c['root'] and seen==set(nodes) and checked==set(pool));n=nodes[root];need(canonical(c['range'])==canonical(n['range']) and canonical(c['adaptive_cost'])==canonical(n['value']));status='incompatible' if n['range'] is None else 'infeasible' if n['value'] is None else 'optimal';need(c['status']==status)
        if status=='incompatible':need(c['fixed'] is None)
        else:fixed_check(M,nodes,root,c['fixed'])
        return True
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,RecursionError,AssertionError):return False
