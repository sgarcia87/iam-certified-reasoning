# IAMath Observability — external arithmetic regression preview

Research direction: Sergi Garcia Mecinas, AI-assisted. 8 December 2026.

This separate branch is a candidate regression bank, **not an integrated solver, RC8, or a new release of IAMath**. Stable v0.2.5 and RC7.9 remain unchanged. The private audit and mathematical proof drafts are not redistributed. The code here is a stand-alone finite control implementation derived from exact identities, not the original private auditor's ZIP.

Run with ordinary Python 3 (standard library only, assertions enabled):

    python3 research/observability-arithmetic-2026-12-08/verify_arithmetic.py

Expected local result: 1000 identities, 945 on support, three injected mutations rejected, two rational grouping controls.

## Scope of the controls

The split into both factors <=Y and both >Y, with the minus sign on the first sector, satisfies I(n,Y)+II(n,Y)=mu(n)(1-2*1_{n<=Y}). Identifying the sum with mu(n) requires n>Y. The regression detects incorrect sign, strict cutoff, and an overlap at Y. It also checks exact rational grouping: 8/91 and 16/182 give contributions 2/91 and -4/182 which cancel; adding a third representation can make the complete frequency nonzero. Fractions use exact arithmetic. Neither example verifies an analytic estimate for all scales.

## Next integration gate

Define the precise hypothesis contract and the certificate for finite identities; distinguish a checked counterexample from an unresolved proof obligation. Compare against conventional exact arithmetic controls. An external test passing does not certify IAMath translation, RC7.9, the first Mellin band, or the Riemann hypothesis. No stable engine changes, no new Zenodo deposit, no license change. [Related centered-window research](https://github.com/sgarcia87/spectral-detection-horizons/tree/99912f3963d4037d6f7bb3fd07a4d90536e9f248/research/zeta-prime-windows-2026-12-08/centered-z).
