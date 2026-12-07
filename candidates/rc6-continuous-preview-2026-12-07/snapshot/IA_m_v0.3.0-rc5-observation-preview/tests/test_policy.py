import sys,json,copy
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));from follow_policy import progress
from model import Model,state_id
q=json.loads((ROOT/'examples/joint_adaptive.json').read_text());r=json.loads((ROOT/'examples/joint_adaptive.record.json').read_text());c=r['result']['certificate'];nodes=c['nodes'];M=Model(q);counts={'paths':0,'valid_prefixes':0,'incompatible':0,'invalid_histories':0}
def visit(s,h):
    n=nodes[state_id(s)];out=progress(q,r,h);counts['valid_prefixes']+=1
    if n['range'] is None:assert out['status']=='incompatible';counts['incompatible']+=1;return
    if n['value']==0:
        assert out['status']=='bounded' and F(out['range'][1])-F(out['range'][0])<=F(1,2) and out['spent']<=2;counts['paths']+=1;return
    a=tuple(n['action']);assert out['next']['probe']==a[0] and out['next']['level']==a[1];assert out['status']=='awaiting';
    for b,t in M.children(s,a):visit(t,h+[[*a,b]])
visit(M.root,[])
for h in ([[1,1,0]],[[0,1,False]],[[0,1,99]],[[0,1,0],[0,1,0]]):
    try:progress(q,r,h)
    except ValueError:counts['invalid_histories']+=1
    else:raise AssertionError(h)
z=progress(q,r,[[0,1,1]]);assert z['status']=='incompatible';counts['incompatible']+=1
bad=copy.deepcopy(r);bad['request_hash']='0'*64
try:progress(q,bad,[])
except ValueError:counts['invalid_histories']+=1
else:raise AssertionError('tampered record')
print(json.dumps(counts));(ROOT/'tests/policy_results.json').write_text(json.dumps(counts,indent=2)+'\n')
