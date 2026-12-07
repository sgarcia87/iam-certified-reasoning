# IAMath RC7.9 — Recursive Certificate Preview

Research direction: Sergi Garcia Mecinas. AI-assisted implementation and checks. 7 December 2026. **Experimental candidate, not a stable release.** The historical v0.2.5 integration remains on main unchanged. The RC6 candidate is preserved on its own branch. For new M01 mathematical guarantees, use the protected routes of this candidate rather than the historical verifier.

- [Exact complete archive](IA_m_v0.3.0-rc7.9-recursive-preview.zip) — 7,692,075 bytes, 1,323 files, 1,322 checked manifest hashes.
- [Archive checksum](ARCHIVE_SHA256SUMS)
- [Original RC7.9 documentation](snapshot/README_RC79.md)
- [Original candidate provenance](snapshot/RC79_PROVENANCE.json)
- [M08 DAG documentation](snapshot/m08_dag/LEEME.md) · [Regression report](snapshot/m08_dag/REGRESION.md) · [Results](snapshot/m08_dag/RESULTADOS.json)
- [Successful exact reconstruction and integrity workflow](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47931530814)

SHA-256: `28b72ce202324d435e18ad37b30e03960ca89624997b1f25fc12f9eb61358ac3`. Git blob: `8c6c53897d7b56ca3a639b6fdd101c6ca846e58c`. The 28 selected files in snapshot/ are byte-identical to the archive, but are **not a standalone executable distribution**. Extract the archive and follow its original instructions. The archive itself, including historical local-only status notes, is immutable; this index records the subsequent GitHub deposit.

## Changes since RC6

- RC7–RC7.5: shared-bias adaptation, exact rational handling, protected historical-record migration, explicit isolation of the vulnerable historical M01 verifier, detailed verification status and record identifiers, follow-up precision, and separation of the executable and duplicate historical ZIP containers.
- RC7.6: exact overlap mask; opt-in lazy search and recovery of independently checked fixed feasible plans on timeout. A feasible plan does not certify optimality.
- RC7.7–RC7.8: separate M08 experimental entry points with 3,072- and 4,096-bit limits; exact interval certificates. The largest prime below 2^4096 is certified separately from any construction at a larger size.
- RC7.9: independent recursive Pocklington/elliptic DAG with shared dependencies, separate prime/interval claims, GMP verification and supervised parallel execution. The 16,384-bit (4,933 decimal digit) result is primality by construction, **not** a general next-prime search. The reported speedups are specific to the measured batches.

## Reproduction

```sh
sha256sum -c ARCHIVE_SHA256SUMS
python3 check_integrity.py
unzip IA_m_v0.3.0-rc7.9-recursive-preview.zip
cd IA_m_v0.3.0-rc7.9-recursive-preview
python3 -B verify_rc79.py
bash m08_dag/BUILD.sh
python3 -B iam_m08_dag.py m08_dag/examples/large_batch.json --jobs 4 --timeout 120
```

The mathematical evidence and limitations are those of the preserved original reports; GitHub integrity checks do not constitute a fresh mathematical regression, Lean verification, instrumental validation, or blind external audit. No claims of mathematical priority, universal speedup or general superiority. Original rights and historical limits remain unchanged. No Zenodo update.

After compiling, use `python3 -B verify_rc79.py --allow-extra` to allow locally compiled files, as documented in the frozen candidate.

## Transfer checkpoints

The temporary exact-delta reconstruction was performed on the research branch in commit `d27412eb6bb244b36d8cc05978638d7f3703238e`. The successful assembly commit is `b732090392454a4208c504526ef7c28ad23de67a`. All 789 files of RC6 and all 28 review files were checked against the exact reconstructed archive. The transfer parts and write-enabled assembly workflow have been removed from the current tree. The continuing integrity workflow is read-only and does not execute candidate code. Its initial [integrity run](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47931811453) also completed successfully.
