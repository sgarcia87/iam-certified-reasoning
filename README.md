# IAM certified reasoning

**Integration v0.2.0 — 6 December 2026**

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

Research hub: [IA_m](https://github.com/sgarcia87/IA_m).
