from pathlib import Path
import hashlib, struct, zlib, zipfile, io

here=Path(__file__).resolve().parent
def sha(data):
    return hashlib.sha256(data).hexdigest()
old=(here.parent/'rc4-experimental-2026-12-07'/'IA_m_v0.3.0-rc4-experimental.zip').read_bytes()
assert sha(old)=='70ee26485523ae3787218621aca5a4685f531dfac7bd364f1c0494aa6641b664'
delta=b''.join((here/'transfer'/f'delta-{i}.bin').read_bytes() for i in range(7))
assert sha(delta)=='f1684918c4ad5029de179e5190dcce3893283c62699226bcc0a64e24ad3ac42e'
p=zlib.decompress(delta)
assert len(p)==886067 and p[:9]==b'RC6PATCH1'
out=bytearray()
i=9
while i<len(p):
    tag=p[i:i+1]
    i+=1
    if tag==b'E':
        assert i==len(p)
        break
    if tag==b'L':
        n=struct.unpack_from('>I',p,i)[0]
        i+=4
        assert i+n<=len(p)
        out+=p[i:i+n]
        i+=n
    elif tag==b'C':
        off,n=struct.unpack_from('>II',p,i)
        i+=8
        assert off+n<=len(old)
        out+=old[off:off+n]
    else:
        raise ValueError('bad delta tag')
    assert len(out)<=4407985
assert len(out)==4407985 and sha(out)=='9dde4c86baec548e04276b2d4f96806b3adc3e61ef4fe28ed720606794be1a8a'
name='IA_m_v0.3.0-rc6-continuous-preview'
def load(raw,stem,count):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        ns=z.namelist()
        assert len(ns)==len(set(ns))==count and z.testzip() is None
        assert all(n.startswith(stem+'/') for n in ns)
        data={n[len(stem)+1:]:z.read(n) for n in ns}
    seen=set()
    for line in data['SHA256SUMS'].decode().splitlines():
        digest,n=line.split('  ',1)
        n=n.removeprefix('./')
        assert n not in seen and sha(data[n])==digest,n
        seen.add(n)
    assert seen==set(data)-{'SHA256SUMS'}
    print(stem, count, 'files;',len(seen),'manifest hashes verified')
    return data
a=load(old,'IA_m_v0.3.0-rc4-experimental',487)
b=load(out,name,789)
prefix='IA_m_v0.3.0-rc5-observation-preview/'
prev={k[len(prefix):]:v for k,v in b.items() if k.startswith(prefix)}
assert len(prev)==719
seen=set()
for line in prev['SHA256SUMS'].decode().splitlines():
    digest,n=line.split('  ',1)
    n=n.removeprefix('./')
    assert n not in seen and sha(prev[n])==digest,n
    seen.add(n)
assert seen==set(prev)-{'SHA256SUMS'}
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
(here/(name+'.zip')).write_bytes(out)
print('Exact archive SHA-256',sha(out))
