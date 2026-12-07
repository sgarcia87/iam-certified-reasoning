# IAMath RC7.9 — Recursive Certificate Preview

Candidata experimental sobre RC7.8. Conserva todos los archivos previos; la raíz SHA256SUMS anterior está en `archive_rc78_root/RC78_SHA256SUMS`. No modifica los contratos de `iam.py`, `iam_m08.py`, `iam_m08_4096.py` ni los archivos históricos. Nueva ruta optativa `iam_m08_dag.py`. Ver [documentación del motor recursivo](m08_dag/LEEME.md) y [regresión](m08_dag/REGRESION.md). GitHub y Zenodo no se modifican.

```sh
python -B verify_rc79.py
bash m08_dag/BUILD.sh
python -B iam_m08_dag.py m08_dag/examples/large_batch.json --jobs 4 --timeout 120
```

Verifica pruebas DAG de primalidad y de intervalos de hasta 16.384 bits. No es una nueva ruta de generación general de siguiente primo. Ejemplo real: primo de 4.933 cifras construido con dos enlaces de Pocklington sobre q=2^4096−2549. No afirma récord mundial ni prioridad. Tras compilar, la verificación de integridad necesita `--allow-extra` para admitir archivos locales compilados.
