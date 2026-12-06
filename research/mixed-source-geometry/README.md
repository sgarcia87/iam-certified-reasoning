# Mixed-source fault frontier: geometry matters

Research pilot, 2026-12-06. Baseline: IAM certified reasoning v0.2.5 (f94dc48b472da3502fa351fba62dd63ca9a0c46e). No runtime integration, no release, no priority claim. All measurements and errors here are synthetic.

## Model

A state is (u,v) in F_p^2. The target is v. There are six labelled linear probes, indexed 0..5, with pairwise distinct projective directions, none proportional to the target. Sources are {0,1}, {2,3}, {4,5}. Each probe costs one and may be queried once. The fault family contains the empty support, every singleton and the three within-source pairs. Each of the 12 cross-source pairs may be added independently. Only errors supported inside one allowed pair are admitted: different allowed pairs are NOT allowed to fail simultaneously. All nonzero error values are arbitrary. A deterministic policy must identify the target in every admissible report; impossible histories are vacuously terminal.

All 4096 families per catalogue have fixed optimum six: omitting row i leaves its partner, on whose kernel a nonzero target-changing difference exists; the remaining four readings split into the two other source pairs, yielding a common partial report. Reading all six suffices, because distinct states disagree in at least five rows and two supports of size at most two cannot cover five differences. The direct game establishes that even the weakest family needs five adaptive queries in each tested catalogue; by inclusion this lower bound holds for every tested family.

## Exact finite census

| p | Probe rows | Families with adaptive optimum 5 | Families with optimum 6 |
|---|---|---:|---:|
| 7 | (1,s), s=0..5 | 3195 | 901 |
| 11 | (1,s), s=0..5 | 3326 | 770 |
| 13 | (1,s), s=0..5 | 3388 | 708 |
| 19 | (10,-1),(-1,0),(1,1),(1,2),(1,3),(1,4) | 3368 | 728 |
| 11 | (1,s), s=0,1,2,3,5,7 | 3219 | 877 |

20,480 model/catalogue decisions. The two F11 catalogues differ in 267 decisions. Each 6,596 memoized history state total refers to canonical states across the five catalogues, not independent samples. Monotonicity under adding allowed fault pairs is checked for all families. A second unquotiented minimax over (state, maximal allowed fault support) worlds checks all 431 boundary families and both endpoints over F7 (433 checks, 2,263,141 memoized states). By inclusion, agreement on the maximal winning and minimal losing families determines the entire F7 classification. Also checked both F11 witness cases and the four-query lower bound of the weakest fault family in all five catalogues. No independent exhaustive replay of every boundary over the other catalogues.

### Why the census is exact

For history H=(I,y), candidate states are those with mismatch support inside one allowed fault pair. A history wins when at most one target value is compatible, or when some unqueried row has winning continuations for all possible replies. A budget of five is enforced. The recurrence terminates because each move adds a distinct row. The first implementation computes a Boolean bitset of winning families simultaneously. Compatibility of a mismatch support of size 0 or 1 or a mandatory pair holds for all families; for an optional pair it holds precisely for the families including it; for larger supports it holds for none. Candidate-target ambiguity is obtained by intersection across distinct target values. For two or more observed rows, translate by the unique state matching the first two readings, then scale the first nonzero residual to 1. This is valid because the action x -> lambda(x-z), y_i -> lambda(y_i-r_i z), lambda nonzero, preserves mismatch supports and equality/inequality of target values; all possible future responses are permuted bijectively. With zero or one observed row all histories of that row set are equivalent by translations. The second implementation does not quotient histories by this symmetry.

## Same-field geometry witness

In F11 let A have slopes (0,1,2,3,4,5), B have slopes (0,1,2,3,5,7). Both use the same nine allowed pairs (zero-based): 01, 23, 45, 04, 05, 12, 13, 24, 35, and their subsets. The target is v in both. The fixed optimum is 6 in both; adaptive optimum is 5 for A and 6 for B. Same uniform rank matroid, same fault family, different adaptive optimum. This does not claim that every geometric invariant is insufficient or that projective geometry provides a general advantage.

For A, first read rows 2,3,4,5. Subtract the affine line in slope matching the first two replies and normalize the first nonzero residual to 1. There are 13 classes: (0,0,0,0), (0,0,0,1), (0,0,1,t) for t=0..10. Read row 1 if the normalized report is (0,0,0,1) or (0,0,1,t) with t in {0,4,8}; otherwise read row 0. The independent certificate checker enumerates all 116,281 admissible (state, full report) pairs, checks that equal adaptive transcripts imply equal target, and finds 54,571 distinct transcripts. Row 0 is used in 75,141 reports, row 1 in 41,140. The baseline four-query lower bound is established by the direct game. For B, the adversary replies zero to the first two queries in either order. For each of 60 possibilities (unordered first two rows and third row), the certificate selects the third reply, gives a fourth reply for each of the three fourth-row choices, and for each of two remaining rows gives a fifth reply and two explicit distinct-target compatible states. All 360 leaf collisions are checked independently; the same collisions also rule out any earlier stop. This covers all deterministic policies of depth at most five, not just fixed orders. Reading all six is sufficient. The checker also verifies 12 fixed-plan collisions and rejects 13 of 18 deliberately altered witnesses; the remaining five policy flips are independently exhaustive-checked valid alternatives, not false certificates.

## Reproduction (Python 3.10+; standard library only)

    python verificar.py > resultados.json
    python testigo.py > testigo.json
    python comprobar_testigo.py testigo.json > comprobacion.json

The archive contains frozen outputs and SHA256SUMS. Execute with assertions enabled (do not use -O). No external API or random seed. This is a finite exhaustive proof with a second checker, not a theorem for arbitrary p or arbitrary source catalogues. No real sensor calibration, probabilistic faults, continuous noise or simultaneous distinct pair failures studied. A separate human/agent review and a literature priority search are pending. Do not change the production version based on this alone.
