# IAMath RC7 — auditoría independiente de observación adaptativa con sesgo compartido

7 de diciembre de 2026. Investigación dirigida por Sergi Garcia Mecinas, asistida por IA. Auditoría nueva de una operación protegida de RC7, no revisión externa, formalización Lean, ni validación con instrumentos. No modifica RC7, GitHub ni Zenodo.

## Identidad de la versión auditada

`IA_m_v0.3.0-rc7-consolidated-preview.zip`, SHA-256 `b3e7f1f1b27024ff524d8d30125471ef407ef84544ae2b76331602c3198aa560`. Verificados 859/859 hashes del manifiesto y los árboles congelados de 789 y 31 archivos con `verify_package.py`. Python 3.13.5. No se ha recuperado el trabajo interrumpido previo; los resultados de esta nota provienen de ejecuciones nuevas.

## Método independiente

El oráculo `oraculo.py` no importa código de IAMath. Formula el problema de colisión en variables de dos mundos (t,s,b_A,b_B), con una quinta variable para la diferencia del objetivo o la primera lectura. Para las demás lecturas exige la intersección de las dos bandas de error. Elimina las variables con Fourier–Motzkin, usando enteros y fracciones exactos. Conserva la marca de desigualdad estricta cuando combina cotas. Proyecta el conjunto de colisiones con diferencia de objetivo estrictamente mayor que la tolerancia sobre la primera lectura. Sus extremos racionales y las componentes abiertas entre extremos permiten comprobar toda la recta de lecturas alcanzables, no solo una malla. Para el óptimo fijo enumera subconjuntos, ordenados por coste, y comprueba las anchuras exactas proyectadas. Para el óptimo adaptativo hasta dos lecturas calcula el mínimo por primera sonda de los costes de las continuaciones válidas en el peor caso. Para el seguimiento proyecta las regiones de un mundo sobre objetivo y sesgo, independientemente.

El banco usa la interfaz pública supervisada `iam.py --serve --mode persistent`, no las funciones internas del productor. Cada caso usa una sesión propia. Los certificados generados se someten a `verify`, se contrastan con el oráculo, se comprueban todas sus celdas y su cobertura (cuando existe política), y se prueban historias físicas dirigidas. Las mutaciones son de pruebas matemáticamente inválidas o de enlaces de integridad; no se contabilizan testigos equivalentes como fallos. El banco aleatorio se genera con semilla fija 701207 sin seleccionar resultados a posteriori.

## Resultados efectivamente ejecutados

| Banco | Casos que pasan |
|---|---:|
| Controles archivados | 6/6 |
| Modelos aleatorios nuevos | 24/24 |
| Casos de calibración sintética nuevos | 8/8 |
| Transformaciones (no independientes) | 12/12 |
| Nuevas instancias de ramificación | 2/2 |
| Total | 52/52 |

0 discrepancias y 0 abstenciones en ese banco; 26 óptimos adaptativos positivos, 3 de coste cero, 23 imposibilidades hasta dos lecturas. 136 celdas de políticas generadas contrastadas contra las regiones de colisión exactas, 162 seguimientos con envolventes de objetivo y sesgo, 378 mutaciones rechazadas. Las 12 transformaciones (inversión de parámetros y orden de familias, cambio de unidades y costes racionales, traslación de cada canal/objetivo) conservan los óptimos esperados. `RESULTADOS.json` conserva modelos, registros generados, tiempos, recuentos, ejecuciones de estrés e invalidez. Los JSON de banco y JSONL contienen los registros originales de ejecución. Los recuentos no deben sumarse como muestras estadísticas independientes.

## Resultado dirigido: familia con separación creciente de costes

Para m>=2, sean m hipótesis k=0,...,m-1 y t∈[0,1] el objetivo. Un sesgo común b∈[-1/4,1/4] es fijo durante las lecturas. Sin residuo adicional, hay una sonda selectora de coste 1 que reporta 4k+b; hay m sondas privadas de coste 2, la j-ésima con lectura b+t si j=k, b en otro caso. Tolerancia cero.

1. La selectora distingue las hipótesis porque sus intervalos no se solapan y determina exactamente el sesgo. Medir a continuación la sonda privada k identifica t. El peor coste es 3.
2. Ningún plan o política de coste estrictamente menor que 3 puede medir ambas modalidades ni dos sondas privadas. La selectora sola deja t libre; una privada sola deja t libre en otra hipótesis. Por tanto, el óptimo adaptativo es 3.
3. Si un plan fijo omite la privada k, en esa hipótesis todas sus lecturas son independientes de t; no identifica el objetivo, aunque incluya la selectora. Debe incluir las m privadas. Como m>=2, con todas ellas se recupera t=max_j y_j-min_j y el coste es 2m. Es el óptimo fijo global.

Los valores m=3 (6 frente a 3) y m=4 (8 frente a 3) se certificaron por RC7 y por el oráculo FME. Para m=7 (14 frente a 3) la demostración anterior da el óptimo, pero RC7 devolvió `abstain`, razón `timeout`, bajo un plazo explícito de 5 s (5.4916 s de tiempo de pared observado). No es una imposibilidad ni se ha probado que no pueda resolverlo con un plazo mayor. El contrato admite ocho sondas, pero no garantiza tiempo de respuesta para todos los modelos dentro del límite. El tamaño de la familia puede crecer matemáticamente; el límite implementado de ocho sondas restringe a m<=7 esta construcción. No se reivindica novedad bibliográfica: el ahorro se debe a poder identificar la hipótesis antes de seleccionar una lectura especializada.

## Controles de interfaz y limitaciones

Tras el caso de estrés se enviaron siete solicitudes inválidas: sesgo negativo, booleano, flotante, tolerancia negativa, coste cero, residuo negativo, estados vacíos. Todas devolvieron `abstain`. Una solicitud posterior válida de coste cero se resolvió y verificó en la misma sesión. El caso de estrés se conserva fuera del recuento 52/52. Los tiempos dependen de la máquina, carga y límites; no constituyen una comparación de velocidad frente a otros solvers. El oráculo es código independiente del motor pero no está formalmente certificado y comparte el contrato matemático. Se trata de un banco sintético, no ciego externo. No se han vuelto a auditar aquí los otros diez operadores protegidos ni las 40 operaciones históricas/experimentales, ni repetido Lean o FLINT/PARI. No afirmar seguridad frente a entradas hostiles, corrección universal, validez física o escalabilidad garantizada.

## Reproducir

Colocar el ZIP original de RC7 al lado (o pasar su ruta absoluta):

```sh
sha256sum -c SHA256SUMS
bash reproducir.sh /ruta/IA_m_v0.3.0-rc7-consolidated-preview.zip /ruta/nueva/auditoria
```

La reproducción usa una extracción temporal, verifica primero el hash exacto y el manifiesto, escribe todos los resultados en el directorio indicado, y conserva los archivos de evidencia incluidos. Por defecto utiliza cuatro procesos para el banco principal. El plazo del reto de estrés es cinco segundos; su resultado puede cambiar según la máquina. Si completa, se comprueban 14 y 3; de otro modo solo se admite abstención. Los tiempos y testigos concretos pueden variar, aunque el resultado matemático de los casos completados debe coincidir. Requisitos Linux/POSIX y Python 3; la ruta aquí probada usa solo biblioteca estándar.
