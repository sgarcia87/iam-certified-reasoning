#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS > /dev/null
(cd tests_rc4 && sha256sum -c HOLDOUT_SHA256)
OUT="$(mktemp -d "${TMPDIR:-/tmp}/iam_rc4_replay.XXXXXX")"
for b in python numpy; do
  for m in isolated persistent; do
    "$PY" tests_rc4/test_rc4.py history "$b" "$m" > "$OUT/history_${b}_${m}.jsonl"
  done
done
"$PY" tests_rc4/check_historical.py "$OUT"
for b in banco_entrada casos_nuevos regresion banco_fresco banco_dimensiones_4_6_8; do
  "$PY" tests_rc4/test_rc4.py bank "$b.jsonl" > "$OUT/bank_$b.jsonl"
done
"$PY" tests_rc4/test_rc4.py mixed > "$OUT/mixed.jsonl"
"$PY" tests_rc4/recheck_mixed.py "$OUT/mixed.jsonl" > "$OUT/mixed_recheck.jsonl"
"$PY" tests_rc4/test_rc4.py attacks > "$OUT/attacks.jsonl"
echo "Reproducción completa: $OUT"
