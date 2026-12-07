from pathlib import Path
import hashlib, zipfile

here=Path(__file__).resolve().parent
def sha(data):
    return hashlib.sha256(data).hexdigest()
def load(path,digest,count):
    assert sha(path.read_bytes())==digest,path
    with zipfile.ZipFile(path) as z:
        ns=z.namelist()
        assert len(ns)==len(set(ns))==count and z.testzip() is None
        prefix=path.stem+'/'
        assert all(n.startswith(prefix) for n in ns)
        data={n[len(prefix):]:z.read(n) for n in ns}
    check_manifest(data)
    print(path.stem, count, 'files and', count-1, 'manifest hashes verified')
    return data
def check_manifest(data):
    seen=set()
    for line in data['SHA256SUMS'].decode().splitlines():
        digest,n=line.split('  ',1)
        n=n.removeprefix('./')
        assert n not in seen and sha(data[n])==digest,n
        seen.add(n)
    assert seen==set(data)-{'SHA256SUMS'}
a=load(here.parent/'rc4-experimental-2026-12-07'/'IA_m_v0.3.0-rc4-experimental.zip','70ee26485523ae3787218621aca5a4685f531dfac7bd364f1c0494aa6641b664',487)
b=load(here/'IA_m_v0.3.0-rc6-continuous-preview.zip','9dde4c86baec548e04276b2d4f96806b3adc3e61ef4fe28ed720606794be1a8a',789)
prefix='IA_m_v0.3.0-rc5-observation-preview/'
prev={k[len(prefix):]:v for k,v in b.items() if k.startswith(prefix)}
assert len(prev)==719
check_manifest(prev)
print('719 RC5 files present, nested RC5 manifest verified')
oldprefix=prefix+'IA_m_v0.3.0-rc5-m09-preview/IA_m_v0.3.0-rc4-experimental/'
for n,v in a.items():
    assert b[oldprefix+n]==v,n
print('487/487 original RC4 files unchanged')
review=[p for p in (here/'snapshot').rglob('*') if p.is_file()]
assert len(review)==69
for p in review:
    assert p.read_bytes()==b[str(p.relative_to(here/'snapshot'))],str(p)
print('69/69 review files byte-identical to archive')
