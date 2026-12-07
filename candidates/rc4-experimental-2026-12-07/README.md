# IAMath v0.3.0-rc4-experimental (research candidate)

7 December 2026. Research direction: Sergi Garcia Mecinas. AI-assisted research and checks. This is not a stable release. The v0.2.5 stable integration remains on main.
The frozen rc3 is preserved byte for byte inside the full rc4 archive.

- `IA_m_v0.3.0-rc4-experimental.zip`: exact 487-entry candidate,
  SHA-256 `70ee26485523ae3787218621aca5a4685f531dfac7bd364f1c0494aa6641b664`.
  It contains all 426 original rc3 files unchanged, including prior formal
  sources, generators, compact observation certificates and audit evidence.
- [Original README](snapshot/README.md), [experimental sources](snapshot/experimental/),
  [validation summary](snapshot/validation/summary.json), [test scripts](snapshot/tests_rc4/).
  The browseable subset is for review; extract the exact ZIP for execution and
  complete manifests, test data and records. Historic wording in original
  READMEs predates this publication.
- [Observability Lean proof](https://github.com/sgarcia87/iam-certified-reasoning/tree/107757afef7f51e2b1e03cee29f39bb1d07cf027/formal/lean)
  and [hybrid M8 Lean proof](https://github.com/sgarcia87/iam-certified-reasoning/tree/7c0498f59351b0f144e500e03324b289ecf5eab2/formal/m8)
  have prior successful CI runs. The 601-digit gateway test passed in rc3 with
  a newly generated certificate in a clean environment; earlier abstentions
  are retained in the audit. The new rc4 protections are not formally proved.

Scope: protected M01 linear/batch and M09 bounds_exact over probability
distributions. M01 legacy float witness vulnerability is a real defect;
do not expose the legacy verifier to untrusted M01 records. The new supervisor
and independent checks protect only the specified operations. M09 preserves
precision declarations, original premises and invertible maps; exact fallback
is bounded. Experimental routing, not a universal optimal threshold.
Internal integration results: 144 historical executions (36 distinct batches),
319 certified prior M09 requests and 16 expected abstentions (repetitions
of one request), 96 new mixed requests, 1,245 rejected record mutations and
20 targeted controls. No accepted incorrect record in these tests. This is
not external blind evaluation or a security sandbox.

Prior benchmarks: M8 is slower than PARI with equivalent interval witnesses;
the value is portable checking and a formal Lean verifier, not faster prime
search. The algebra worker avoids startup overhead, not a new arithmetic
algorithm. No claim of superiority or production readiness.

## Archive integrity

[RC3 frozen archive](IA_m_v0.3.0-rc3.zip) (426 files, SHA-256 `b9c55f6b2943a95335fb87bf0fdd1782045d005d60dd4fc4b37e13a47aaffc1f`) and [RC4 experimental archive](IA_m_v0.3.0-rc4-experimental.zip) (487 files). Both were reconstructed without changes and verified in [run 47836551287](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47836551287). The browseable subset is not a standalone distribution. The frozen original manifests are retained inside the archives. The assembly workflow with temporary write permission has been removed. The read-only integrity workflow checks archive hashes, manifests, the unchanged RC3 tree and the browseable source subset; it does not rerun the mathematical experiments.
