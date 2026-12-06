# IAM certified reasoning

**Experimental research implementation — initial M12 component, 6 December 2026**

Part of [IA_m](https://github.com/sgarcia87/IA_m), directed by Sergi Garcia Mecinas. This repository owns the implementation and evaluation of mathematical reasoning with explicit premises, independently checked certificates and controlled abstention.

## Available now

The initial executable component is extracted from the private M12 package. It handles two-variable affine congruences and visibility of normalized p-adic coefficients under ordinary derivatives and scaling. It separates controlled-source formalization, external interpretation proposals, caller attestation and arithmetic checking.

Python 3.9+; standard library only. Run with assertions enabled:

    sha256sum -c SHA256SUMS
    python test_core.py
    python engine.py
    python reader.py 'Premisa: 7*x ≡ 3*y (mod 49). Conclusión: x ≡ y (mod 7).'

The last example returns a counterexample and a certificate tied to the source. The hash is not a signature and does not prove semantic equivalence. A free-text proposal requires independent confirmation and remains conditional on that attestation. This is not a general natural-language theorem prover.

## Evaluation and scope

- [Controlled theta audit benchmark](docs/BENCHMARK_THETA.md): 40/40, equal to the exact control; all eight reformulations outside the grammar.
- [M12 formalization study](docs/FORMALIZACION_M12.md): five erroneous translated decisions blocked; no autonomous coverage advantage from the hybrid.
- The migration smoke test checks 1,200 congruences against enumeration, 800 coefficient observations against finite residue images, and source binding, operator mismatch and attestation examples. It is not a blind language benchmark or a replay of every private experiment.

## Roadmap

The M1–M11 packages remain separately archived. Integrate their independent certificate, adaptive planning, robust moment and learning components only after checking interfaces, dependencies, licenses and negative results. See [the IA_m research map](https://github.com/sgarcia87/IA_m/blob/main/docs/RESEARCH_MAP.md). Do not interpret this initial component as an already integrated M1–M12 system.

## Provenance and rights

The engine.py and reader.py files are byte-identical to their source in IA_m_M12_traduccion_certificada_2026-12-06.zip. The small legacy parser file retains the source-role grammar and omits the model client and benchmark runner. test_core.py is a new migration check. Original private archives, raw model predictions, third-party weights and datasets are not redistributed. The two public research notes are copied verbatim from IA_m. See [RIGHTS.md](RIGHTS.md).
