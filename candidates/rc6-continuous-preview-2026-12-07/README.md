# IAMath v0.3.0-rc6-continuous-preview

Research direction: Sergi Garcia Mecinas. AI-assisted research and review.
7 December 2026. **Experimental candidate, not a stable release.** The stable v0.2.5 integration remains on main. Existing rights and licenses are unchanged.

- [Complete exact RC6 archive](IA_m_v0.3.0-rc6-continuous-preview.zip) (4,407,985 bytes; 789 entries, 788 manifest hashes). SHA-256: `9dde4c86baec548e04276b2d4f96806b3adc3e61ef4fe28ed720606794be1a8a`.
- [Original RC6 README](snapshot/README.md), [continuous routes and verifiers](snapshot/continuous/), [examples](snapshot/examples/), [audit results](snapshot/audit/), [independent reference and gateway tests](snapshot/tests/).
- [RC5 observation preview README](snapshot/IA_m_v0.3.0-rc5-observation-preview/README.md), [historical regression](snapshot/IA_m_v0.3.0-rc5-observation-preview/REGRESION.md), and [M09/homometry integration](snapshot/IA_m_v0.3.0-rc5-observation-preview/observation/).
- [Provenance](snapshot/PROVENANCE.json). The exact ZIP contains the full RC5 tree (719 files), including RC4 and RC3, original source archives, certificates, and logs. The 69-file browseable subset is for review only; extract the ZIP for execution. Historical wording in frozen files predates this publication.

## What changed

RC5 extends M09 to exact third-moment bounds with exact or interval-valued first and second moments, including certificates of incompatible premises, and combines moment bounds with finite-alphabet phase observations. RC6 adds two supervised routes:

- `m09/affine_probe_adaptive2`: continuous exact rational affine segment model, separated bounded additive errors, at most two nonrepeated adaptive readings, rational positive costs. Exact policy on real points/open intervals and lower-cost collision witnesses.
- `m09/polytope_probe_fixed`: fixed optimal plans for finite-support distributions, linear rational targets and shared/separated/polyhedral latent errors. Exact primal/dual witnesses; SciPy proposes solutions but is not part of the verifier.
- `follow_continuous.py`: follows an already certified policy on rational reports, without reoptimization.

The adaptive and shared-error models remain separate. No arbitrary-depth continuous adaptation, combined shared-error adaptive solver, instrumental validation, external blind audit, general superiority, or priority claim. Historical M01 legacy verifier vulnerability remains a reason not to expose the unprotected legacy route to untrusted input. Supervision is not a security sandbox.

## Evidence archived in the candidate

Original adaptive bank: 900 projections, 9,786 exact comparisons, 72 certificates and 84 rejected mutations. Independent reference: 80 models including 30 boundary cases, 1,816 posterior comparisons, 64 cheaper first readings and 96 continuations, 471 rejected mutations. Directed fixed/adaptive optima 3/2 and 5/3; these are synthetic examples only. Polytope bank: 41 boundary cases, 900 geometric comparisons, 130 menus and 393 rejected mutations.

RC6 gateway: 10 new verified examples, 36 policy follow-ups; 13 frozen records, 15 regenerated examples, 82 joint cases, 12 phase cases, 51 M09 source cases. The banks overlap. The full 31-operation legacy regression was run in RC5; both new RC6 legacy CLI runs timed out, with 11 examples across eight operations confirmed on the second attempt. Lean, FLINT/PARI generation and the unavailable original adaptive_partial_sources bank were not re-run. See the exact archive for logs and reproduction. Archive integrity CI does not repeat these mathematical experiments.

## Run locally

Extract the complete archive, enter its top-level directory, check `sha256sum -c SHA256SUMS`, then run:

```sh
python -B iam_continuous.py --list
python -B iam_continuous.py examples/affine_weighted.json > /tmp/iam-policy.json
python -B iam_continuous.py examples/affine_weighted.json --verify /tmp/iam-policy.json
python -B iam_continuous.py examples/poly_threshold.json --verify examples/poly_threshold.record.json
bash REPRODUCIR.sh
```

Python 3; SciPy for generating polytope plans. The original source archives and rights notices remain intact. No Zenodo update is part of this candidate publication.

## Publication integrity

The exact archive was reconstructed and checked in [successful run 47862914029](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47862914029). Its published Git blob is `f86addd35dd826757976836dd4cb440b723e3024`. The temporary write-enabled assembly workflow and delta files have been removed from the current branch; they are retained in the staging commit `cd143b3de74aff7850e32cda7b35844966e38e6a`. The ongoing integrity workflow is read-only. This checks bytes and manifests, not mathematical correctness or new regression coverage.
