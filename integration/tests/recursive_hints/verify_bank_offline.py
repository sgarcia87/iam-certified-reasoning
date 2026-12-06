"""Recreate all 24 directed prime and next-prime proofs without SymPy."""
from pathlib import Path
import hashlib,json,sys
from test_recursive import a,reference,reference_next
class Block:
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0]=='sympy':raise ImportError('SymPy disabled')
sys.meta_path.insert(0,Block())
def digest(z):return hashlib.sha256(json.dumps(z,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
rows=json.loads(Path(__file__).with_name('bank.json').read_text());assert len(rows)==24
for r in rows:
    p=r['prime_request'];n=int(p['n']);q={**r['next_request'],'factors':p['factors'],'children':p['children']};C=a.solve(p);D=a.solve(q,True)
    assert a.verify(p,C) and a.verify(q,D,True) and reference(C,n,True) and reference_next(D,int(q['start']),n)
    assert digest(C)==r['offline_hash'] and digest(D)==r['offline_next_hash']
print(json.dumps({'chains':len(rows),'prime_offline':len(rows),'next_prime_offline':len(rows),'independent_reference_checks':2*len(rows),'frozen_hashes_equal':True},indent=2))
