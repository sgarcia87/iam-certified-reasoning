# Hasse-free elliptic/Pocklington hybrid checker

7 December 2026. Research direction: Sergi Garcia Mecinas. AI-assisted formalization. Research branch, not a release or a novelty claim.

**Verified commit:** [7c0498f59351b0f144e500e03324b289ecf5eab2](https://github.com/sgarcia87/iam-certified-reasoning/tree/7c0498f59351b0f144e500e03324b289ecf5eab2/formal/m8). **Successful run:** [47725394414](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47725394414). Lean 4.19.0 and Mathlib v4.19.0, c44e0c8ee63ca166450922a373c7409c5d26b00b. Ten compiled Lean modules contain 38 theorem declarations, 28 audited with #print axioms. The separately supplied RunHybrid.lean runner was hashed but not executed by this CI run. Only standard Lean axioms were reported.

## Proof

Use a short Weierstrass curve over ZMod n with discriminant a unit. The input affine point determines b=y²−x³−ax. Every division checks its proposed inverse by multiplication, and failure is distinguished from infinity. Theorems safeAdd_sound and safeMul_sound prove that accepted operations commute with every reduction to a field. If q is prime, R=sP is affine and qR=0, then over any prime divisor r of n the point R has order q. The elementary bound on nonsingular points is at most 2r+1, since for each x there are at most two y, plus infinity (point_bound). Thus q≤2r+1. If n were composite, its smallest prime factor r satisfies r²≤n, so (q−1)²≤4n. The checker requires the stricter opposite inequality, proving n prime (stepOK_sound). Recursing through the chain and terminating in the previously proved Pocklington tree establishes hybridCheck_sound. Complete interval coverage and typed witnesses give nextHybridOK_sound and checkHybridText_sound for arbitrary parsed text accepted by the Lean function.

No Hasse theorem is assumed, nor any deterministic Miller–Rabin acceptance bound. Miller–Rabin is used solely as a proved nonprimality witness. This criterion is more restrictive than standard ECPP. The group law comes from Mathlib, not a new proof of associativity.

## Evidence

All ten historical PARI chains were converted locally: 162 of 163 elliptic steps meet the stronger inequality; replace the last step of the 81-digit chain (30319407523056609169) by a Pocklington tree. The ten terminal primes are proved by Pocklington down to 2. All ten converted records passed an independent Python implementation; 24 mutations rejected and 4,400 small random steps checked, including 3,400 composite moduli with zero accepted. Those local results and all converted records are retained in the separately supplied ZIP, not all uploaded here. The three uploaded normalized records (40, 81, 601 digits) are mathematical data, not the original private packages. Their SHA-256 values match the local converted files.

The green CI run repeats the 575 Pocklington regressions and executes 27 hybrid cases (3 positive, 24 negative). In particular the 601-digit next-prime record has 81 elliptic links and 542 intermediate witnesses; its entire input hash is checked against the local conversion. The hybrid regression including that large case took about 138 seconds after the adapter axiom report. This is a runtime evaluation of a formally sound checker, NOT an individual 601-digit theorem proved by kernel evaluation of the certificate. No probabilistic primality oracle is trusted in the soundness proof. Runtime/compiler correctness and parser canonicalization remain outside the proof.

## Reproduce

See the pinned workflow .github/workflows/iam-m8-lean.yml, the new HYBRID_SHA256SUMS (17 entries), and the earlier README. The exact green commit and run are the primary references. Several earlier runs failed on syntax, dependent elimination, ring homomorphism numerals and monadic error simplification; the final run resolves those problems. The local environment could not resolve GitHub or install Lean. No claim is made to certify every ECPP certificate, production resource limits, the original Python code, the rc2 engine, or the Hasse bound. No changes to stable main or Zenodo. Human review and priority remain pending.
