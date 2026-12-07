# RC7.4 — Informe de aislamiento y regresión

7 de diciembre de 2026. Ejecuciones reales en copia de trabajo extraída del ZIP RC7.3 verificado. No se altera el ZIP fuente. El cambio está acotado a la interfaz, el despacho histórico y el arnés de prueba. Los productores y verificadores matemáticos permanecen byte por byte como en RC7.3.

## Resultados de esta entrega

| Banco | Resultado | Evidencia |
|---|---|---|
| Aislamiento CLI/NDJSON | 44/44 casos; 3 controles adicionales de no lanzamiento del proceso histórico | `audit_rc74/isolation/cases.json`, `summary.json`, `isolation.log` |
| Migración M01 | 224 afirmaciones en 32 lotes, 45 grupos de controles; contraejemplo histórico rechazado por protección/migración | `audit_rc74/migration/migration_results.json`, `migration.log` |
| Interfaz | 39/39 pruebas CLI; 12 conflictos de opciones; seis mensajes NDJSON; cuatro controles de cancelación/fallo y recuperación | `audit_rc74/interface/cli_results.json`, `interface.log`, `summary.json` |
| Verificación detallada | 11 operaciones: 11 valid, 11 invalid, 11 inconclusive por plazo; cero arranques de productor en la comprobación | `audit_rc74/interface/detailed_operations.json` |
| Selector costes 1,1,5 | fijo 2, adaptativo 2, certificado verificado | `audit_rc74/interface/cost_1_1_5.record.json` |
| Regresión histórica | 36/36 solicitudes, 31 operaciones, 12 módulos, 36 mutaciones rechazadas | `audit_rc74/legacy/legacy_results.json`, `legacy.log` |
| Operaciones experimentales heredadas | 9/9, 9 mutaciones rechazadas | `audit_rc74/research/research_results.json`, `research.log` |

Los 31 resultados históricos incluyen las dos operaciones M01 bloqueadas: se reprodujeron explícitamente como no certificantes (código 4), y se verificaron de nuevo con protección (`protected_rechecked: true`). No se cuentan como 31 rutas protegidas. Los 29 casos disponibles de la interfaz legacy conservan las limitaciones originales. Los bancos pueden solaparse; no se suman como casos independientes.

## Controles de acceso

El contraejemplo F5, 2x=1, que históricamente acepta `lambda_=[2.5]` como prueba de inconsistencia, sigue reproduciéndose en el comando separado, pero su salida externa es `historical_replay_only`, `certified:false` y código 4. La comprobación protegida y migración devuelven 1. El modo `--legacy` devuelve código 2 sin stdout para ambos operadores (incluida lectura por stdin); se comprobó que no se invoca el subproceso. La verificación detallada de `--legacy` devuelve 3 sin comprobar. Se ejercitaron claves duplicadas, escapes de JSON, petición malformada, ausencia de opt-in, intento de usar el reproductor para otra operación, servidor NDJSON e inventarios. Los registros legítimos históricos verifican y migran; ambos nuevos registros protegidos se generan y verifican. Una prueba de sesgo compartido con envolvente original RC7.3 también se acepta sin reetiquetarla.

## Incidencias y alcance

Un primer lote concurrente de pruebas excedió el límite de ejecución del entorno; el banco de migración había terminado y los bancos restantes se repitieron. En una ejecución concurrente posterior, una petición legacy con plazo interno de un segundo se abstuvo, lo que no es prueba de error matemático. Se conserva `audit_rc74/interface_concurrent_timeout.log` y su código de salida. El nuevo arnés separa la admisión exacta del plazo de 1 s de que la consulta termine en ese plazo y comprueba el argumento transmitido sin truncamiento; añade un ensayo con 10 s. En el replay final ambos casos de la operación no afectada terminaron con `verified`. El arnés anterior permanece conservado. La prueba protegida de plazo fraccionario también pasó en la sesión persistente. No se vuelve a ejecutar todo el banco continuo de RC7.3 ni el banco de fuentes parciales recuperado: sus resultados anteriores y el código están intactos. No se ha repetido Lean ni FLINT/PARI. No hay auditoría externa ciega ni validación instrumental. El límite de escalabilidad de siete familias continúa pendiente.

No se afirma que el modo histórico restante esté libre de vulnerabilidades ni que este aislamiento impida ejecutar manualmente archivos archivados. No es un sandbox de seguridad. No se publican cambios.
