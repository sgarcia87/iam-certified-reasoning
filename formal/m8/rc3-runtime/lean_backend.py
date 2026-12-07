"""Explicit, locally configured Lean backend. No network or installation on request.
Admin must use a disposable, pinned Mathlib checkout and official Lean 4.19.0.
Trust includes the local compiler/runtime and cached Mathlib dependencies.
"""
from pathlib import Path
import hashlib,os,subprocess,tempfile,shutil,json,re
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'certifiers/m8'
MATHLIB_COMMIT='c44e0c8ee63ca166450922a373c7409c5d26b00b'
MODULES=('Gap','Pocklington','ECPPBound','ElementaryCurve','SafeCurve','HybridCurve','Portable','HybridAdapter')

def verify_lean(cert,start,cap,n):
    loc=os.environ.get('IAM_M8_MATHLIB')
    if not loc or not shutil.which('lake') or not shutil.which('lean'):return False
    try:
        root=Path(loc).resolve(strict=True)
        # The local configuration is trusted, not a property of the certificate.
        if subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()!=MATHLIB_COMMIT:return False
        if 'version 4.19.0' not in subprocess.check_output(['lean','--version'],text=True):return False
        expected=dict((name,h) for h,name in (r.split('  ',1) for r in (DATA/'LEAN_SHA256SUMS').read_text().splitlines()))
        names=[m+'.lean' for m in MODULES]+['RunHybrid.lean']
        sources=DATA/'lean_sources'
        for name in names:
            if hashlib.sha256((sources/name).read_bytes()).hexdigest()!=expected[name]:return False
        # Fresh compilation; no trust in existing project .olean files. Keep cwd
        # at Mathlib (Lake's dependency paths may be relative).
        with tempfile.TemporaryDirectory(prefix='iam_rc3_',dir=root) as tmp:
            work=Path(tmp)
            for name in names:shutil.copyfile(sources/name,work/name)
            record=work/'record.json';record.write_text(json.dumps(cert,ensure_ascii=False,separators=(',',':'),allow_nan=False))
            env={**os.environ,'IAMM8_RECORD':str(record),'IAMM8_START':str(start),'IAMM8_CAP':str(cap),'IAM_RC3_BUILD':str(work)}
            cmd='set -euo pipefail; export LEAN_PATH="$LEAN_PATH:$IAM_RC3_BUILD"; '
            cmd+='; '.join(f'lean --root="$IAM_RC3_BUILD" -o "$IAM_RC3_BUILD/{m}.olean" "$IAM_RC3_BUILD/{m}.lean"' for m in MODULES)
            cmd+='; lean --root="$IAM_RC3_BUILD" "$IAM_RC3_BUILD/RunHybrid.lean"'
            p=subprocess.run(['lake','env','bash','-c',cmd],cwd=root,env=env,text=True,capture_output=True,check=True)
            logs=p.stdout+'\n'+p.stderr
            if re.search(r'sorryAx|uses .sorry.|ofReduceBool|native_decide',logs):return False
            return [x for x in p.stdout.splitlines() if x.startswith('next_prime_verified ')]==[f'next_prime_verified {n}']
    except (OSError,ValueError,KeyError,subprocess.SubprocessError):return False
