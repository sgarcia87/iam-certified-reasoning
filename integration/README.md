# IAM certified reasoning — integration v0.2.5

Working integration of the principal capabilities of M1–M12. Research direction: Sergi Garcia Mecinas; AI-assisted implementation and checks. The original source files are preserved as isolated backends and identified in SOURCE_MANIFEST.json. The extracted M12 role grammar omits model/network code. The new gateway, workers and integration tests use structured JSON; no arbitrary import or user code execution is exposed. This is a research CLI, not a network service or a secure sandbox for hostile inputs.

## Run

Python 3.10+ and Node.js 18+ (M11 only). NumPy/SciPy for M9–M10, SymPy for M8 proof search. Tested Python 3.13, NumPy 2.3.5, SciPy 1.17.0, SymPy 1.14.0, Node 22.16.0.

    python -m pip install -r requirements.txt
    sha256sum -c SHA256SUMS
    python iam.py --list
    python iam.py examples/m01-linear.json > result.json
    python iam.py examples/m01-linear.json --verify result.json
    python test_integration.py

Run with assertions enabled; the gateway invokes Python workers with -I, and uses a timeout per request. A failed solver, missing dependency, time limit or invalid certificate never returns a verified result. Engineering size limits do not establish mathematical impossibility. The common record hash binds the complete request, including module and operation; this is not a digital signature or a proof of the truth of the premises.

## Operations and verification boundary

| Backend | Operations | What is checked |
|---|---|---|
| M1 | linear, lift, reflection, scalable_plan, observe_exact, linear_batch, robust_plan, robust_decode, adaptive_repeats, adaptive_partial_sources | modular identities and witnesses; exact affine planning with optimality or bounds; append exact observations; fixed plans and report decoding under explicit failure masks; optimal repeated-coordinate policy under either declared model |
| M2 | hasse, congruence | exact candidate monomials, Hasse observation kernel, minimum in specified repair catalogue |
| M3 | lift | unit equations modulo prime powers and solution/incompatibility witnesses |
| M4 | plan | exact finite cost-sensitive Bellman certificate |
| M5 | plan | finite robust minimax under specified faulty sources/transient errors |
| M6 | plan | explicit report enumeration, uncertain fault topologies; worst/full/partial modes |
| M7 | plan, homometry | tree/collision and cyclic mod-3 profile; independent optimality only for small tables |
| M8 | prime, next, prime_with_hints, next_with_hints, prime_with_recursive_hints, next_with_recursive_hints | Pocklington/MR compositeness and complete preceding interval witnesses; no new primality algorithm |
| M9 | bounds, faults, plan | exact rational certificates for moment polytopes, unions and extra scalar measurements |
| M10 | histograms | complete compatible target set for the stated signed histogram model and global endpoint witnesses |
| M11 | contrast | replay of the three-contrast learner with verified prior decisions; at most one faulty contrast, not arbitrary shared sensor faults |
| M12 | structured, text | affine congruences, ramified coefficient visibility and controlled-source/attested interpretation |

`examples.json` contains complete input records and output certificates. The small test runner also accepts `part START STOP`, `cross START STOP`, and `finish` for environments with short execution limits. A `verified` record means the backend checker accepts the stated scope; it does not mean every proposition is true. Refutation, inconsistency, ambiguity and impossibility are legitimate verified outcomes. A free-text M12 interpretation is not certified without controlled grammar or explicit caller attestation; a caller attestation does not prove semantic equivalence.

The gateway does not silently translate between incompatible error models. In particular M11 counts faults per contrast, while M5/M6/M10 can model shared causes. M9/M10 rational certificate checking is distinct from numerical candidate generation. M7's large-table verification checks the resulting tree but does not independently prove its minimum cost.

## Integration tests

19 examples from 12 modules, 38 modified records rejected, 8 common clean tables checked across M4–M7 (32 results), and one exact certificate equality between M9 and the compiled M10 problem. Unknown prose abstains. These are development smoke and compatibility tests, not a new independent full replay of the original suites or a blind natural-language benchmark. The main M1–M12 capabilities now share the gateway; some subsidiary experiments remain separate: calibration training/monitor, large homometry censuses, theta derivations, and extended learning simulations. Theta proofs live in padic-theta-observability. No universal end-to-end automated composition is claimed.

## v0.2.1: scalable exact observation loop

[New theory, limitations and tests](tests/scalable_observation/README.md). Projective compression preserves the lexicographic optimum (number of readings, cost, indices); the pair search extends to larger supports by exact prefix contraction. Budget exhaustion returns verified cardinality bounds and a feasible plan, not an unproved cost optimum. The new operation `observe_exact` appends caller-supplied readings, checks for contradictions and updates the plan. For exact affine states, adaptivity cannot improve the guaranteed minimum number of readings; this does not extend to other error models.

    python tests/scalable_observation/test_scalable.py | cmp - tests/scalable_observation/results.json
    python tests/scalable_observation/test_gateway.py | cmp - tests/scalable_observation/gateway_results.json
    python iam.py examples/m01-scalable-plan.json

The scalable observation operations were introduced in version 0.2.1; frozen 0.2.0 records remain verifiable. See the separate test summaries for the new controls. No general autonomous orchestration is implied.

## v0.2.2: shared-premise certificates and matched-output benchmark

[Comparison and reproduction](tests/sympy_comparison/README.md). M1 can now certify many affine conclusions with one shared reduction; an optional exact NumPy reducer is available. M8 accepts untrusted factor hints and candidate next primes, independently checking the complete interval. The original 1,652-case comparison was reproduced and extended with matched-output SymPy/NumPy controls, 1,200 exhaustive small claims and 1,152 batch claims. Record version 0.2.2 accepts earlier compatible records; old versions cannot claim the new operations.

    python tests/sympy_comparison/benchmark.py
    python tests/sympy_comparison/test_gateway.py

## v0.2.3: source-aware robust observation

[Model, certificates and reproducible controls](tests/robust_observation/README.md). M1 now supports fixed-plan optimization and partial-report decoding for arbitrary declared families of faulty-slot masks, including independent readings, entire sources and overlapping common causes. Compression uses both the projective row direction and its failure-survival signature. The solver uses disjoint survivor subproblems or a finite cut/exclusion proof; if the search is incomplete, it returns a feasible plan and verified bounds, not a false optimum. 1,000 finite-state plan comparisons, 3,000 report comparisons, 4,002 rejected mutations, and seven gateway cases passed. All 23 accepted mutations in Claude's older audit were individually reexamined: 22 valid/equivalent witnesses and one non-binding diagnostic counter. No automatic discovery of faults, continuous noise or adaptive optimality is claimed.

    python tests/robust_observation/test_robust.py | cmp - tests/robust_observation/results.json
    python tests/robust_observation/audit_survivors.py | cmp - tests/robust_observation/audit_results.json
    python tests/robust_observation/test_gateway.py new
    python tests/robust_observation/test_gateway.py frozen
    python tests/robust_observation/test_gateway.py legacy
    python iam.py examples/m01-robust-plan.json
    python iam.py examples/m01-robust-decode.json

Records from 0.2.0–0.2.2 remain accepted for operations that existed in those versions; robust_plan and robust_decode require version 0.2.3 or later. See the separate test summaries and source manifests. The gateway batch was split after the execution environment timed out, not counted as a single successful uninterrupted replay.

## v0.2.4: optimal adaptive replica costs and recursive prime hints

[Adaptive observation theorem and tests](tests/adaptive_repeats/README.md): the exact initial worst-case weighted cost formula for independent coordinates extends to a complete grid of replica sources, with a bound on the number of entirely faulty sources. Excluding a source is justified only after a disagreement with a certified coordinate. `adaptive_repeats` checks affine coordinate freedom and the target relation; it then returns the optimal initial fixed/adaptive costs and verifies an on-policy history. New controls: 60 explicit minimax comparisons, 6,410 complete reports, 39,026 prefixes, 300 transformed affine problems and 3,068 rejected invalid mutations. This special closed form does not cover incomplete or arbitrary mixed catalogues, continuous noise or overlapping common causes.

[Recursive factor proposals](tests/recursive_hints/README.md): M8 accepts descendant hints and optionally uses SymPy for missing nodes; the existing verifier is unchanged. All 24 directed chains and corresponding next primes are verified offline, and the previous top-only generator abstains in all 24. This does not resolve the 31 historical abstentions. The original real-SymPy timing rerun and Claude's prior independent audit are distinguished from the new computations.

    python tests/adaptive_repeats/test_adaptive.py minimax
    python tests/adaptive_repeats/test_adaptive.py replay
    python tests/adaptive_repeats/test_adaptive.py affine
    python tests/recursive_hints/verify_bank_offline.py
    python tests/recursive_hints/test_recursive.py negative
    python tests/adaptive_repeats/test_gateway.py new
    python tests/adaptive_repeats/test_gateway.py frozen 0 10
    python tests/adaptive_repeats/test_gateway.py frozen 10 19
    python tests/adaptive_repeats/test_gateway.py legacy

The four new gateway cases and 16 altered records pass their expected checks, as do the 19 frozen old records and five representative earlier-version examples. Operations introduced here require record version 0.2.4 or later. These tests are separate from a complete replay of every earlier suite.

## v0.2.5: partial source coverage and mixed-source witness

[Theorem, exact tests and interface](tests/adaptive_partial_sources/README.md). The optimal adaptive cost of v0.2.4 remains valid for arbitrary partial or disjoint replica-source coverage provided each independent coordinate has at least 2t+1 distinct sources under a global budget t. The new `adaptive_partial_sources` operation verifies these hypotheses, replays a certified policy or produces a full-report collision when coverage is deficient. The original complete-source note (390,241 F19 scenarios, 16 minimax cases) was reproduced. New controls cover 78 instances, 38 feasible and 40 impossible, 3,864 reports, 3,334 prefixes and 3,490 invalid mutations. A mixed F2 catalogue outside the replica theorem has fixed optimum 6 and adaptive optimum 5, checked independently and by M6; one extra common cause makes all seven readings insufficient. Five new gateway cases, 18 rejected mutations, 19 frozen records and six earlier M1 examples passed. The full combined compatibility replay timed out; the unchanged M8 backend was not fully re-run here. No optimum for arbitrary mixed catalogues or continuous noise is claimed.

    python tests/adaptive_partial_sources/test_partial.py
    python tests/adaptive_partial_sources/test_gateway.py new
    python iam.py examples/m01-adaptive-partial.json
    python iam.py examples/m06-mixed-sources.json
    python iam.py examples/m06-mixed-common-cause.json

## Provenance and rights

Source modules selected from the researcher's original M1–M12 archives (all direct manifests checked). Original research scripts are not relicensed. New code is published without a new general software license; historical IA_m license terms and other prior permissions remain unchanged. No model weights, user credentials or third-party datasets included. See source manifest for exact bytes. Copyright interests lawfully held by Sergi Garcia Mecinas; academic citation and lawful reuse welcome.
