#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
MODE=${1:---quick}
case "$MODE" in --quick|--full|--legacy) ;; *) echo 'Usage: REPRODUCIR.sh [--quick|--full|--legacy] [external output dir]' >&2; exit 2;; esac
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -B verify_package.py --allow-extra
OUT=$(realpath -m "${2:-$(mktemp -d)}")
case "$OUT/" in "$(pwd)/"*) echo 'Output must be outside the frozen package' >&2; exit 2;; esac
mkdir -p "$OUT"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp -a . "$T/candidate"
cd "$T/candidate"
python -B tests/test_migration_rc74.py --output "$OUT/migration" | tee "$OUT/migration.log"
python -B tests/test_legacy_isolation_rc74.py --output "$OUT/isolation" | tee "$OUT/isolation.log"
python -B tests/test_budget_intervals_rc73.py | tee "$OUT/intervals.json"
python -B tests/test_interface_rc74.py --output "$OUT/interface" | tee "$OUT/interface.log"
python -B tests/test_detailed_compatibility_rc72.py | tee "$OUT/detailed_compatibility.log"
python -B tests/test_fixes.py | tee "$OUT/fixes.log"
python -B tests/test_derived_extra.py | tee "$OUT/extra.log"
if [[ "$MODE" != --quick ]]; then
  python -B tests/contrast_budget_rc73.py | tee "$OUT/budget_contrast.log"
  python -B tests/test_budget_performance_rc73.py --output "$OUT/performance" | tee "$OUT/performance.log"
  python -B tests/test_corrective_integration.py --output "$OUT/integration" --write-examples | tee "$OUT/integration.log"
  python -B tests/replay_partial_rc73.py --output "$OUT/partial_replay" | tee "$OUT/partial_replay.log"
  python -B audit_rc72/auditor/math_check.py . | tee "$OUT/math_check.json"
  python -B -c 'import json,sys; assert not json.load(open(sys.argv[1]))["differences"]' "$OUT/math_check.json"
fi
if [[ "$MODE" == --legacy ]]; then
  python -B tests/replay_legacy_rc74.py --output "$OUT/legacy" --jobs 2 | tee "$OUT/legacy.log"
  python -B tests/replay_legacy_research.py --output "$OUT/research" --jobs 2 | tee "$OUT/research.log"
fi
printf 'Logs: %s\n' "$OUT"
