# IAMath · v0.3.0-rc5-observation-preview

Candidata local de investigación, 7 diciembre 2026. Dirección: Sergi Garcia Mecinas. Desarrollo asistido por IA. **No es una versión estable ni una nueva reivindicación matemática.** Conserva íntegramente los 516 archivos de la RC5 M09 Preview anterior, que contiene RC4 y RC3 congeladas. No se modifica GitHub ni Zenodo.

## Empezar aquí

Linux/POSIX y Python 3.13.5 utilizados; NumPy 2.3.5, SciPy 1.17.0, SymPy 1.14.0 y Node.js 22.16.0 para pruebas históricas. Las nuevas operaciones utilizan solo biblioteca estándar. Entorno local de confianza; no es una frontera de seguridad de producción. No ejecutar con `-O`.

```sh
sha256sum -c SHA256SUMS
python iam_observation.py --list
python iam_observation.py examples/joint_adaptive.json > /tmp/record.json
python iam_observation.py examples/joint_adaptive.json --verify /tmp/record.json
printf '[]\n' > /tmp/history.json
python follow_policy.py examples/joint_adaptive.json /tmp/record.json /tmp/history.json
printf '[[0,1,0]]\n' > /tmp/history.json
python follow_policy.py examples/joint_adaptive.json /tmp/record.json /tmp/history.json
```

La acción usa `[índice de sonda desde 0, nivel desde 1, índice de intervalo desde 0]`. Las sondas de fase aparecen antes que las de momentos; los nombres están en el menú. `follow_policy.py` verifica primero el registro completo, luego sigue la política certificada, sin generar otro plan. En una frontera compartida se admiten los dos informes. No equivale a actualizar una distribución de probabilidad a posteriori.

El nuevo punto de entrada conserva las operaciones protegidas de RC4 (`m01/linear`, `m01/linear_batch`, `m09/bounds_exact`) y RC5 M09 (`third_moment_exact`, `third_moment_bands`) con los mismos registros. Añade:

| Operación | Garantía |
|---|---|
| `m07/phase_probe_fixed` | Selector angular original, plan de coste mínimo bajo error determinista cerrado, fase continua. |
| `m07/phase_probe_adaptive` | Selector angular original, estrategia minimax en alfabeto finito. |
| `m09/moment_probe_plan` | Cotas exactas y planes fijo/adaptativo de mínimo coste para una anchura objetivo del tercer momento; admite sondas de fase y de primer/segundo momento, con montajes compartidos. |

Modo supervisado `--serve --mode persistent`: NDJSON como en RC4/RC5; productor y comprobador en procesos separados. `--legacy` es una opción explícita **one-shot** que invoca RC3 original: `python iam_observation.py --legacy --list`. No hay retorno silencioso al verificador antiguo. Los registros históricos mantienen las etiquetas `verified` / `research_replayed`; reproducirlos no corrige sus limitaciones, incluido el contraejemplo conocido de M01 con testigos flotantes. La nueva ruta no hereda esa operación sin protección.

## Modelo conjunto y demostración

Catálogo finito de hipótesis h. En cada hipótesis, una distribución tiene soporte racional finito X_h, masa no negativa, suma uno y bandas rectangulares cerradas para E[X] y E[X²]. Las fases auxiliares cumplen el modelo angular original (incidencias de grafo, deriva en bosque, centros y radios enteros en ticks, fase física continua). **Hipótesis adicional explícita:** condicionado a h, todas las combinaciones de distribución compatible y fase compatible están permitidas; no se ha inferido una ley física que acople sus parámetros. Los errores pueden ser adversarios, con cada lectura dentro de su cota declarada, sin correlaciones adicionales. No se supone independencia probabilística ni se calculan probabilidades posteriores. Las sondas no modifican el estado ni el modelo de deriva. Una sonda se omite o usa a un único nivel. Los montajes se pagan una vez.

Una lectura de momento j=1,2 comunica un intervalo cerrado [a,b] que contiene el valor medido; si el error absoluto es <=r, restringe el momento verdadero a [a-r,b+r]. Las bandas de todas las lecturas se intersectan. El menú de intervalos se exige que cubra toda la banda inicial declarada expandida por r (condición conservadora, aun si partes no son físicamente alcanzables). La lectura de fase comunica un arco del alfabeto finito original. El teorema de factibilidad por diferencias enteras del selector permite representar exactamente las historias de fase mediante testigos en ticks enteros; no se discretizan las distribuciones ni se supone que las fases físicas sean enteras. Esta reducción vale para las incidencias y el alfabeto admitidos, no para filas generales.

Sea H(s) el conjunto de hipótesis que sobreviven a la fase y a las bandas de una historia s. M09 entrega para cada una cotas exactas l_h,u_h del tercer momento; usa una distribución primal y polinomio cuadrático dual para cada extremo, o un separador para incompatibilidad. El conjunto de valores compatible puede no ser un intervalo; se certifica su **envolvente mínima y máxima** L(s)=min_h l_h, U(s)=max_h u_h. Los extremos son realizables por algún mundo porque el modelo es el producto condicionado anterior. Si H(s) es vacío, las premisas o informes son incompatibles. No es una identificación por vacuidad. Objetivo de parada: U(s)-L(s)<=delta. No se necesita identificar h.

Sea A(s) el menú aún disponible. Para estado compatible que no ha alcanzado la precisión, el valor adaptativo satisface

    V(s)=min_{a in A(s)} [c(a,s)+max_{b compatible} V(s+a+b)].

V=0 al alcanzar delta, infinito si no hay estrategia. Cada acción consume una sonda; por inducción en el número de sondas restantes, la recurrencia es exacta: el adversario elige una rama compatible, y la política debe cubrirlas todas. Las ramas incompatibles no son alternativas del adversario. Un prefijo que alcance delta permite terminar; las restricciones futuras solo estrechan la envolvente. No se promete optimalidad con lectura continua de precisión arbitraria, observaciones fuera del menú, error gaussiano o realimentación física.

El productor genera un DAG de estados y un banco de certificados de momentos deduplicados. El comprobador reconstruye estados, costes y todas las transiciones (incluidas las ramas incompatibles), verifica los certificados exactos de M09 y comprueba la recurrencia y la acción elegida, sin llamar al productor ni a su búsqueda de extremos. La comprobación de la recurrencia inspecciona el DAG completo, no es una prueba de coste de verificación sublineal. Para el plan fijo, se verifica que **todas** las ramas del plan elegido alcanzan la anchura, y que cada plan estrictamente más barato tiene un historial compatible que no la alcanza. Para imposibilidad fija, se exige un testigo para cada plan. El coste fijo se paga completo por adelantado. Como las restricciones y los montajes son estáticos, el conjunto de historias de un plan fijo no depende del orden de ejecución. La comparación fija/adaptativa de M09 usa el mismo alfabeto agrupado de fase. El selector M07 fijo original permite fase continua y puede costar menos que una lectura agrupada; no confundir ambas tareas.

El comprobador de M07 utiliza los comprobadores originales: refutaciones por ciclos negativos y colisiones para plan fijo; árbol superior e inferior para adaptativo. Se eliminan los contadores diagnósticos `states` y `examined` del formato certificado del adaptador, y se exige esquema estricto. Las pruebas de modelo y las referencias independientes no constituyen una formalización Lean del código.

## Ejemplo que requiere ambas modalidades

`examples/joint_adaptive.json`:

- A: soporte {0,2}, media en [0,1], segundo momento en [0,2]. E[X³]=4 E[X]=2 E[X²], intervalo inicial [0,4].
- B: soporte {-1,1}, media en [0,1], segundo momento =1. E[X³]=E[X], intervalo inicial [0,1].
- Sonda de fase separa A/B; sonda de media devuelve una banda de anchura 1/2; sonda de segundo momento, una de anchura 1/4. Coste 1 cada una, error 0 en este ejemplo; tolerancia de tercer momento 1/2.

La fase permite elegir después medir E[X²] si A, E[X] si B. En ambos casos la anchura final es <=1/2. Coste adaptativo 2, fijo 3. Una colisión muestra que sin la fase las otras dos no bastan: con media 1/2 y segundo momento 1 ambos modelos son posibles, pero sus terceros momentos son 2 y 1/2. Sin la medición de segundo momento, en A hay una banda de media de anchura 1/2 que deja anchura 2 en el tercero; sin la de media, B conserva anchura 1. Estas tres obstrucciones prueban el límite inferior fijo. No hay una única sonda que baste, como también certifica el DAG. Con montaje común de coste 3, los óptimos son 5 y 6. El control `property_not_identity` acota exactamente la propiedad de cuatro hipótesis con una sola lectura sin distinguirlas todas.

## Límites deliberados y semántica

Ruta conjunta: hasta 16 hipótesis, 128 nodos de soporte distintos por hipótesis, ocho sondas totales, cuatro niveles por sonda, 24 intervalos por lectura, 10.000 mundos de fase antes de filtrar, 2.400 estados de DAG, 1.200 subproblemas de momentos y 4.096 planes fijos. Entrada racional exacta, coste entero positivo (montaje no negativo), no floats/bool. La ruta anterior de M09 sigue admitiendo 4.096 nodos para una consulta de momentos aislada: no se ha reducido su límite. El certificado conjunto debe caber en el límite de transporte de RC4 (solicitud más certificado <2 MB), y el supervisor impone CPU, memoria y tiempo. Exceder un presupuesto produce `abstain`, nunca una imposibilidad probada. `certificate_checked` describe el certificado, que puede declarar `optimal`, `infeasible` (menú insuficiente) o `incompatible` (premisas sin mundo). Estos estados no son equivalentes.

No se admite soporte continuo, momento observado de orden arbitrario, incertidumbre en coeficientes o soportes, deriva cíclica, cambios de aparato dependientes de acción, errores probabilísticos ni fallos comunes no declarados. La extensión gaussiana de confianza global del repositorio de homometría es una investigación separada: no se ha incorporado ni se ha atribuido a este certificado. No hay validación instrumental real ni evaluación ciega externa.

## Procedencia, auditoría y reproducción

`IA_m_v0.3.0-rc5-m09-preview/` conserva intacta la anterior candidata. `sources/Homometria_selector_sondas.zip` se recuperó del archivo de transferencia original; la carpeta extraída conserva su manifiesto. Los seis archivos ejecutables principales `selector.py`, `adaptive.py`, `test_selector.py`, `cli.py`, `reproducir_cli.py`, `catalog_scan.py` coinciden por SHA de blob con el commit 2af105b05a28f897105b031eaa35df4bb1ad79e8 de `sgarcia87/modular-homometry`. El LEEME y manifiesto de esta copia local son de una instantánea documental anterior, no idénticos a los blobs del commit citado; no se atribuye identidad byte a byte a todo el árbol remoto. Ver `PROVENANCE.json`. Las dos versiones conservadas se verifican por sus manifiestos.

`tests/joint_results.json`: 10 controles dirigidos y 72 aleatorios contrastados con oráculo por enumeración exacta de vértices LP y una referencia de historia (no usa los estados del productor); 186 alteraciones rechazadas, 5 entradas inválidas abstienen, 12 instancias originales M07 generadas y verificadas desde nuevo gateway. Los 72 incluyen 14 óptimos, 42 menús insuficientes y 16 premisas incompatibles. `tests/policy_results.json`: 20 trayectorias válidas y 25 prefijos, un informe incompatible, cinco historiales/registros inválidos rechazados. El oráculo usa la geometría discreta de fase de la referencia original y los vértices de la prueba de M09 anterior; es independiente del nuevo algoritmo de planificación, no de las hipótesis matemáticas. Banco sintético, no experimento externo.

`replay_logs/` contiene resultados, registros y códigos de salida de la regresión histórica y protegida ejecutada en esta entrega. `REGRESION.md` y `tests/regression_summary.json` indican qué se repitió y qué no. Las suites pueden solaparse. Se corrigió una incidencia del arnés de prueba: `core/test_integration.py` regenera examples.json a v0.2.5, lo que contaminó una copia de ensayo que otro test esperaba v0.2.0. El test de escalabilidad se repitió desde el archivo congelado y pasó; se conserva el log del primer fallo. Los originales no se modificaron.

Para reproducir en un entorno con dependencias instaladas (incluido Node para M11):

```sh
python -m pip install -r IA_m_v0.3.0-rc5-m09-preview/IA_m_v0.3.0-rc4-experimental/IA_m_v0.3.0-rc3/core/requirements.txt
bash REPRODUCIR.sh --quick --output /tmp/iamath-quick-new
bash REPRODUCIR.sh --jobs 3 --output /tmp/iamath-full-new
```

Las pruebas se ejecutan en copias temporales; no regenerar los archivos de evidencia dentro de la candidata. Los tiempos pueden variar. El modo completo incluye los bancos históricos, los test del núcleo, el selector original, RC4 y RC5 bajo la nueva ruta, y los tests nuevos. No ejecuta Lean local ni generación opcional FLINT/PARI; en esta máquina no estaban instalados. Los certificados híbridos históricos sí se revalidaron en Python, incluido el de 601 cifras. El registro no afirma que el nuevo código esté formalizado en Lean ni que el motor sea superior en general a otras bibliotecas.

La cobertura funcional incluye las 31 operaciones de los 12 módulos históricos (36 solicitudes), pero no el banco específico original de `adaptive_partial_sources` v0.2.5, ausente de este núcleo congelado. Se ejercitaron cinco ejemplos adicionales v0.2.5. Los comandos individuales se ejecutaron y registraron; el arnés de reproducción agregado nuevo no se ha ejecutado completo de principio a fin.
