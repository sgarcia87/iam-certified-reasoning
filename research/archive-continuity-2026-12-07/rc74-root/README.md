# IAMath v0.3.0 RC7.4 — Isolation Preview

7 de diciembre de 2026. Candidata experimental local. Investigación dirigida por Sergi Garcia Mecinas, desarrollo y revisión asistidos por IA. No se modifica GitHub, Zenodo, la versión estable ni ninguna candidata archivada.

## Cambio de frontera de confianza

RC7.3 revalidaba exactamente registros históricos de `m01/linear` y `m01/linear_batch` y ofrecía una migración explícita. RC7.4 mantiene esos verificadores, modelos y certificados sin cambios, y bloquea también el acceso accidental al verificador histórico que acepta testigos flotantes incorrectos. No se ha corregido ni eliminado el algoritmo congelado; se ha separado de la interfaz activa.

| Ruta | Resultado del contraejemplo histórico |
|---|---|
| `iam.py petición --verify registro` | `false`, código 1 |
| `iam.py petición --verify-detailed registro` | `invalid`, código 1 |
| `iam.py petición --migrate-m01 registro` | `invalid`, código 1, sin certificado |
| `iam.py --legacy petición --verify registro` | bloqueado antes de lanzar RC3, código 2, sin stdout |
| `iam.py --legacy petición` | bloqueado, código 2 |
| `iam.py --legacy petición --verify-detailed registro` | `inconclusive`, código 3, sin lanzar verificador |
| `replay_unsafe_m01.py --acknowledge-unsafe-history ...` | envolvente no certificante, código 4 (aunque el resultado histórico sea `true`) |

La puerta nueva valida una sola vez el JSON de petición y transmite al hijo exactamente los bytes examinados; admite archivo o stdin, rechaza claves duplicadas y evita reabrir el archivo tras decidir si está permitido. La ruta histórica explícita separa la salida en `historical_output`, `historical_exit_code`, `status: historical_replay_only`, `certified: false` y advertencia visible por stderr. Código 4 significa *reproducción no certificante*, no error matemático ni éxito de verificación. Si no puede reproducir, devuelve código 3; falta de opt-in, código 2. Nunca devuelve código 0. No se añade a la API supervisada ni a NDJSON. Extraer manualmente un registro del campo histórico y pasarlo al verificador protegido exige todas las comprobaciones exactas de RC7.3.

La lista `--legacy --list` ya no anuncia las dos operaciones bloqueadas como disponibles; las identifica en `blocked_legacy_operations`. Las otras 29 operaciones estables históricas y nueve experimentales heredadas conservan su ruta anterior. No se certifica que sus verificadores estén libres de defectos. Las 11 rutas protegidas se mantienen.

**Límite:** no es una frontera de seguridad frente a un usuario capaz de ejecutar arbitrariamente archivos Python del paquete. Los archivos históricos están conservados y se pueden ejecutar deliberadamente por su cuenta; no son los puntos de entrada recomendados. No usar ninguna ruta histórica como sustituto de la verificación protegida.

## Uso

```sh
python -B verify_package.py
python -B iam.py --list
python -B iam.py audit_rc73/migration_cli/linear.request.json --verify-detailed audit_rc73/migration_cli/linear.legacy.json
python -B iam.py audit_rc73/migration_cli/linear.request.json --migrate-m01 audit_rc73/migration_cli/linear.legacy.json
# Reproducción del defecto, SIN certificar (código 4 deliberado):
python -B replay_unsafe_m01.py --acknowledge-unsafe-history audit_rc73/migration_cli/forged.request.json --verify audit_rc73/migration_cli/forged.legacy.json
bash REPRODUCIR.sh --quick /tmp/iam74-quick
bash REPRODUCIR.sh --legacy /tmp/iam74-legacy
```

La documentación íntegra de RC7.3, incluidos los resultados matemáticos, selector por presupuesto, recuperación del banco histórico y límites de cada operación, está en `archive_rc73_root/README.md`. Su informe histórico está en `archive_rc73_root/REGRESION.md`. Las pruebas originales se mantienen como evidencia histórica; el arnés actual usa copias adaptadas a la nueva interfaz. Las garantías matemáticas son las de RC7.3, no una prueba nueva de todos los algoritmos. Los nuevos registros de sesgo compartido usan RC7.4 y se admiten los registros originales RC7.3 sin reetiquetarlos.

## Preservación

Se conserva el contenido de los 1.081 archivos originales RC7.3: los siete archivos raíz sustituidos se guardan en `archive_rc73_root/`; el resto queda idéntico. `verify_package.py` contrasta el manifiesto original RC7.3, sus predecesores y el manifiesto nuevo. El ZIP original RC7.3 se mantiene separado e intacto; no se duplica como ZIP dentro del nuevo para evitar duplicar de nuevo el tamaño. No se afirma identidad de un ZIP reconstruido (solo de todos sus archivos). 
