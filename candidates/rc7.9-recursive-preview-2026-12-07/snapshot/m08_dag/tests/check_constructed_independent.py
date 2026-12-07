import sys,json,time,zipfile,tempfile,subprocess,math
from pathlib import Path
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(6000)
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    with zipfile.ZipFile(ROOT/'sources/IAMath_certificados_grandes_8192_piloto.zip') as z:
        pre='IAMath_certificados_grandes/'
        for k in ('src/gmp_check.cpp','src/strict_hybrid.py','examples/1234/solicitud.json','examples/1234/registro.json','examples/8192/proof.json'):
            (td/Path(k).name).write_bytes(z.read(pre+k))
    subprocess.run(['g++','-O3','-std=c++17',str(td/'gmp_check.cpp'),'-lgmpxx','-lgmp','-o',str(td/'affine')],check=True,timeout=60)
    sys.path.insert(0,str(td));from strict_hybrid import verify,read,sha
    q0,r=read(td/'solicitud.json'),read(td/'registro.json');t=time.monotonic();z=verify(td/'affine',q0,r);base=int(r['result']['candidate']);assert z['bits']==4096;known={base};print(json.dumps({'base':'valid','bits':4096,'seconds':round(time.monotonic()-t,6),'record_hash':sha(r)}),flush=True)
    original=read(td/'proof.json');assert original['dependency_record_hash']==sha(r) and original['dependency_request_hash']==sha(q0)
    rows=[original['nodes'][0]]+[json.load(open(ROOT/'results'/f'{name}_proposal.json')) for name in ('sibling','grandchild')]
    for i,w in enumerate(rows):
        t=time.monotonic();n,q,a=map(lambda k:int(w[k]),('n','q','a'));assert q in known and n>q>1 and q*q>n and (n-1)%q==0 and 1<a<n
        assert pow(a,n-1,n)==1 and math.gcd(pow(a,(n-1)//q,n)-1,n)==1
        known.add(n);print(json.dumps({'link':i+1,'bits':n.bit_length(),'digits':len(str(n)),'status':'valid','seconds':round(time.monotonic()-t,6)}),flush=True)
