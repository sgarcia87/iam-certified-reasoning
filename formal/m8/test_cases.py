"""Independent finite regression data. No M8 or Lean producer is imported."""
import copy,json,math
from functools import lru_cache
from pathlib import Path

def isprime(n):
    return n>=2 and all(n%d for d in range(2,math.isqrt(n)+1))
def factor(n):
    out=[]
    for q in range(2,n+1):
        if q*q>n:break
        e=0
        while n%q==0:n//=q;e+=1
        if e:out.append((q,e))
    if n>1:out.append((n,1))
    return out
@lru_cache(None)
def primeproof(n):
    assert isprime(n)
    p=dict(kind='prime',n=str(n))
    if n!=2:
        p['factors']=[dict(e=e,a=str(next(a for a in range(2,n) if pow(a,n-1,n)==1 and math.gcd(pow(a,(n-1)//q,n)-1,n)==1)),proof=primeproof(q)) for q,e in factor(n-1)]
    return p
def witness(n):
    assert not isprime(n)
    return dict(kind='neither',n=str(n)) if n<2 else dict(kind='divisor',n=str(n),d=str(next(d for d in range(2,math.isqrt(n)+1) if n%d==0)))
def next_record(s):
    n=s+1
    while not isprime(n):n+=1
    return dict(version=1,status='verified',request=dict(start=str(s),max_steps=1000),method='m8-pocklington',candidate=str(n),proof=dict(kind='next',start=str(s),prime=primeproof(n),skipped=[witness(i) for i in range(s+1,n)]))
def main():
    cases=[]
    def add(label,mode,r,expected,start=None,cap='1000',raw=None):
        cases.append(dict(label=label,mode=mode,start=r['request']['start'] if start is None else str(start),cap=cap,raw=json.dumps(r,separators=(',',':')) if raw is None else raw,expected=expected))
    fixtures=json.loads(Path('fixtures.json').read_text())
    for r in fixtures['pock']:
        add('historical_pock','next',r,r['candidate'])
        bad=copy.deepcopy(r);bad['proof']['prime']['factors'][0]['a']='1';add('invalid_prime_base','next',bad,None)
        bad=copy.deepcopy(r);bad['proof']['skipped']=bad['proof']['skipped'][:-1];add('missing_gap','next',bad,None)
    fake=fixtures['invalid_next'];add('fractional_divisor','gap',fake,None)
    for v in [3,0,1,7,True,'3',-3,3.0,3.5]:
        r=copy.deepcopy(fake);r['proof']['skipped'][0][1]=v;add('invalid_skip_seven','gap',r,None)
    for s in range(200):
        r=next_record(s);add('trial_division_control','next',r,r['candidate'])
        add('detached_request','next',r,None,start=s+1)
        if r['proof']['skipped']:
            bad=copy.deepcopy(r);bad['proof']['skipped'][0]['n']=str(s+2);add('wrong_position','next',bad,None)
    # A gap-only positive deliberately has no valid curve certificate.
    # This proves that the mode makes NO claim about ECPP primality.
    r=copy.deepcopy(fake);r['request']['start']='7';r['proof']['skipped']=[['divisor',2],['divisor',3],['divisor',2]];r['proof']['curve_certificate']=False
    add('gap_only_positive','gap',r,'11')
    add('gap_is_not_prime_proof','next',r,None)
    print(json.dumps(cases,separators=(',',':')))
if __name__=='__main__':main()
