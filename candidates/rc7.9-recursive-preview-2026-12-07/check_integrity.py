"""Verify the frozen archive and review files without executing candidate code."""
from pathlib import Path, PurePosixPath
import hashlib, io, zipfile

HERE = Path(__file__).resolve().parent
NAME = 'IA_m_v0.3.0-rc7.9-recursive-preview'
def sha(b): return hashlib.sha256(b).hexdigest()
raw = (HERE / (NAME + '.zip')).read_bytes()
assert len(raw) == 7692075
assert sha(raw) == '28b72ce202324d435e18ad37b30e03960ca89624997b1f25fc12f9eb61358ac3'
assert (HERE/'ARCHIVE_SHA256SUMS').read_text() == '28b72ce202324d435e18ad37b30e03960ca89624997b1f25fc12f9eb61358ac3  '+NAME+'.zip\n'
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    names = [x.filename for x in z.infolist() if not x.is_dir()]
    assert len(names) == len(set(names)) == 1323 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in PurePosixPath(n).parts for n in names)
    data = {n[len(NAME)+1:]: z.read(n) for n in names}
def check_manifest(files, count):
    assert len(files) == count
    seen = set()
    for line in files['SHA256SUMS'].decode().splitlines():
        h, n = line.split(None, 1)
        n = n.lstrip('*').removeprefix('./')
        assert n not in seen and sha(files[n]) == h, n
        seen.add(n)
    assert seen == set(files)-{'SHA256SUMS'}
    return len(seen)
assert check_manifest(data, 1323) == 1322
prefix = 'IA_m_v0.3.0-rc6-continuous-preview/'
nested = {n[len(prefix):]:b for n,b in data.items() if n.startswith(prefix)}
assert check_manifest(nested, 789) == 788
review = [p for p in (HERE/'snapshot').rglob('*') if p.is_file()]
assert len(review) == 28
for p in review:
    assert p.read_bytes() == data[p.relative_to(HERE/'snapshot').as_posix()], str(p)
print('RC7.9: 1322/1322 hashes; nested RC6: 788/788; 28/28 review files; exact ZIP SHA-256 verified.')
