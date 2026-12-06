"""Generate and verify frozen regression proofs while forbidding SymPy imports."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'base'))
class BlockSymPy:
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0]=='sympy':raise ImportError('SymPy disabled in this replay')
sys.meta_path.insert(0,BlockSymPy())
from recursivo import candidate,verify_candidate
j=json.loads((root/'resultados.json').read_text())['example']
n=j['request'];nxt=j['next_request']
c=candidate(n);d=candidate(nxt,True)
assert c==j['certificate'] and verify_candidate(n,c)
assert d==j['next_certificate'] and verify_candidate(nxt,d,True)
print('OK: regenerated and verified both frozen certificates without SymPy')
