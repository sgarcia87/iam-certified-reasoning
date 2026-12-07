"""Direct adapter of the original deterministic selector. Strip diagnostics,
validate wire shape; original mathematical verifiers remain authoritative.
"""
from model import phase_model,obj,integer,need
from selector import select_fixed,verify_fixed
from adaptive import Game
OPS=('phase_probe_fixed','phase_probe_adaptive')
def parse(q):
    obj(q,'module operation problem');need(q['module']=='m07' and q['operation'] in OPS);p=q['problem'];ad=q['operation']==OPS[1]
    obj(p,'model bins' if ad else 'model');M=phase_model(p['model']);return (M,integer(p['bins'],2,24) if ad else None)
def produce(q):
    M,b=parse(q);c=select_fixed(M,4096) if b is None else Game(M,b,world_limit=10000,state_limit=2400).solve()
    c.pop('states',None);c.pop('examined',None);return c

def shape_fixed(c):
    ok=c['status']=='optimal';need(ok or c['status']=='infeasible');obj(c,'status cost plan upper lower' if ok else 'status lower')
    need(type(c['lower']) is list)
    if ok:
        need(type(c['upper']) is list and type(c['plan']) is list)
        def tree(t):
            need(type(t) is dict)
            if 'negative_cycle' in t:obj(t,'negative_cycle');need(type(t['negative_cycle']) is list)
            else:obj(t,'all_lifts');need(type(t['all_lifts']) is list);[tree(x) for x in t['all_lifts']]
        for r in c['upper']:obj(r,'pair refutation');tree(r['refutation'])
    for r in c['lower']:obj(r,'plan pair witness')
def shape_adaptive(c):
    ok=c['status']=='optimal';need(ok or c['status']=='infeasible');obj(c,'status cost upper lower' if ok else 'status lower')
    def up(t):
        if 'label' in t:obj(t,'label')
        else:
            obj(t,'action branches');need(type(t['branches']) is list)
            for r in t['branches']:obj(r,'bin next');up(r['next'])
    def down(t):
        obj(t,'all_actions');need(type(t['all_actions']) is list)
        for r in t['all_actions']:obj(r,'action bin next');down(r['next'])
    if ok:up(c['upper'])
    down(c['lower'])
def check(q,c):
    try:
        M,b=parse(q)
        if b is None:shape_fixed(c);return verify_fixed(M,c,4096)
        shape_adaptive(c);return Game(M,b,world_limit=10000,state_limit=2400).verify(c)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,RecursionError,AssertionError):return False
