from pathlib import Path, PurePosixPath
import hashlib, struct, zlib, io, zipfile

HERE = Path(__file__).resolve().parent
NAME = 'IA_m_v0.3.0-rc7.9-recursive-preview'
def sha(b): return hashlib.sha256(b).hexdigest()
old = (HERE/'transfer/base.zip').read_bytes()
assert sha(old) == '9dde4c86baec548e04276b2d4f96806b3adc3e61ef4fe28ed720606794be1a8a'
parts = sorted((HERE/'transfer').glob('delta-*.bin'))
assert [p.name for p in parts] == [f'delta-{i:03d}.bin' for i in range(35)]
delta = b''.join(p.read_bytes() for p in parts)
assert len(delta) == 3140349 and sha(delta) == 'bafb67e9990dd36449f7ed6b4cfb518391d8c8bc48db011e29aea08578fabed2'
p = zlib.decompress(delta)
assert p.startswith(b'RC79PATCH1')
i = len(b'RC79PATCH1')
out = bytearray()
while i < len(p):
    tag = p[i:i+1]
    i += 1
    if tag == b'E':
        assert i == len(p)
        break
    if tag == b'L':
        n, = struct.unpack_from('>I', p, i)
        i += 4
        assert i+n <= len(p)
        out += p[i:i+n]
        i += n
    elif tag == b'C':
        off, n = struct.unpack_from('>II', p, i)
        i += 8
        assert off+n <= len(old)
        out += old[off:off+n]
    else:
        raise ValueError('bad delta tag')
    assert len(out) <= 7692075
else:
    raise ValueError('missing end')
assert len(out) == 7692075 and sha(out) == '28b72ce202324d435e18ad37b30e03960ca89624997b1f25fc12f9eb61358ac3'

def checked(raw, stem, count):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = [x.filename for x in z.infolist() if not x.is_dir()]
        assert len(names) == len(set(names)) == count and z.testzip() is None
        assert all(n.startswith(stem+'/') and '..' not in PurePosixPath(n).parts for n in names)
        entries = {n[len(stem)+1:]: z.read(n) for n in names}
    seen = set()
    for line in entries['SHA256SUMS'].decode().splitlines():
        h, n = line.split(None, 1)
        n = n.lstrip('*').removeprefix('./')
        assert n not in seen and sha(entries[n]) == h, n
        seen.add(n)
    assert seen == set(entries)-{'SHA256SUMS'}
    print(stem, count, 'files;', len(seen), 'manifest hashes verified')
    return entries

base = checked(old, 'IA_m_v0.3.0-rc6-continuous-preview', 789)
candidate = checked(out, NAME, 1323)
for n, b in base.items():
    assert candidate['IA_m_v0.3.0-rc6-continuous-preview/'+n] == b, n
print('789/789 RC6 files unchanged')
review = [p for p in (HERE/'snapshot').rglob('*') if p.is_file()]
assert len(review) == 28
for p in review:
    assert p.read_bytes() == candidate[p.relative_to(HERE/'snapshot').as_posix()], str(p)
print('28/28 selected review files match exact candidate')
(HERE/(NAME+'.zip')).write_bytes(out)
print('Exact archive SHA-256:', sha(out))
