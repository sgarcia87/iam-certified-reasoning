# IAMath RC7.7 — Arithmetic Preview (RC7.6 + M08-3072)

Research direction: Sergi Garcia Mecinas. Private experimental distribution. The main engine `iam.py` and all of its mathematical backends remain **byte-identical to RC7.6**, including the exact mask, optional lazy coverage and opt-in verified feasible checkpoints. Its records and inventory still identify themselves as RC7.6. The new isolated entry point `iam_m08.py` identifies its new records as `0.3.0-rc7.7-m08-3072-preview`. This is a packaging/extension preview, not a change to the stable release. No GitHub, Zenodo or rights changes.

## Run the observation engine

See `archive_rc76_root/README.md` for the inherited operations, resource contracts, the M01 legacy isolation, and the checkpoint and lazy-coverage modes. No mask patch is applied twice. The newly supplied patch already matches the mask in RC7.6.

```sh
python -B verify_package.py
python -B iam.py --list
python -B iam.py request.json --timeout 5 --lazy-coverage
```

## New explicit M08 route

```sh
python -B iam_m08.py --list
python -B iam_m08.py request.json --timeout 340
python -B iam_m08.py request.json --verify-detailed record.json --timeout 300
```

Linux/POSIX, Python 3, assertions enabled. `iam_m08.py` accepts only `m08/next_hybrid` and `m08/check_hybrid_next`. It is one-shot, not NDJSON. It is not a general legacy gateway and cannot invoke M01. Natural starts/candidates and proof terms are capped at 3,072 bits (925 decimal digits), the search gap is capped at 1,000. The verifier is the reference Python checker with the supplied exact size-limit patch. Proposal and verification are separate worker processes under one wall deadline. The new route has its own explicit (0,1800] s timeout, 1 GiB address-space limit and bounded JSON; the main protected engine keeps its original 60 s cap. Deadline cleanup may take additional wall time. This is a local research process, not a security sandbox for hostile code.

For starts up to 2,048 bits the old Pocklington proposer remains an option; for larger starts, PARI/GP must be installed. The optional PARI proposer is not trusted and cannot mark an output valid; it must return a certificate accepted by the independent checker. The stack is increased to 256 MB when the candidate search interval can reach beyond 2,048 bits. No fixture lookup. SymPy is an optional dependency of the producer, never of the verification worker. Neither the old FLINT proposer nor Lean are extended. Requests specifying Lean are rejected explicitly; no downgrade. The old RC3 checker, and its 2,048-bit contract, remain frozen and are used for old RC3 Python record verification. The supplied 3,072-bit experimental records can be rechecked directly with their original version and hashes. No old flag is treated as proof; the result and all witnesses must pass. An imported certificate uses `check_hybrid_next` with the certificate included in `problem` and is bound to the new request.

`--verify-detailed` gives `valid` (exit 0), `invalid` (1) or `inconclusive` (3), with canonical request and record hashes. `--verify` retains boolean output; generation exits 0 only for a checked record and 3 for abstention. `--list` cannot be combined with a request or verification. Verification never invokes a producer. A timed-out search is not an impossibility result. New M08 has not been integrated into the main Gateway's 11 protected operations; it is an explicit separate experimental route.

## Evidence, limits and reproduction

All four new original ZIPs are in `sources/`. `REGRESION.md` states what was re-executed; `audit_rc77/results/` stores the actual outputs. `python -B audit_rc77/reproduce.py` repeats small, interface, Observa and selector tests, with the original five-second selector deadline. Add `--full` to verify the four archived large-prime records and independent gap checks; no regeneration of large primes is implied. `bash REPRODUCIR.sh --quick` retains the previous RC7.6 tests; historical modes require the exact RC7.4 archive (`IAMATH_HISTORY`) as before. Benchmark times depend on equipment and load. A missing CSV prevents reproducing the underlying caolinita refinement; the exact summarized problem and certificates remain reproducible. Source descriptions and the full RC7.6 predecessor stay separate from the operational extension.
