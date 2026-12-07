#!/usr/bin/env python3
"""Check complete release manifest and both frozen source trees without importing the engine."""
from pathlib import Path
import hashlib,json,re,sys,zipfile
ROOT=Path(__file__).resolve().parent

def need(ok,msg):
    if not ok:raise ValueError(msg)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def check(root,strict=True):
    root=root.resolve();rows={}
    for line in (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        digest,name=line.split('  ',1);name=name.removeprefix('./');p=Path(name)
        need(re.fullmatch('[a-f0-9]{64}',digest) and name not in rows and name!='SHA256SUMS' and not p.is_absolute() and '..' not in p.parts,'bad manifest row '+line)
        f=root/p;need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root),'missing or unsafe file '+name)
        need(sha(f)==digest,'hash mismatch '+name);rows[name]=digest
    if strict:
        actual={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'SHA256SUMS'}
        need(actual==set(rows),'unlisted or missing files: '+str(sorted(actual.symmetric_difference(rows))[:20]))
    return len(rows)

def main():
    # --allow-extra makes the check usable after a local run (Python's legacy
    # worker may generate __pycache__). The distributed ZIP is checked strictly.
    strict='--allow-extra' not in sys.argv[1:]
    n=check(ROOT,strict)
    p=json.loads((ROOT/'PROVENANCE.json').read_text());rc6=ROOT/p['rc6']['tree'];shared=ROOT/p['shared_bias']['tree']
    for r,key in [(rc6,'rc6'),(shared,'shared_bias')]:
        d=p[key];need(sha(r/'SHA256SUMS')==d['manifest_sha256'],'frozen manifest changed: '+key)
        need(check(r,strict)+1==d['tree_files'],'frozen file count: '+key)
    need(sha(ROOT/p['shared_bias']['archive'])==p['shared_bias']['archive_sha256'],'source archive changed')
    old=p['rc7'];archive=ROOT/old['archive'];need(sha(archive)==old['archive_sha256'],'RC7 source archive changed')
    frozen=0;changed=set(old['changed_root_files'])
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();need(len(names)==len(set(names))==old['files'] and z.testzip() is None,'RC7 archive invalid')
        prefix='IA_m_v0.3.0-rc7-consolidated-preview/'
        for name in names:
            need(name.startswith(prefix),'unexpected RC7 path');rel=name[len(prefix):]
            if rel in changed:continue
            need((ROOT/rel).read_bytes()==z.read(name),'RC7 original file changed: '+rel);frozen+=1
        need(frozen==old['files']-len(changed),'RC7 preservation count')
    for name,h in p['auditor_sources'].items():need(sha(ROOT/'sources'/name)==h,'auditor source changed')
    prior=p['rc71'];archive=ROOT/prior['archive'];need(sha(archive)==prior['archive_sha256'],'RC7.1 source archive changed')
    frozen71=0;changed71=set(prior['changed_root_files'])
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();need(len(names)==len(set(names))==prior['files'] and z.testzip() is None,'RC7.1 archive invalid')
        prefix='IA_m_v0.3.0-rc7.1-corrective-preview/'
        for name in names:
            need(name.startswith(prefix),'unexpected RC7.1 path');rel=name[len(prefix):]
            if rel in changed71:continue
            need((ROOT/rel).read_bytes()==z.read(name),'RC7.1 original file changed: '+rel);frozen71+=1
        need(frozen71==prior['files']-len(changed71),'RC7.1 preservation count')
    prior72=p['rc72'];archive=ROOT/prior72['archive'];need(sha(archive)==prior72['archive_sha256'],'RC7.2 source archive changed')
    changed72=set(prior72['changed_root_files']);frozen72=0
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();need(len(names)==len(set(names))==prior72['files'] and z.testzip() is None,'RC7.2 archive invalid')
        prefix='IA_m_v0.3.0-rc7.2-interface-preview/'
        for name in names:
            need(name.startswith(prefix),'unexpected RC7.2 path');rel=name[len(prefix):]
            if rel in changed72:continue
            need((ROOT/rel).read_bytes()==z.read(name),'RC7.2 original file changed: '+rel);frozen72+=1
        need(frozen72==prior72['files']-len(changed72),'RC7.2 preservation count')
    rec=ROOT/p['recovered_partial_sources']['provenance'];data=json.loads(rec.read_text())
    need(data['commit']==p['recovered_partial_sources']['commit'] and len(data['entries'])==22,'recovered provenance')
    for row in data['entries']:
        b=(rec.parent/row['path']).read_bytes();need(len(b)==row['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==row['sha'],'recovered blob mismatch: '+row['path'])
    need((ROOT/'shared_budget/iamath_sesgo_certificado/verificar.py').read_bytes()==(ROOT/'shared_corrected/iamath_sesgo_certificado/verificar.py').read_bytes(),'shared verifier changed')
    # RC7.3 original file contents are all retained without duplicating its
    # entire compressed archive. The pinned original manifest is itself kept.
    old73=p['rc73'];snap=ROOT/old73['snapshot_root']
    need(sha(snap/'SHA256SUMS')==old73['manifest_sha256'],'RC7.3 original manifest changed')
    changed73=set(old73['changed_root_files']);seen73=set();unchanged73=0
    for line in (snap/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        h,name=line.split('  ',1);name=name.removeprefix('./');rel=Path(name)
        need(name not in seen73 and not rel.is_absolute() and '..' not in rel.parts,'RC7.3 manifest path')
        source=(snap if name in changed73 else ROOT)/rel
        need(sha(source)==h,'RC7.3 file changed: '+name);seen73.add(name)
        unchanged73+=name not in changed73
    need(len(seen73)+1==old73['tree_files'],'RC7.3 count')
    print(json.dumps({'rc73_preserved_files':len(seen73)+1,'rc73_unchanged_files':unchanged73,'rc72_original_archive_files':prior72['files'],'rc72_unchanged_files':frozen72,'recovered_source_blobs':22,'rc71_original_archive_files':prior['files'],'rc71_unchanged_files':frozen71,'rc7_original_archive_files':old['files'],'rc7_unchanged_files':frozen,'package_hashes':n,'rc6_files':p['rc6']['tree_files'],'shared_source_files':p['shared_bias']['tree_files'],'strict':strict,'status':'integrity_checked'},sort_keys=True));return 0
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError) as e:print('REJECTED:',e,file=sys.stderr);raise SystemExit(1)
