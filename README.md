# IAM certified reasoning

**Integration v0.2.1 — 6 December 2026**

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

## Exact observation planning (v0.2.1)

[Theory, certificates and reproducible tests](integration/tests/scalable_observation/README.md). Dot's scalable one/two-reading search is now integrated in M1 and extends to larger supports by projective compression and prefix contraction. It returns an exact lexicographic optimum or verified cardinality bounds and a feasible plan if the search is cut off. A second operation appends exact reports, detects contradictions and replans. Tested on 1,600 independently enumerated affine problems, 180 constructed cases of size 3–8, and two 20,000-reading catalogues. All 19 frozen v0.2.0 records remain verifiable. See [test results](integration/tests/scalable_observation/results.json) and [gateway results](integration/tests/scalable_observation/gateway_results.json). The exact affine adaptive lower bound does not cover nonlinear, noisy or faulted observations.

```sh
cd integration
python tests/scalable_observation/test_scalable.py
python tests/scalable_observation/test_gateway.py
python iam.py examples/m01-scalable-plan.json
```

Research hub: [IA_m](https://github.com/sgarcia87/IA_m).
