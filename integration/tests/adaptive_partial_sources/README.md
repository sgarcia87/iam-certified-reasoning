# Optimal adaptation with partial replica-source coverage; mixed-catalogue witness (v0.2.5)

6 December 2026. Research direction: Sergi Garcia Mecinas. The complete-source theorem in the original AI-assisted note independently agrees with the extension in v0.2.4. This note and implementation extend that result to partial coverage and supply a finite mixed-probe example checked by the existing M6 engine. AI-assisted research and checks; no claim of bibliographic priority or human peer review.

## 1. Partial source coverage: exact criterion and costs

Use the affine hypotheses of [v0.2.4](../adaptive_repeats/README.md): trusted `A x=b` over a prime field F_p, coordinate forms `R_i x` jointly surjective on the affine solution space, and `c=lambda A+sum_i mu_i R_i` with every mu_i nonzero. Every coordinate can therefore vary independently and change the target. For each coordinate i, let S_i be the set of sources offering that coordinate. There is one slot per pair (i,s), s in S_i. A slot can be read once, at positive cost w_i independent of s. At most t distinct sources globally may give arbitrary answers in their own slots. A faulty source need not lie on every slot. No additional transient faults or overlapping common causes are admitted. The source sets need not coincide, intersect, or even have the same size.

**Theorem.** A guaranteed determination of the target from this catalogue is possible if and only if every |S_i| >= 2t+1. If this condition holds, order w_1>=...>=w_k, set S=sum_i w_i and T_i=sum_{j>i} w_j. The optimum fixed and initial worst-case adaptive costs remain

    fixed    = (2t+1) S
    adaptive = (t+1) S + t max_i(w_i - T_i).

In particular, unit costs give (2t+1)k and (t+1)k+t. This covers extra replicas and partial or disjoint coverage, not arbitrary linearly dependent measurement forms or different per-source prices.

**Proof of necessity and the fixed optimum.** For any coordinate i, let x and z be two admissible states differing by a right-inverse direction h_i, so R_j x=R_j z for j!=i and the targets differ. If a fixed plan reads at most 2t distinct sources of i, partition those sources into U,V with |U|,|V|<=t. Report the value in z on U and the value in x on V, and the common values elsewhere. The report is admissible in state x with U faulty and in state z with V faulty. If the entire catalogue has insufficient coverage at i, this is a full-report collision; it also rules out every adaptive guaranteed policy. Otherwise at least 2t+1 distinct sources are necessary per coordinate for a fixed plan, and a majority over any 2t+1 suffices. This proves both the criterion and fixed optimum.

**Adaptive upper bound.** Process coordinates in descending cost order. Maintain the set B of sources proved faulty by contradicting a previously confirmed coordinate. Write a=|B|, E=t-a. The current coordinate still has at least 2t+1-a>=2E+1 distinct sources outside B. Query distinct eligible sources until E+1 reports agree. At least one of these sources is reliable, so that value is true. Every discrepant source in the block is now proved faulty and can be excluded globally. If a_i new sources are excluded in block i, the number of readings in the block is E_i+1+a_i, and E_i=t-sum_{j<i} a_j. The total cost equals (t+1)S+sum_i a_i(w_i-T_i), with sum_i a_i<=t. It is at most the proposed adaptive cost. The argument does not require that a removed source was available at later coordinates; learning that it consumes part of a *global* fault budget suffices.

**Adaptive lower bound.** On a completely truthful path of any guaranteed policy, each coordinate must receive at least t+1 readings. Otherwise a state differing only there could explain that entire history using at most t faulty sources. Order coordinates by their first completion of this quota. For a chosen coordinate i in this order, follow the truthful path until just before its (t+1)-st reading, then give an alternative value on its next t slots, keeping all other coordinates faithful. Before a further query there, the history contains t faithful and at most t alternative reports of i. The two states differing only at i explain the same history with at most t faulty sources in either world. The sources in each set are distinct because there is one slot per (i,s); all other coordinates agree in both worlds. Thus at least 2t+1 readings of i are required on that path. Earlier completed coordinates already received at least t+1 readings each, and every remaining coordinate must receive at least one (otherwise it may vary freely while all reports stay compatible). This path costs at least (t+1)S+t(w_i-T_i). Maximizing over i gives the bound for any completion order. If adjacent costs a<b precede a tail of total cost T, swapping them changes their two terms from a-b-T,b-T to b-a-T,a-T. Neither new term exceeds b-T; the others do not change. Descending costs minimize the maximum. For t=0, one reading per coordinate is necessary and sufficient. This proves equality including arbitrary interleaving, not just block policies. A randomized policy required to guarantee the bound on every seed cannot do better. QED.

The impossibility certificate is an explicit pair of admissible states with different target values, two allowed fault sets, and a full common report. The optimum certificate reuses the established affine origin, right-inverse and target-relation witness, checks actual coverage and replays the policy. It is not a theorem about identifying the physical root cause of a measurement fault.

## 2. A mixed catalogue outside the replica theorem

Here the unknown state is (x,y,z) in F_2^3, target z, unit costs, and one entire source may be faulty. The catalogue has seven slots:

| Slot (zero-based) | Source | Form |
|---:|:---:|---|
| 0 | A | z |
| 1 | B | x |
| 2 | A | x+y+z |
| 3 | B | x+y |
| 4 | C | x+y |
| 5 | D | x+y+z |
| 6 | E | y+z |

No direction has three replicas. The complete-grid and partial-coverage theorems do not apply. Independent exhaustive projection of all 72 distinct admissible full reports proves that the least fixed support has size 6; one is {0,1,3,4,5,6}. Exact minimax over all feasible reports and unused slots (1,975 memoized states) proves adaptive optimum 5. The existing M6 solver and its separate reference verifier reproduce that optimum; no new general minimax algorithm is claimed.

A short explicit policy realizes the optimum. Query slots 2,3,5, giving t,u,s respectively (here t is a report bit, not the fault budget). If t=s, this common value is the true x+y+z. Query slot 0 giving v. If v=t+u, return v: at least one of A and B is sound. If v!=t+u, at least one of A and B is faulty and C is sound. Query 4 and return t+r_4. If t!=s, at least one of A,D is faulty, so B,E are sound: read 1 and 6, return r_1+u+r_6. All sums are mod 2. Over the 72 reports this policy stops at four readings on 24 and five on 48. These counts are not probabilities for real-world faults.

**Common-cause negative control.** Add a single allowed common cause affecting all slots of A and D, in addition to the five individual source scenarios. Allow at most one cause. The full report (1,0,1,0,0,1,0) now admits state (0,0,0) with the common A/D cause and state (0,0,1) with source E faulty. Both are valid explanations, and z differs. Thus even all seven readings cannot guarantee the target in this enlarged model. M6 reproduces this full-report collision. This isolates the importance of the declared failure topology; it does not establish a general characterization of adaptive advantage with arbitrary overlapping causes.

## 3. Executable interface

`m01/adaptive_partial_sources` accepts `p,A,b,c,R,cost,errors,sources` and optional `history`. The `sources` field is one list of distinct nonnegative integer IDs per coordinate, rather than a complete implicit grid. The same ID denotes the same source globally. Coverage and cost assumptions are checked; a deficient catalogue receives a full-report collision from the empty history. For adequate coverage the operation returns the exact **initial** optimum and a deterministic on-policy progress record. It does not claim optimality of the remaining cost after arbitrary off-policy histories. Histories have entries `[coordinate,source,value]`, in the returned order. Invalid/off-policy histories or unsupported affine hypotheses abstain. A compatible observation report is not proof of actual source reliability.

The implementation caps p, n, t and equation count as in v0.2.4, and allows at most 4096 slots. `affine` in the optimum certificate contains the old virtual complete-grid proof, including its initial progress; only the outer `progress` applies to the actual partial catalogue. The old operation and scope string remain unchanged. The new operation requires record version 0.2.5 or later.

    python iam.py examples/m01-adaptive-partial.json
    python iam.py examples/m01-adaptive-partial-report.json
    python iam.py examples/m01-adaptive-partial-impossible.json
    python iam.py examples/m06-mixed-sources.json
    python iam.py examples/m06-mixed-common-cause.json

The F19 example uses forms a=10u-v, b=-u, source sets {0,1,2} and {1,3,4}, costs (5,2), t=1. The minimum fixed cost is 21 and adaptive 17. Reports a=(8,9,9) identify source 0 as faulty; b=17 from source 1 then determines v=-a-10b=11 mod 19. Removing one source of b yields a full-report collision.

## 4. Reproduction and limits

The newly supplied `IA_m_adaptacion_fallo_fuente_completa.zip` is preserved verbatim as the four files under `dot_original/`; all three manifest checks pass and its 16 minimax cases (158,576 memoized states) and 390,241 F19 scenarios reproduce `resultados.json` byte for byte. It independently supports the complete-grid result already published in v0.2.4 (with m>=2t+1 rather than exactly 2t+1 available sources).

New partial-coverage tests use independent enumeration of states, faulty-source sets and complete reports, and a separate bitset minimax/projection check. They cover 78 instances, 38 feasible and 40 impossible, 435,202 memoized minimax states, 3,864 admissible complete reports and 3,334 distinct on-policy prefixes. All prefix checks compare confirmed values, excluded sources, and the minimum required fault count against all compatible states. 3,490 invalid certificate mutations rejected; five unsupported inputs and one incompatible ternary report checked. The mixed-catalogue example and common-cause collision are separate tests. The 78 instances are synthetic small controls, not a census of all catalogues or a performance comparison.

Five new gateway cases, 18 rejected altered records, and one unsupported-input abstention. All 19 frozen old records verify, and six representative older M1 examples re-run with their historical version envelopes. The first combined compatibility replay timed out; its M8 examples were not re-run in this follow-up. Their backend source files are unchanged. No general assertion about arbitrary shared faults, continuous noise or scientific novelty is made.

    (cd tests/adaptive_partial_sources/dot_original && sha256sum -c SHA256SUMS && python verificar.py | cmp - resultados.json)
    python tests/adaptive_partial_sources/test_partial.py | cmp - tests/adaptive_partial_sources/results.json
    python tests/adaptive_partial_sources/test_gateway.py new
    python tests/adaptive_partial_sources/test_gateway.py frozen 0 10
    python tests/adaptive_partial_sources/test_gateway.py frozen 10 19
    python tests/adaptive_partial_sources/test_gateway.py legacy

No third-party data or model weights are required for these new tests. The original source notices and rights remain unchanged. Further work: characterize the adaptive advantage in general mixed affine catalogues and design practical certificates beyond the finite M5/M6 state limits.
