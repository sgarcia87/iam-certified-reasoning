#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS >/dev/null
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp -a . "$T/candidate"
cd "$T/candidate"
mkdir -p "$T/orig1" "$T/orig2" "$T/poly"
python -B - "$T" <<'PY'
import sys,zipfile
from pathlib import Path
p=Path(sys.argv[1])
for src,d in [('IAMath_rc5_adaptativo_continuo_2_sondas.zip','orig1'),('IAMath_certificado_coste_adaptativo.zip','orig2'),('IAMath_selector_continuo_politopos_certificados.zip','poly')]:
    with zipfile.ZipFile(Path('sources')/src) as z:z.extractall(p/d)
PY
(cd "$T/orig1"; sha256sum -c SHA256SUMS; python -B prueba.py)
(cd "$T/orig2"; sha256sum -c SHA256SUMS; python -B verificar.py modelo.json certificado.json; python -B prueba.py)
(cd "$T/poly/IAMath_selector_continuo_politopos_certificados"; sha256sum -c SHA256SUMS; python -B test_certified.py)
PYTHONPATH=. python -B tests/audit_affine.py
python -B tests/test_gateway.py new
python -B tests/test_gateway.py old
if [[ ${1:-} == --legacy ]]; then python -B tests/test_gateway.py legacy; python -B -c 'import json; d=json.load(open("audit/legacy_gateway.json")); assert not d["missing_operations"] and d["examples"]==d["verified_examples"],d'; fi
