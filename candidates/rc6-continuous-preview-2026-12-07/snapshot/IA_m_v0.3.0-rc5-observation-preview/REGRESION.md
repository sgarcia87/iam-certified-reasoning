# Regresión y auditoría ejecutadas — RC5 Observation Preview

**Cobertura funcional de los doce módulos y las 31 operaciones históricas.** No significa haber vuelto a ejecutar todos los experimentos de todos los repositorios del proyecto. Los bancos se solapan y no se suman como casos independientes.

| Banco | Resultado del replay | Evidencia |
|---|---|---|
| Interfaz histórica explícita | 36 solicitudes, 31 operaciones, 12 módulos; 36 alteraciones rechazadas | `tests/legacy_gateway_results.json`, `replay_logs/legacy_gateway.log` |
| Núcleo M01–M12 | 19 ejemplos; 38 mutaciones; 32 decisiones cruzadas en 8 tablas | `legacy_core.log` |
| Registros congelados | 19 registros y 5 adicionales v0.2.5 | `legacy_*.log` |
| Escalabilidad | 1.600 enumeraciones, 180 construcciones, 2 catálogos de 20.000 sondas, 1.601 mutaciones | `scalable.log`, `scalable_gateway.log` |
| Observación robusta | 1.000 planes, 3.000 informes, 4.002 mutaciones; revisión de supervivientes | `robust*.log` |
| Repeticiones adaptativas | 60 comparaciones minimax, 6.410 informes, 39.026 prefijos, 300 problemas afines | `adaptive_*.log` |
| Primalidad recursiva | 24 cadenas, verificación online y offline, siguientes primos y controles negativos | `recursive_*.log` |
| Comparativa y gateway | Reejecución del banco SymPy y 4 peticiones verificadas | `sympy_benchmark.json`, `sympy_gateway.log` |
| RC2 | 20 casos finitos; 49 historias reales; óptimo continuo, radio insuficiente, theta y entradas inválidas | `rc2_proofs.log`, `candidate_*.log` |
| RC3 | 24 catálogos finitos, 2.000 trayectorias simuladas, 64 siguientes primos pequeños, 10 importaciones de certificados híbridos (incluido 601 cifras) | `rc3_*.log` |
| RC4 M01 | 144 recorridos históricos coincidentes | `history_*.jsonl`, `historical_check.log` |
| RC4 M09 | 335 casos; 319 certificados, 16 abstenciones esperadas | `bank_*.jsonl` |
| RC4 mixto y ataques | 96 casos, 1.245 mutaciones rechazadas, 20 controles adicionales | `mixed*.jsonl`, `attacks.jsonl` |
| RC5 M09 previo | 448 bandas, 84 problemas repetidos exactos, 105 incompatibilidades, 4.638 mutaciones, 51 casos fuente; soportes hasta 4.096 | `m09_special.log`, `m09_scale.log` |
| Selector original | 1.200 restricciones circulares, 100 pares físicos, 60 catálogos fijos, 24 adaptativos, 200 presupuestos, 12 CLI | `selector_test.log`, `selector_cli.log`, `selector_catalog.log` |
| Nueva ruta conjunta | 10 dirigidos + 72 aleatorios contrastados con oráculo; 186 mutaciones, 5 entradas inválidas, 12 casos de fase por gateway | `tests/joint_results.json`, `joint.log` |
| Seguimiento de política | 20 trayectorias, 25 prefijos, 1 informe incompatible, 5 rechazos de historias/registros inválidos | `tests/policy_results.json`, `policy.log` |

Los nombres de logs en la tabla son relativos a `replay_logs/`. `tests/regression_summary.json` registra los códigos de salida finales. El arnés de reproducción global se entrega para facilitar repetir los comandos; se ejecutaron los comandos individuales, no el nuevo arnés completo de principio a fin.

## Incidencias y alcance

El test de integración del núcleo regenera `examples.json` a una versión diferente de la esperada por el test de escalabilidad. La primera ejecución sobre la copia contaminada falló; se conserva `scalable_gateway_contaminated.log`. Se repitió desde el archivo congelado y pasó, sin alterar los originales. El nombre de una instancia adaptativa en el arnés nuevo se corrigió (`_adaptativo`, no `_adaptive`), y se repitió el banco conjunto. Una primera ejecución de seguimiento agotó el timeout del comando bajo carga concurrente; su repetición pasó.

No se ha recuperado el banco específico original de `adaptive_partial_sources` v0.2.5 que no acompaña al núcleo histórico empaquetado. Sus operaciones sí se han ejercitado, incluidos cinco ejemplos adicionales v0.2.5, pero no se reivindica repetir el banco completo original. No se repitieron Lean ni la generación opcional FLINT/PARI (no instalados), ni la extensión gaussiana del selector. El replay de certificados híbridos Python no es una nueva verificación formal Lean. El modo `--legacy` sigue siendo explícito y no corrige todas las debilidades de verificadores históricos. Los modelos conjuntos son sintéticos y condicionales a las premisas; faltan auditoría externa y calibración instrumental.
