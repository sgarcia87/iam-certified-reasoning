"""Directed bank replay with actual SymPy proposals, then blocked imports.
The reference checker below uses only integer arithmetic, independently of
prime_verify.py. The bank is constructed, not a random prime sample.
"""
from pathlib import Path
from math import gcd,isqrt
from copy import deepcopy
import sys,json
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'modules/m08'))
import recursive_hints as a
from candidate_proofs import prime_candidate,next_candidate
from prime_verify import verify as original_verify
from recursivo import candidate
FROZEN=json.loads((Path(__file__).resolve().parent/'dot_original'/'resultados.json').read_text())

def reference(c,n,require_prime=False):
    try:
        assert c['n']==str(n);kind=c['kind']
        if require_prime:assert kind=='prime'
        if kind=='prime':
            if n==2:return set(c)=={'n','kind'}
            assert n>2 and n%2 and c['factors'];F=1;seen=set()
            for row in c['factors']:
                q=int(row['proof']['n']);e=row['e'];b=int(row['a'])
                assert 2<=q<n and q not in seen and type(e) is int and e>0 and 1<b<n
                assert reference(row['proof'],q,True);seen.add(q);F*=q**e
                assert (n-1)%F==0 and pow(b,n-1,n)==1 and gcd(pow(b,(n-1)//q,n)-1,n)==1
            return F>isqrt(n)
        if kind=='neither':return n in (0,1)
        if kind=='divisor':
            d=int(c['d']);return 1<d<n and n%d==0
        if kind=='mr_composite':
            b=int(c['a']);assert n>=5 and n%2 and 2<=b<=n-2
            d=n-1;s=0
            while d%2==0:d//=2;s+=1
            return pow(b,d,n)!=1 and all(pow(b,d*2**j,n)!=n-1 for j in range(s))
        return False
    except (AssertionError,ValueError,TypeError,KeyError,RecursionError):return False

def reference_next(c,start,n):
    try:return (c['kind']=='next' and c['start']==str(start) and len(c['skipped'])==n-start-1 and reference(c['prime'],n,True) and all(z['kind']!='prime' and reference(z,i) for i,z in enumerate(c['skipped'],start+1)))
    except (KeyError,TypeError):return False

def bank(start=0,stop=24):
    import sympy as sp
    assert sp.__version__=='1.14.0'
    rows=[]
    for r in FROZEN['cases'][start:stop]:
        n=int(r['n']);q=int(r['q']);top={'n':str(n),'factors':r['factors']};deep={str(q):r['known_q_factors']};todo=list(map(int,r['known_q_factors']))
        while todo:
            j=todo.pop()
            if j==2 or str(j) in deep:continue
            f={str(k):int(v) for k,v in sp.factorint(j-1).items()};deep[str(j)]=f;todo.extend(map(int,f))
        ext={**top,'children':deep};startn=max(int(sp.prevprime(n)),n-12);nxt=dict(start=str(startn),candidate=str(n),max_steps=12,factors=top['factors'],children=deep)
        short={**top,'children':{str(q):r['known_q_factors']},'auto_factor':True}
        old=prime_candidate(top);oldn=next_candidate({k:v for k,v in nxt.items() if k!='children'})
        assert old['kind']==r['top_only'] and oldn['kind']==r['top_next']
        C=a.solve(short);assert a.verify(short,C) and reference(C,n,True)
        rows.append(dict(prime=ext,next=nxt,old=old['kind'],old_next=oldn['kind'],automatic=C))
    # The offline replay refuses SymPy imports even though SymPy is installed.
    class Block:
        def find_spec(self,fullname,path=None,target=None):
            if fullname.split('.')[0]=='sympy':raise ImportError('blocked in offline replay')
    # Remove imported modules so an accidental later import cannot use the cache.
    sys.meta_path.insert(0,Block())
    for key in list(sys.modules):
        if key.split('.')[0]=='sympy':del sys.modules[key]
    for row in rows:
        req=row['prime'];n=int(req['n']);C=a.solve(req);assert C['kind']=='prime' and a.verify(req,C) and reference(C,n,True)
        nxt=row['next'];startn=int(nxt['start']);D=a.solve(nxt,True);assert a.verify(nxt,D,True) and reference_next(D,startn,n)
        row.update(offline=C,offline_next=D)
    return rows

def negative():
    ex=FROZEN['example'];p=ex['request'];nxt=ex['next_request'];C=a.solve(p);D=a.solve(nxt,True)
    assert C==ex['certificate'] and D==ex['next_certificate'] and a.verify(p,C) and a.verify(nxt,D,True)
    assert reference(C,int(p['n']),True) and reference_next(D,int(nxt['start']),int(nxt['candidate']))
    assert a.solve({**p,'children':{}})['kind']=='not_certified'
    bad=0
    for k in ('1','4','99999'):
        q=deepcopy(p);q['children'][ex['result']['q']]={k:1} if k!='99999' else {'2':99999}
        try:a.solve(q)
        except ValueError:bad+=1
        else:raise AssertionError(q)
    q=deepcopy(p);q['auto_factor']='true'
    try:a.solve(q)
    except ValueError:bad+=1
    else:raise AssertionError(q)
    Z=deepcopy(C);Z['factors'][0]['proof']['factors'][0]['a']='1';assert not a.verify(p,Z);bad+=1
    Z=deepcopy(D);Z['skipped'].pop();assert not a.verify(nxt,Z,True);bad+=1
    q=dict(start='10',candidate='17',max_steps=7,factors={'2':4},children={});assert a.solve(q,True)['kind']=='not_certified'
    q=dict(n='91',factors={'2':1,'3':2,'5':1},children={});assert a.solve(q)['kind']=='divisor'
    # Complete valid hint table is not evidence that a composite is prime.
    assert not a.verify(q,{'kind':'prime','n':'91','factors':[]})
    return {'frozen_offline_proofs':2,'invalid_inputs_or_certificates_rejected':bad,'missing_children_abstains':True,'skipping_prime_abstains':True,'composite_control':True}

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='negative':print(json.dumps(negative(),indent=2))
    else:
        lo=int(sys.argv[1]) if len(sys.argv)>1 else 0;hi=int(sys.argv[2]) if len(sys.argv)>2 else 24
        rows=bank(lo,hi);print(json.dumps({'chains':len(rows),'top_only_certified':sum(r['old']=='prime' for r in rows),'top_next_certified':sum(r['old_next']=='next' for r in rows),'recursive_auto_verified':len(rows),'recursive_offline_verified':len(rows),'recursive_next_verified':len(rows),'rows':rows},indent=2))
