from random import Random
from copy import deepcopy
from collections import Counter
import json
from generar import generate
from verificar import verify

S=[[[0,'1/20'],[0,1],[0,0],[0,0],[0,0]],[[1,'21/20'],[0,1],[1,1],[0,0],[0,0]],
   [[1,'21/20'],[3,4],[0,0],[0,0],[0,0]],[[0,'1/20'],[3,4],[0,0],[1,1],[0,0]]]
m={'states':S,'radii':['1/20']*4,'costs':[1,2,2,1],'tolerance':'1/20'}
p=generate(m)
assert p['bound']=='3' and p['first']==0 and len(p['lower'])==4
assert any(len(w['failures'])>1 for w in p['lower'])
for name,data in [('modelo.json',m),('certificado.json',p)]:
    with open(name,'w') as f:json.dump(data,f,indent=2);f.write('\n')
print('Example: checked minimax cost 3; 4 cheaper starts covered; defeated continuations',
      sum(len(w['failures']) for w in p['lower']))
n=0
def wrong_probe(b):
    a=next(row for row in b['policy'] if row[2]==1)
    a[2]=2   # same cost, wrong target separation

for f in (
    wrong_probe,
    lambda b: b.update(bound='2'),
    lambda b: b.update(bound='4'),
    lambda b: b.update(root=b['root'][:1]*2),
    lambda b: b['lower'].pop(),
    lambda b: b['lower'][0]['failures'].pop(),
    lambda b: b['lower'][0].update(y='100'),
    lambda b: b['lower'][0]['failures'][0].__setitem__(1,[0,'-1']),
    lambda b: b['policy'].pop(),
    lambda b: b['policy'][0].__setitem__(2,0),
    lambda b: b['policy'].extend(b['policy'][:1]),
    lambda b: b.update(model='bad'),
):
    r=deepcopy(p);f(r);assert not verify(m,r);n+=1
# A feasible boundary can have target width equal to tolerance; that is success.
u=dict(states=[[[0,1],[0,1]],[[0,0],[0,1]]],radii=[0],costs=[1],tolerance=1)
assert verify(u,generate(u)) and generate(u)['bound']=='0'
# Exact first observation opens a safe interior, but not the right end.
u['tolerance']='999/1000'
assert generate(u)['bound'] is None

rng=Random(601)
status=Counter()
for _ in range(72):
    m={'states':[[[rng.randrange(-3,4),rng.randrange(-3,4)] for j in range(4)]
                 for k in range(rng.randrange(1,4))],
       'radii':[rng.choice([0,'1/2','1/4']) for j in range(3)],
       'costs':[rng.randrange(1,5) for j in range(3)],'tolerance':rng.randrange(0,5)}
    p=generate(m);assert verify(m,p)
    status['impossible' if p['bound'] is None else 'zero' if p['bound']=='0' else 'optimal']+=1
    b=deepcopy(p)
    if b['bound']=='0':b['policy']=[['0','0',None]]
    else:b['root']=b['root'][:1]*2
    assert not verify(m,b);n+=1
print('Synthetic certificates',dict(status),';',n,'mutations rejected.')
