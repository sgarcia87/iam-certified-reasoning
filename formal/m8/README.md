# IA_m M8 — formally sound Pocklington and next-prime checker

7 December 2026. Research direction: Sergi Garcia Mecinas; AI-assisted formalization. Research branch, not a stable release. The previous fractional-divisor vulnerability is the motivation.

## Verified state

[Successful GitHub Actions run 47722559722](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47722559722), exact [source commit 252c9eb](https://github.com/sgarcia87/iam-certified-reasoning/tree/252c9eb44ca5f9a4485858a17af496b5cef7f9e0/formal/m8). Lean 4.19.0 (6caaee842e94), Mathlib v4.19.0 pinned to c44e0c8ee63ca166450922a373c7409c5d26b00b. Five Lean files compile; 20 theorem declarations, 16 audited with `#print axioms`. Only standard Lean axioms (propext, Classical.choice, Quot.sound) were reported. No sorryAx or native-evaluation axioms. The finite regression is an executed test, not a theorem proved by native_decide.

* Gap.lean: binary modular exponentiation correctness; soundness of Miller–Rabin rejection (not acceptance); natural-number divisor witnesses; complete intermediate-interval coverage.
* Pocklington.lean: partial factorization theorem (known factor F divides n-1, F²>n); recursive typed certificate verifier with separately checked factor primalities; exact next-prime soundness. The universal theorem no_skip_seven rejects every typed proof claiming 11 is the next prime after 6.
* Portable.lean: adapter for the existing M8 Pocklington records. Theorem checkPockRecord_sound says that returning .ok n implies IsNextPrime start n and n-start<=cap, for arbitrary parsed JSON. No external prime-search backend is trusted in this implication. ECPP gap mode proves only the absence of primes strictly between start and candidate, not candidate primality.
* ECPPBound.lean: group order divisibility and exact integer fourth-root bound, conditional on local group/cardinality hypotheses. It is NOT a complete proof of the elliptic-curve implementation, its reduction at prime divisors, Hasse's bound, or the deterministic MR terminal test.
* TestPortable.lean: 575/575 runtime regressions, 204 positive (200 trial-division cases, 3 historical Pocklington records, 1 gap-only case) and 371 negative, including detached requests, wrong positions, missing witnesses, malformed integer tokens and false skips. The historical records for 1009, 10007 and 10^39+3 were compared to the supplied M8 archive using canonical JSON FNV-1a checksums; the incorrectly transcribed parent of factor 7963 was corrected before the green run. The original 3.5 attack is also preserved.

## Reproduce

Use the exact commit above and official Lean 4.19.0, with Mathlib at the pinned commit. The workflow .github/workflows/iam-m8-lean.yml includes installation, imports, and exact checks. In a disposable environment, copy the seven manifest files into the Mathlib working directory and execute:

```sh
sha256sum -c SHA256SUMS
python3 test_cases.py > cases.json
lake env bash -c 'export LEAN_PATH="$LEAN_PATH:$PWD"; lean -o Gap.olean Gap.lean && lean -o Pocklington.olean Pocklington.lean && lean -o ECPPBound.olean ECPPBound.lean && lean -o Portable.olean Portable.lean && lean TestPortable.lean'
```

For a single existing Pocklington next-prime record, use:
```sh
lake env bash -c 'export LEAN_PATH="$LEAN_PATH:$PWD"; lean --run Portable.lean next 1000 1000 /absolute/path/to/record.json'
```
For a PARI record, mode gap checks only the skipped integers. It never outputs next_prime_verified. The caller must supply the requested start and cap separately.

## Boundaries and audit ledger

The formal soundness statement is for the Lean checker, not Python code, the generator, or a formally verified compiler/runtime. The JSON adapter uses Lean's parser; canonical byte parsing, duplicate-key policy, complete equivalence to the corrected Python schema, and resource exhaustion resistance remain unverified. It accepts a mathematical subset/superset of certain Python engineering rules (e.g. factor sorting and duplicate factors are not needed for soundness when the product and witnesses are checked). It has a depth bound of 256 and explicit numeric/factor limits. The finite tests do not establish completeness of acceptance of arbitrary M8 records. Only three historical full Pocklington records were replayed in this Lean regression, not all previous Python validations. The 601-digit ECPP result is not newly kernel-certified. Hasse and local elliptic reduction remain proof obligations. Human review and novelty assessment are not replaced by this check.

Local Lean installation was unavailable because DNS resolution failed; compilation was run through the pinned GitHub workflow. Earlier CI runs exposed syntax/import and implicit-argument errors and the transcribed fixture was corrected. The final run is the reported one. Mathlib's prebuilt cache is used, not a from-source rebuild. The stable main and rc2 are unchanged. No Zenodo change.

## Follow-up — Hasse-free hybrid checker

See [HYBRID.md](HYBRID.md) and [the successful 601-digit run](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47725394414). A stricter elementary point bound replaces Hasse in the soundness proof; modular group reduction, the recursive hybrid certificate, and the next-prime text acceptance implication are now kernel-checked. All ten historical converted records pass Python and three (40, 81, 601 digits) pass the Lean executable regression. Earlier ECPP limitations above describe the previous phase; the general Hasse-based checker remains unproved. RC2 and main are unchanged.
