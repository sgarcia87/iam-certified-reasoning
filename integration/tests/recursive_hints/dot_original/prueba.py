"""Reproduce the v0.2.2 coverage regression with real SymPy."""
import copy,json,random,sys,os
from pathlib import Path
import sympy as sp
path=Path(os.environ.get('IAM_M08',str(Path(__file__).parent/'base')))
sys.path.insert(0,str(path.resolve()))
from recursivo import candidate,verify_candidate
from candidate_proofs import prime_candidate,next_candidate
from prime_verify import verify,verify_next
def proposals(m):
    return {int(q):int(e) for q,e in sp.factorint(m-1,limit=10000).items()}
def strings(m):return {str(q):int(e) for q,e in m.items()}

rng=random.Random(6061744)
rows=[]; bank=[]; tried=0
while len(rows)<24 and tried<300000:
    tried+=1
    a=int(sp.nextprime(rng.randrange(2**37,2**38)));b=int(sp.nextprime(rng.randrange(2**39,2**40)))
    q=2*a*b+1;n=2*q+1
    if not(sp.isprime(q) and sp.isprime(n)):continue
    P={'n':str(n),'factors':{str(q):1}}
    known={str(q):strings({2:1,a:1,b:1})}
    old=prime_candidate(P)
    ext=dict(P,children=known)
    new=candidate(ext,fallback=proposals)
    assert new['kind']=='prime' and verify_candidate(ext,new) and verify(new,str(n))
    deep=dict(known)
    for k in (a,b):deep[str(k)]=strings(sp.factorint(k-1))
    frontier=[int(k) for h in deep.values() for k in h]
    while frontier:
        m=frontier.pop()
        if m==2 or str(m) in deep:continue
        f=strings(sp.factorint(m-1));deep[str(m)]=f;frontier.extend(int(k) for k in f)
    offline=dict(P,children=deep)
    o=candidate(offline)
    assert verify_candidate(offline,o) and o['kind']=='prime'
    start=max(int(sp.prevprime(n)),n-12)
    req=dict(start=str(start),candidate=str(n),max_steps=12,factors=P['factors'])
    ext_next=dict(req,children=deep)
    y=candidate(ext_next,True)
    assert verify_candidate(ext_next,y,True) and verify_next(y,str(start)) and y['prime']['n']==str(n)
    z=next_candidate(req)
    cases=dict(P,n_bits=n.bit_length(),q=str(q),known_q_factors=known[str(q)],limited_q_factors=strings(proposals(q)),top_only=old['kind'],nested=new['kind'],top_next=z['kind'],nested_next=y['kind'])
    rows.append(cases)
    if not bank or old['kind']!='prime' and bank[0][0]['top_only']=='prime':bank=[(cases,offline,o,ext_next,y)]
assert len(rows)==24
r,d,cert,nreq,ncert=bank[0]
assert r['top_only']=='not_certified'
assert candidate({**d,'children':{}})['kind']=='not_certified'
bad=copy.deepcopy(d);key=r['q'];bad['children'][key]={'2':99999}
try:candidate(bad);raise AssertionError('bad hint accepted')
except ValueError:pass
bad=copy.deepcopy(d);bad['children'][key]={'4':1}
try:candidate(bad);raise AssertionError('nonfactor hint accepted')
except ValueError:pass
fake=copy.deepcopy(cert);fake['factors'][-1]['proof']['factors'][0]['a']='1'
assert not verify_candidate(d,fake)
wrong=copy.deepcopy(ncert);wrong['skipped'].pop()
assert not verify_candidate(nreq,wrong,True)
# Moving start back over the previous prime makes the designated candidate invalid.
pp=int(sp.prevprime(int(r['n']))); length=int(r['n'])-(pp-1)
skip=dict(nreq,start=str(pp-1),max_steps=length)
assert candidate(skip,True)['kind']=='not_certified'
# A composite with a valid-looking complete request must never be certified prime.
cf=dict(n='91',factors={'2':1,'3':2,'5':1},children={})
assert candidate(cf)['kind']=='divisor'
out=dict(sympy=sp.__version__,chains=len(rows),top_only=sum(x['top_only']=='prime' for x in rows),recursive=sum(x['nested']=='prime' for x in rows),
 offline=len(rows),top_next=sum(x['top_next']=='next' for x in rows),recursive_next=sum(x['nested_next']=='next' for x in rows),
 example=dict(result=r,request=d,certificate=cert,next_request=nreq,next_certificate=ncert),
 controls=dict(no_children_abstains=True,invalid_exponent_rejected=True,nonfactor_rejected=True,changed_child_witness_rejected=True,missing_interval_witness_rejected=True,skipping_prime_abstains=True,composite_not_prime=True),
 cases=rows)
Path('resultados.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ('example','cases')},indent=2))
