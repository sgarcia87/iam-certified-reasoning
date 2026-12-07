#!/usr/bin/env python3
"""Read an already certified adaptive plan. No fresh search; verifier first."""
import argparse,sys
from pathlib import Path
import iam_observation as api
from model import Model,need
from joint import actkey,state_id
from contract import strict_loads,canonical,MAX_REQUEST

def progress(q,r,h,timeout=60):
    with api.Gateway() as g:need(g.verify_record(q,r,timeout),'record not verified')
    M=Model(q);c=r['result']['certificate'];nodes=c['nodes'];s=M.root;cost=0
    need(type(h) is list and len(h)<=len(M.probes),'invalid history')
    for j,x in enumerate(h):
        n=nodes[state_id(s)];need(n['action'] is not None,'history continues after terminal or unattainable state');need(type(x) is list and len(x)==3 and all(type(y) is int for y in x) and x[:2]==n['action'],'history does not follow policy');a=tuple(x[:2]);b=x[2];i,k=a;_,kind,data=M.probes[i][2][k-1];nb=len(data) if kind=='phase' else len(data[1]);need(0<=b<nb,'invalid report bin');cost+=M.cost(s,a);children=dict(M.children(s,a));
        if b not in children:
            need(j==len(h)-1,'history continues after inconsistent report');return {'status':'incompatible','range':None,'spent':cost,'next':None,'remaining_worst_cost':None}
        s=children[b]
    n=nodes[state_id(s)];a=n['action'];status='incompatible' if n['range'] is None else 'bounded' if n['value']==0 else 'unattainable' if n['value'] is None else 'awaiting';nxt=None if a is None else {'probe':a[0],'name':M.probes[a[0]][0],'level':a[1],'cost':M.cost(s,tuple(a))}
    return {'status':status,'range':n['range'],'spent':cost,'next':nxt,'remaining_worst_cost':n['value']}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('request');p.add_argument('record');p.add_argument('history');p.add_argument('--timeout',type=float,default=60);a=p.parse_args()
    try:
        raw=Path(a.history).read_bytes();need(len(raw)<=MAX_REQUEST);r=progress(api.prev.base.read(a.request,request=True),api.prev.base.read(a.record),strict_loads(raw),a.timeout);sys.stdout.buffer.write(canonical(r)+b'\n');return 0
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError,OSError) as e:print(str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
