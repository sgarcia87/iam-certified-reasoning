#!/usr/bin/env python3
"""RC7.5 standalone runtime integrity and optional exact historical archive audit.
No mathematical verifier or producer is imported. A hash is not a signature.
"""
from pathlib import Path
import argparse,hashlib,json,re,sys,zipfile
ROOT=Path(__file__).resolve().parent

def need(ok,msg):
    if not ok:raise ValueError(msg)

def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def sha(p):return sha_bytes(p.read_bytes())
def manifest(raw):
    rows={}
    for line in raw.decode('utf-8').splitlines():
        h,name=line.split('  ',1);name=name.removeprefix('./');p=Path(name)
        need(re.fullmatch('[a-f0-9]{64}',h) and name not in rows and name!='SHA256SUMS' and not p.is_absolute() and '..' not in p.parts and name==p.as_posix(),'bad manifest row '+line)
        rows[name]=h
    return rows

def check(root,strict=True):
    root=root.resolve();rows=manifest((root/'SHA256SUMS').read_bytes())
    for name,h in rows.items():
        f=root/name;need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root),'missing or unsafe file '+name)
        need(sha(f)==h,'hash mismatch '+name)
    if strict:
        actual={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'SHA256SUMS'}
        need(actual==set(rows),'unlisted or missing files: '+str(sorted(actual.symmetric_difference(rows))[:20]))
    return len(rows)

def verify_history(path,info,restore_to=None):
    """Only copy exact, manifest-identified historic ZIPs, after full verification.
    Never extract arbitrary names. The restoration destination is an external
    temporary candidate copy, not the frozen archive or distributed package.
    """
    path=Path(path);need(path.is_file() and path.stat().st_size==info['archive_bytes'] and sha(path)==info['archive_sha256'],'RC7.4 archive identity mismatch')
    with zipfile.ZipFile(path) as z:
        prefix=info['root_prefix'];names=z.namelist();raw=z.read(prefix+'SHA256SUMS');need(sha_bytes(raw)==info['manifest_sha256'],'RC7.4 historical manifest mismatch');rows=manifest(raw)
        need(len(names)==len(set(names))==info['tree_files'] and set(names)=={prefix+n for n in [*rows,'SHA256SUMS']},'unexpected historical archive contents')
        for n,h in rows.items():need(sha_bytes(z.read(prefix+n))==h,'historical file mismatch '+n)
        for n,h in info['external_files'].items():need(rows.get(n)==h,'external history mapping mismatch '+n)
        if restore_to is not None:
            dest=Path(restore_to).resolve();need(dest!=ROOT.resolve() and not dest.is_relative_to(ROOT.resolve()),'restore to a temporary copy outside active tree')
            for n,h in info['external_files'].items():
                f=dest/n;need(f.resolve().is_relative_to(dest) and not f.exists() and not f.is_symlink(),'restore destination exists/unsafe '+n);f.parent.mkdir(parents=True,exist_ok=True);b=z.read(prefix+n);need(sha_bytes(b)==h,'restore digest mismatch '+n);f.write_bytes(b)
    return len(rows)+1

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--allow-extra',action='store_true');ap.add_argument('--history',type=Path);ap.add_argument('--restore-history-to',type=Path);x=ap.parse_args()
    if x.restore_history_to is not None and x.history is None:ap.error('--restore-history-to requires --history')
    strict=not x.allow_extra;n=check(ROOT,strict);p=json.loads((ROOT/'PROVENANCE.json').read_text());old=p['rc74'];raw=(ROOT/old['manifest_path']).read_bytes();need(sha_bytes(raw)==old['manifest_sha256'],'pinned RC7.4 manifest mismatch');rows=manifest(raw)
    need(len(rows)+1==old['tree_files'],'RC7.4 count');removed=old['external_files'];replaced=set(old['replaced_files']);need('SHA256SUMS' in replaced and set(removed).isdisjoint(replaced),'historical mapping overlap')
    for name,h in rows.items():
        if name in removed:
            need(h==removed[name],'external digest mismatch '+name);need(not (ROOT/name).exists(),'historical ZIP unexpectedly bundled '+name)
        elif name not in replaced:need(sha(ROOT/name)==h,'unchanged RC7.4 file mismatch '+name)
    for key in ('rc6','shared_bias'):
        d=p[key];tree=ROOT/d['tree'];need(sha(tree/'SHA256SUMS')==d['manifest_sha256'],'frozen manifest changed '+key);need(check(tree,strict)+1==d['tree_files'],'frozen count '+key)
    need(sha(ROOT/p['shared_bias']['archive'])==p['shared_bias']['archive_sha256'],'original shared source archive changed')
    for name,h in p['auditor_sources'].items():need(sha(ROOT/'sources'/name)==h,'auditor archive changed '+name)
    rec=ROOT/p['recovered_partial_sources']['provenance'];data=json.loads(rec.read_text());need(data['commit']==p['recovered_partial_sources']['commit'] and len(data['entries'])==22,'recovered provenance')
    for row in data['entries']:
        b=(rec.parent/row['path']).read_bytes();need(len(b)==row['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==row['sha'],'recovered blob mismatch '+row['path'])
    prev=p['rc75'];raw75=(ROOT/prev['manifest_path']).read_bytes();need(sha_bytes(raw75)==prev['manifest_sha256'],'RC7.5 manifest mismatch');rows75=manifest(raw75)
    need(len(rows75)+1==prev['tree_files'],'RC7.5 file count')
    changes=set(prev['replaced_files']);need(sha(ROOT/prev['snapshot_root']/'SHA256SUMS')==prev['manifest_sha256'],'RC7.5 archived manifest mismatch')
    for name,h in rows75.items():
        source=ROOT/prev['snapshot_root']/name if name in changes else ROOT/name
        need(sha(source)==h,'RC7.5 preserved file mismatch '+name)
    checker='iamath_sesgo_certificado/verificar.py';need((ROOT/'shared_observation'/checker).read_bytes()==(ROOT/'shared_corrected'/checker).read_bytes()==(ROOT/'shared_budget'/checker).read_bytes(),'mathematical checker changed')
    # RC7.6's complete manifest and every predecessor file must survive.
    v76=p['rc76'];snap=ROOT/v76['snapshot_root'];raw76=(snap/'SHA256SUMS').read_bytes();need(sha_bytes(raw76)==v76['manifest_sha256'],'RC7.6 frozen manifest mismatch');rows76=manifest(raw76)
    need(len(rows76)+1==v76['tree_files'],'RC7.6 count')
    for name,h in rows76.items():
        source=snap/name if name in v76['replaced_files'] else ROOT/name
        need(sha(source)==h,'RC7.6 preserved file mismatch '+name)
    ext=p['m08_extension'];need(sha(ROOT/'m08_extended/check.py')==ext['checker_sha256'],'M08 extension checker changed')
    for name,h in ext['archives'].items():need(sha(ROOT/'sources'/name)==h,'new source archive changed '+name)
    hist=None if x.history is None else verify_history(x.history,old,x.restore_history_to)
    print(json.dumps({'status':'integrity_checked','package_hashes':n,'rc76_preserved_files':len(rows76)+1,'rc75_preserved_files':len(rows75)+1,'strict':strict,'rc74_files':old['tree_files'],'rc74_unchanged_files':len(rows)-len(removed)-len(replaced-{'SHA256SUMS'}),'replaced_root_files':len(replaced),'external_history_files':len(removed),'external_archive_status':'not_read' if hist is None else 'verified','historical_archive_files_verified':hist,'historical_archive_sha256':old['archive_sha256'],'restored_external_files':len(removed) if x.restore_history_to is not None else 0,'recovered_source_blobs':22},sort_keys=True));return 0
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as e:print('REJECTED:',e,file=sys.stderr);raise SystemExit(1)
