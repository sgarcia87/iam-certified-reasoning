# IAMath v0.3.0-rc6-continuous-preview

Investigación dirigida por Sergi Garcia Mecinas, desarrollo y revisión asistidos por IA. 7 de diciembre de 2026. **Candidata experimental local**. No sustituye la versión estable ni es una formalización de todo IAMath. No se modifican GitHub ni Zenodo.

## Integración

La RC5 observation preview completa se conserva en su subdirectorio, byte por byte (719 archivos), incluidos RC4, RC3, M01–M12 y los resultados y arnés de regresión históricos. `iam_continuous.py` hereda sus rutas, versiones de registro y supervisión. No reescribe los módulos congelados ni activa legacy implícitamente.

- `m09/affine_probe_adaptive2`: unión no vacía de segmentos racionales; cada segmento comparte un parámetro real t∈[0,1] entre objetivo y predicciones. Errores aditivos cerrados y separados por sonda. Hasta dos lecturas no repetidas, coste positivo racional aditivo. Cota de coste minimax o imposibilidad dentro de ese horizonte, política por puntos y tramos abiertos exactos, y colisiones para todos los inicios más baratos.
- `m09/polytope_probe_fixed`: distribuciones sobre soporte finito, objetivo lineal racional, bandas previas y error latente descrito por un politopo racional cerrado. Plan fijo óptimo o imposibilidad en el menú, con testigos primales/duales y colisiones de planes maximales más baratos.

Ambas rutas se ejecutan en el supervisor heredado, con procesos productor y verificador distintos y límites de memoria, CPU, mensajes y tiempo. El verificador no importa los productores ni SciPy. La ruta afín solo requiere biblioteca estándar. La politópica usa SciPy/HiGHS para proponer soluciones, pero las garantías dependen de testigos racionales exactos. Un fallo de reconstrucción se devuelve como abstención. No hay promesa de resistencia a entradas hostiles o complejidad polinómica.

**No se ha combinado todavía la adaptación continua con errores latentes compartidos de dimensión arbitraria**: son dos operaciones distintas. Tampoco se adapta más de dos veces, se admiten fases circulares en la nueva ruta afín ni se afirma optimalidad entre políticas más profundas. La ruta conjunta M09+homometría anterior sigue disponible con su propio alfabeto finito. No hay validación instrumental ni reivindicación de prioridad matemática.

## Uso (Linux, Python 3; SciPy para producir planes politópicos)

```sh
sha256sum -c SHA256SUMS
python -B iam_continuous.py --list
python -B iam_continuous.py examples/affine_weighted.json > /tmp/iam-policy.json
python -B iam_continuous.py examples/affine_weighted.json --verify /tmp/iam-policy.json
printf '[[0,"1/3"]]\n' > /tmp/iam-history.json
python -B follow_continuous.py examples/affine_weighted.json /tmp/iam-policy.json /tmp/iam-history.json
python -B iam_continuous.py examples/poly_threshold.json
python -B iam_continuous.py examples/poly_threshold.json --verify examples/poly_threshold.record.json
python -B iam_continuous.py --legacy --list
```

Índices desde 0. En `states`, la primera pareja contiene los extremos del objetivo; cada pareja posterior contiene extremos de la predicción de una sonda, en el mismo orden que `radii` y `costs`. El historial es una lista ordenada de pares `[indice_sonda,lectura]`. Las entradas nuevas admiten enteros JSON o cadenas de fracción como `"1/20"`, no flotantes ni cadenas decimales. Límites afines: 16 segmentos, 8 sondas, 96 caracteres por racional de entrada (o límite correspondiente de bits), 256 por racional de testigo y 20.000 celdas, además de límites del supervisor. Si estos impiden certificar, se abstiene. La ruta fija conserva sus límites originales (128 componentes, 10 sondas, 12 errores latentes y 32 restricciones/bandas por bloque).

El registro externo `certificate_checked` indica que la prueba se verificó, no que la meta sea posible: la ruta afín usa `bound:null` para imposibilidad hasta dos lecturas; la fija usa `status:infeasible` en el certificado interior. `bound:0` prueba que no hace falta medir. `abstain` no es una prueba de imposibilidad. `follow_continuous.py` distingue `awaiting`, `bounded`, `incompatible` y `unattainable`; verifica el registro y después intersecta intervalos de parámetros, sin buscar un óptimo nuevo. El teorema vale para cualquier lectura real; la ejecución CLI recibe lecturas racionales exactas.

## Auditoría reproducida

`audit/replay1.log`: 900 proyecciones y 9.786 contrastes exactos, más casos de acoplamiento y frontera originales. `audit/replay2.log`: certificado archivado verificado, 72 casos (24 coste cero, 32 óptimos positivos, 16 imposibles), 84 mutaciones rechazadas. Ambos manifiestos de origen pasaron y `adaptivo.py` era idéntico en ambos ZIP. El productor usa la geometría del comprobador para construir testigos negativos, pero la comprobación no llama al optimizador ni al productor.

`audit/replaypoly.log`: 41 fronteras, 400+500 contrastes geométricos, 130 menús óptimos/imposibles, 960 subconjuntos, y 393 mutaciones según los bancos reproducidos. El manifiesto del prototipo pasó antes de ejecutar sus pruebas. Los resultados nuevos no se suman como si fueran bancos estadísticamente independientes.

**Nueva referencia independiente** (`tests/audit_affine.py`): formula las colisiones en tres variables (dos parámetros y lectura común), enumera los vértices racionales mediante determinantes de Cramer y calcula cambios críticos de la región adversa. Fijada la lectura, otra rutina de intersecciones bidimensionales comprueba cada continuación. No usa el recorte de polígonos, las funciones de verificación del agente ni la política generada para construir la referencia. Compara los óptimos en 80 modelos (30 casos frontera, 48 aleatorios, 2 dirigidos de coste), incluidos 1.816 contrastes de posterior, 64 primeras sondas más baratas y 96 continuaciones descartadas. Los óptimos son 18 ceros, 35 positivos, 27 imposibilidades. Rechaza 471 alteraciones y comprueba 203 prefijos. La referencia enumera todos los subconjuntos fijos en los dos ejemplos dirigidos: costes fijo/adaptativo 3/2 y 5/3. El productor original solo enumeraba fijos de tamaño ≤2; no se presenta esa salida como óptimo fijo global.

### Casos frontera y certificado

Para una primera lectura y, una continuación j (o parar) fracasa si dos estados admisibles comparten y y, si j existe, también alguna segunda lectura, mientras sus objetivos difieren estrictamente más que τ. En cada pareja de segmentos y signo, el conjunto cerrado relajado en (t,s,y) es un politopo compacto racional; para la desigualdad estricta se descartan politopos sin punto estrictamente factible. En la proyección, un extremo se incluye solo si su fibra contiene un punto estricto. Entre extremos no cambia la existencia de colisiones. Enumerar esos puntos y celdas abiertas no equivale a cuantizar el sensor. Los testigos de coste inferior usan una misma y adversa para todas las continuaciones asequibles de cada primera sonda, pero permiten parejas de estados distintas. Esto cubre cualquier política determinista de hasta dos lecturas dentro del menú; no precisa enumerar políticas. Si el máximo de incertidumbre es igual a τ, es éxito.

### Integración y regresión

`audit/gateway_new.json`: 10 ejemplos verificados por el supervisor, 35 mutaciones rechazadas, 7 entradas inválidas con abstención, 36 seguimientos de política y 3 controles de cancelación/plazo/reutilización. `audit/gateway_old.json`: 13 registros congelados verificados, 15 ejemplos regenerados (13 mismos certificados y 2 ejemplos RC4), 82 casos conjuntos reproducidos contra su referencia, 12 casos de fase y 51 casos fuente M09. Los bancos pueden solaparse.

**Incidencia y límite:** se intentó repetir por CLI el banco de las 31 operaciones históricas. El primer intento agotó el tiempo global sin resumen; el segundo, con registro incremental, confirmó 11 ejemplos (ver `audit/legacy_partial.json`) antes de agotar el tiempo global. No se han repetido todos los demás casos. Se preserva la anterior regresión de 12 módulos y 31 operaciones, con logs y limitaciones (`IA_m_v0.3.0-rc5-observation-preview/REGRESION.md`). No se ha repetido Lean, la generación FLINT/PARI ni el banco de `adaptive_partial_sources` no archivado; no se confunden con la revisión de los dos nuevos prototipos. No se ha reejecutado la totalidad de la regresión extensa de RC5 ni auditado de nuevo el selector gaussiano. La integración usa un wrapper estrictamente tipado y no modifica los productores originales. No se ha ejecutado un banco externo ciego.

## Reproducción

`bash REPRODUCIR.sh` comprueba el manifiesto y repite las pruebas nuevas y la regresión directa a RC5 en una copia temporal; no altera los archivos congelados. `bash REPRODUCIR.sh --legacy` intenta también la regresión CLI histórica con límites por llamada y deja visible cualquier falta de cobertura. `IA_m_v0.3.0-rc5-observation-preview/REPRODUCIR.sh --output /ruta/externa` conserva el arnés anterior para una repetición histórica extensa. `PROVENANCE.json` fija las identidades de fuentes y predecesor; `sources/` incluye los tres ZIP sin modificación.
