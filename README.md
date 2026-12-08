# IAM certified reasoning

**Integration v0.2.5 — 6 December 2026**

The principal capabilities of M1–M12 now share a single structured request, certificate and verification interface. See [the executable integration](integration/README.md) for installation, operations, examples and scope. The original source components are isolated to avoid conflicting imports; independently verified records remain conditional on their mathematical premises. This is not a general language-understanding or production reasoning system.

```sh
cd integration
python -m pip install -r requirements.txt
sha256sum -c SHA256SUMS
python iam.py --list
python iam.py examples/m01-linear.json > result.json
python iam.py examples/m01-linear.json --verify result.json
python test_integration.py
```

[Integration test results](integration/results.json): 19 verified examples across all 12 modules, 38 rejected record mutations, 32 cross-backend decisions on 8 common planning tables, and one identical M9/M10 certificate. Historical M12-only entry points are preserved in [the prior commit](https://github.com/sgarcia87/iam-certified-reasoning/tree/a455f3bac5e0f78b7e30aa550d244b393c8915b1); the current active code is in `integration/`. The prior [theta benchmark](docs/BENCHMARK_THETA.md), [M12 study](docs/FORMALIZACION_M12.md), and existing [rights notice](RIGHTS.md) remain available. No license change, model weights, raw third-party data or private archives are included.

## Latest research candidate — RC7.9 Recursive Certificate Preview (7 December 2026)

[Candidate documentation and reproduction](https://github.com/sgarcia87/iam-certified-reasoning/tree/137738639339637e1ebf9b5a2646551d79cfc8b1/candidates/rc7.9-recursive-preview-2026-12-07) · [Exact complete archive](https://github.com/sgarcia87/iam-certified-reasoning/blob/137738639339637e1ebf9b5a2646551d79cfc8b1/candidates/rc7.9-recursive-preview-2026-12-07/IA_m_v0.3.0-rc7.9-recursive-preview.zip) · [Successful archive integrity check](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47931941995).

The experimental RC7.9 archive contains 1,323 files, with 1,322 checked manifest hashes, and preserves the 789 RC6 files. SHA-256: `28b72ce202324d435e18ad37b30e03960ca89624997b1f25fc12f9eb61358ac3`. RC7–RC7.6 extend continuous observation planning with shared bias, protected legacy-record migration, exact rational handling, explicit verification status and request/record hashes, exact overlap pruning, and optional lazy search and verified feasible-plan recovery. RC7.7–RC7.9 add separate M08 arithmetic previews and a recursive GMP certificate DAG with shared dependencies, independent prime/interval claims and parallel verification. The largest prime below 2^4096 is certified; the larger 16,384-bit (4,933-digit) prime is obtained by certified construction, not a general next-prime search. Performance results apply to the documented test banks.

**Trust boundary:** the historical v0.2.5 integration below is preserved for reproduction and includes a known weakness in the historical M01 affine verifier. Use RC7.9 protected M01 routes and explicit migration for new mathematical guarantees; do not treat historical replay as protected certification. RC7.9 remains a Preview, not a replacement stable release. The GitHub workflow verifies archive integrity, not a new complete mathematical regression. No new blind external audit, Lean replay, instrumental validation, priority claim, or Zenodo update.

## Earlier research candidate — RC6 Continuous Preview (7 December 2026)

[Candidate documentation, review sources and reproducible evidence](https://github.com/sgarcia87/iam-certified-reasoning/tree/d0f3647a4fa50a2a499af404fba8f75fefc97f9f/candidates/rc6-continuous-preview-2026-12-07) · [Download the exact complete archive](https://github.com/sgarcia87/iam-certified-reasoning/blob/d0f3647a4fa50a2a499af404fba8f75fefc97f9f/candidates/rc6-continuous-preview-2026-12-07/IA_m_v0.3.0-rc6-continuous-preview.zip) · [Successful archive integrity and assembly run](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47862914029).

The frozen RC6 candidate includes RC5, RC4 and RC3. RC5 integrates exact third-moment bounds (including interval-valued premises and incompatibility certificates) with finite-alphabet homometry observation planning. RC6 adds continuous affine adaptive planning for at most two nonrepeated readings, fixed optimal plans under rational polyhedral/shared bounded errors, exact optimal-cost certificates, and execution of certified policies. These two new continuous routes are separate; arbitrary-depth adaptation and shared-error continuous adaptation are not implemented. Synthetic directed examples give fixed/adaptive costs 3/2 and 5/3; 9,786 source comparisons and 80 additional reference models (30 boundary cases) are documented, alongside mutation and gateway tests. The full legacy CLI regression passed in RC5 but timed out in RC6 after 11 confirmed examples on the second attempt; Lean, FLINT/PARI generation and external blind validation were not re-run. The 789-entry archive has 788 checked manifest hashes, and the 719-file nested RC5 manifest is preserved. CI checks integrity, not the mathematical claims. The stable code below is unchanged; this is not a stable release, a general superiority claim or a Zenodo update.

## Exact observation planning (v0.2.1)

[Theory, certificates and reproducible tests](integration/tests/scalable_observation/README.md). The scalable one/two-reading search is now integrated in M1 and extends to larger supports by projective compression and prefix contraction. It returns an exact lexicographic optimum or verified cardinality bounds and a feasible plan if the search is cut off. A second operation appends exact reports, detects contradictions and replans. Tested on 1,600 independently enumerated affine problems, 180 constructed cases of size 3–8, and two 20,000-reading catalogues. All 19 frozen v0.2.0 records remain verifiable. See [test results](integration/tests/scalable_observation/results.json) and [gateway results](integration/tests/scalable_observation/gateway_results.json). The exact affine adaptive lower bound does not cover nonlinear, noisy or faulted observations.

```sh
cd integration
python tests/scalable_observation/test_scalable.py
python tests/scalable_observation/test_gateway.py
python iam.py examples/m01-scalable-plan.json
```

## Shared-premise certificates and matched-output benchmark (v0.2.2)

[Reproduction, results and limits](integration/tests/sympy_comparison/README.md). The expanded 1,652-case comparison was replayed with identical decisions and 24 gateway smoke results. The exact matched-output SymPy control reproduced the speed advantage for the studied tasks; an exact NumPy control is faster at large sizes. M1 now verifies batches of claims sharing one affine system, with optional integer NumPy elimination. M8 accepts untrusted candidate primes and factor hints while verifying every interval witness; the previously pending next prime is now certified with 18 intervening composite certificates. The additional tests cover 1,200 exhaustively enumerated claims, 1,152 batch claims, record mutations and backwards compatibility. These are specialized classical algorithms, not a claim of general superiority or novelty.

```sh
cd integration
python tests/sympy_comparison/benchmark.py
python tests/sympy_comparison/test_gateway.py
python iam.py examples/m01-linear-batch.json
python iam.py examples/m08-next-hints.json
```

## Source-aware robust observation (v0.2.3)

[Model, certificates and tests](integration/tests/robust_observation/README.md). Two new M1 operations, `robust_plan` and `robust_decode`, support explicitly declared adversarial masks for individual readings, complete sources and overlapping common causes. Projective compression preserves the survival signature; overlapping constraints use cut/exclusion certificates and disjoint survivor sets use independently replayed affine plans. The solver certifies lexicographic optimality or returns a feasible plan and verified bounds. 1,000 finite-state plan comparisons, 3,000 report comparisons, 4,002 rejected invalid mutations and seven new gateway cases passed. The 96- and 480-slot constructed redundant catalogues have certified minima of three and six. Claude's 23 previously accepted mutations were individually reexamined: 22 valid or equivalent witnesses and one non-binding diagnostic counter; no invalid mathematical witness in that list. The legacy gateway replay was split after a timeout; 19 frozen records and three representative earlier-version records verify. Fixed discrete fault models only; no continuous noise, automatic fault discovery, universal acceleration or adaptive optimality claim.

```sh
cd integration
python tests/robust_observation/test_robust.py
python tests/robust_observation/audit_survivors.py
python tests/robust_observation/test_gateway.py new
python tests/robust_observation/test_gateway.py frozen
python tests/robust_observation/test_gateway.py legacy
python iam.py examples/m01-robust-plan.json
python iam.py examples/m01-robust-decode.json
```

## Optimal adaptive replica costs and recursive prime hints (v0.2.4)

[Adaptive theorem, certificates and tests](integration/tests/adaptive_repeats/README.md): The exact weighted-coordinate optimum extends to a complete grid of replica sources with at most t wholly faulty sources. The new `adaptive_repeats` operation verifies affine coordinate freedom and the target relation, returns the exact initial worst-case costs and checks policy-consistent reports. 60 independent finite minimax comparisons, 6,410 admissible complete reports, 39,026 prefixes, 300 transformed affine problems and 3,068 rejected mutations passed. This closed form is not an optimum for arbitrary mixed or incomplete catalogues, overlapping common causes, or continuous noise.

[Recursive factor proposals](integration/tests/recursive_hints/README.md): `prime_with_recursive_hints` and `next_with_recursive_hints` accept descendant factor tables. With complete hints they need no SymPy import. The existing prime verifier is unchanged. All 24 directed regressions certify both the prime and the next-prime interval offline; top-only proposals abstained in all 24. This does not resolve the 31 historical larger-prime abstentions. The original real-SymPy timing rerun and Claude's prior independent audit are distinguished from this release's tests. Four new gateway cases, 16 rejected altered records, 19 frozen old records and five earlier-version compatibility cases pass.

```sh
cd integration
python tests/adaptive_repeats/test_adaptive.py minimax
python tests/adaptive_repeats/test_adaptive.py replay
python tests/adaptive_repeats/test_adaptive.py affine
python tests/recursive_hints/verify_bank_offline.py
python tests/adaptive_repeats/test_gateway.py new
python iam.py examples/m01-adaptive-repeats.json
python iam.py examples/m08-next-recursive-hints.json
```

## Partial replica-source coverage and mixed catalogues (v0.2.5)

[Theorem and independent checks](integration/tests/adaptive_partial_sources/README.md): the exact initial weighted minimax cost extends to arbitrary partial or disjoint source coverage of independent affine coordinates under a global budget t, provided each coordinate has at least 2t+1 distinct sources. Deficient coverage yields an explicit full-report collision. `adaptive_partial_sources` verifies the affine hypotheses and coverage, and replays the policy. The follow-up complete-grid note reproduced all 390,241 F19 scenarios and 16 minimax cases. New tests: 78 instances, 38 feasible and 40 impossible, 435,202 minimax states, 3,864 admissible reports, 3,334 prefixes and 3,490 rejected invalid mutations.

A seven-slot mixed F2 catalogue has minimum fixed cost 6 and adaptive cost 5 without triple replicas of any direction. The existing M6 solver and its separate reference verifier agree with independent enumeration. Adding an allowed common cause affecting A and D makes even the full report ambiguous. This is a finite witness, not a general characterization. Five new gateway cases, 18 rejected mutations, 19 frozen records and six earlier M1 examples passed. The combined legacy replay timed out; M8 backends are unchanged and were not completely re-run. No continuous-noise or bibliographic-priority claim.

```sh
cd integration
python tests/adaptive_partial_sources/test_partial.py
python tests/adaptive_partial_sources/test_gateway.py new
python iam.py examples/m01-adaptive-partial.json
python iam.py examples/m06-mixed-sources.json
python iam.py examples/m06-mixed-common-cause.json
```

Research hub: [IA_m](https://github.com/sgarcia87/IA_m).

### Archive continuity supplement (7 December 2026)

[Independent RC7 audit and historical archive inventory](https://github.com/sgarcia87/iam-certified-reasoning/tree/4fc0a82936b33edfa336fcfe96e9ac25401c48db/research/archive-continuity-2026-12-07): exact original audit ZIP, missing RC7.4 root snapshot files and hashes of the intentionally detached historical containers. The original operational RC7.9 ZIP is unchanged. The detached historical ZIP containers are retained separately in the researcher's library, not claimed to be standalone GitHub deposits. No new mathematical regression is implied.

## External arithmetic observability preview — 8 December 2026

[Separate research branch and exact regression controls](https://github.com/sgarcia87/iam-certified-reasoning/tree/1fddee1cd2495aec78b36cd4d0c210378dfaacd2/research/observability-arithmetic-2026-12-08). The standalone Python controls replay 1,000 finite integer identities (945 in the stated support), reject three sign/cutoff mutations and check two signed rational-frequency grouping examples. They are a candidate bank for future Observability work, not an extension of RC7.9, a proof of an analytic estimate, or a new engine release. The original private audit and research notes remain separate. Stable integration and RC7.9 are unchanged.
