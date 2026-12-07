"""Generate adversarial and positive cases for the formally sound hybrid checker."""
import json,copy
from pathlib import Path
cases=[]
def add(label,r,expected,start=None):
    cases.append(dict(label=label,start=r['start'] if start is None else str(start),cap=r['cap'],raw=json.dumps(r,separators=(',',':')),expected=expected))
for p in ('hybrid39.json','hybrid80.json'):
    r=json.loads(Path(p).read_text());add('historical '+p,r,r['candidate'])
    for label,mutate in [
        ('missing gap',lambda b:b['skipped'].pop()),
        ('fractional divisor',lambda b:b['skipped'].__setitem__(0,['divisor',3.5])),
        ('boolean divisor',lambda b:b['skipped'].__setitem__(0,['divisor',True])),
        ('wrong divisor',lambda b:b['skipped'].__setitem__(0,['divisor',1])),
        ('zero cofactor',lambda b:b['steps'][-1].__setitem__(1,'0')),
        ('singular curve',lambda b:b['steps'][-1].__setitem__(slice(2,5),['0','0','0'])),
        ('missing last curve',lambda b:b['steps'].pop()),
        ('bad terminal witness',lambda b:b['terminal']['factors'][0].__setitem__('a','1')),
        ('wrong terminal prime',lambda b:b.__setitem__('terminal',{'kind':'prime','n':'2'})),
        ('wrong root',lambda b:b['steps'][0].__setitem__(0,'23')),
        ('noncanonical coordinate',lambda b:b['steps'][-1].__setitem__(3,b['steps'][-1][0])),
    ]:
        b=copy.deepcopy(r);mutate(b);add(label,b,None)
    add('detached start',r,None,start=int(r['start'])+1)
r=json.loads(Path('hybrid600.json').read_text());add('historical 601-digit chain',r,r['candidate'])
print(json.dumps(cases,separators=(',',':')))
