#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d "${TMPDIR:-/tmp}/iam-dag.XXXXXX")
echo "Resultados: $out"
cp -r src tests examples results sources BUILD.sh iam_m08_dag.py "$out/"
cd "$out"
bash BUILD.sh
"${CXX:-g++}" -O3 -std=c++17 tests/test_curve.cpp -lgmpxx -lgmp -o build/test_curve
build/test_curve | tee curve_replay.json
python -B tests/test_dag.py | tee dag_replay.json
python -B src/import_bundle.py from-pilot sources/IAMath_certificados_grandes_8192_piloto.zip rebuilt.json --sibling results/sibling_proposal.json --grandchild results/grandchild_proposal.json
cmp rebuilt.json examples/large_batch.json
python -B iam_m08_dag.py rebuilt.json --jobs 4 --timeout 120 | tee batch_replay.json
case ${1:-} in
  --benchmark) python -B tests/bench_batch.py | tee bench_replay.jsonl;;
  --independent) python -B tests/check_constructed_independent.py | tee independent_replay.jsonl;;
  --large-controls) python -B tests/test_large_controls.py | tee controls_replay.jsonl;;
  '') :;;
  *) echo 'Opción desconocida' >&2; exit 2;;
esac
