#!/usr/bin/env python3
"""Follow a verified two-probe policy at exact rational readings, no optimization."""
from pathlib import Path
import sys,argparse
sys.dont_write_bytecode=True
import iam_continuous as api
from contract import canonical
sys.path.insert(0,str(Path(__file__).resolve().parent/'continuous'))
from adapter import parse,q,need,probe
from verificar import Data

def progress(req,record,history,timeout=60):
    op,p=parse(req);need(op=='affine_probe_adaptive2','only affine adaptive policy')
    with api.Gateway() as g:need(g.verify_record(req,record,timeout),'record not verified')
    return follow_verified(p,record['result']['certificate'],history)

def follow_verified(p,c,history):
    D=Data(p);need(type(history) is list and len(history)<=2,'invalid history')
    intervals=[(k,q(0),q(1)) for k in range(len(D.S))]
    bound=None if c['bound'] is None else q(c['bound']);spent=q(0);next_probe=c['first'];used=[]
    if bound is None:need(not history,'no guaranteed policy')
    for pos,row in enumerate(history):
        need(type(row) is list and len(row)==2,'invalid reading row');i,y=row;probe(i,D.n);y=q(y)
        need(i==next_probe and i not in used,'history does not follow certified policy');used.append(i);spent+=D.c[i]
        filtered=[]
        for k,lo,hi in intervals:
            a,b=D.S[k][i+1];r=D.r[i]
            if b:
                x,z=sorted(((y-r-a)/b,(y+r-a)/b));lo=max(lo,x);hi=min(hi,z)
            elif abs(y-a)>r:continue
            if lo<=hi:filtered.append((k,lo,hi))
        intervals=filtered
        if not intervals:
            need(pos==len(history)-1,'history continues after incompatible reading')
            return {'status':'incompatible','range':None,'spent':str(spent),'next':None,'remaining_worst_cost':None}
        if pos==0:
            found=[j for a,b,j in c['policy'] if (q(a)==q(b)==y or q(a)<y<q(b))];need(len(found)==1,'policy coverage error');next_probe=found[0]
        else:next_probe=None
    values=[D.at((k,t),0) for k,l,u in intervals for t in (l,u)];lo,hi=min(values),max(values)
    if bound is not None and next_probe is None:need(hi-lo<=D.tol,'policy terminal width violated')
    remaining=None if bound is None else bound if not used else (D.c[next_probe] if next_probe is not None else q(0))
    status='unattainable' if bound is None else 'bounded' if next_probe is None else 'awaiting'
    return {'status':status,'range':[str(lo),str(hi)],'width':str(hi-lo),'spent':str(spent),'next':None if next_probe is None else {'probe':next_probe,'cost':str(D.c[next_probe])},'remaining_worst_cost':None if remaining is None else str(remaining)}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('request');a.add_argument('record');a.add_argument('history');a.add_argument('--timeout',type=float,default=60);x=a.parse_args()
    try:
        out=progress(api.base.read(x.request,request=True),api.base.read(x.record),api.base.read(x.history),x.timeout);sys.stdout.buffer.write(canonical(out)+b'\n');return 0
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError,RecursionError,UnicodeError,OSError) as e:print(str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
