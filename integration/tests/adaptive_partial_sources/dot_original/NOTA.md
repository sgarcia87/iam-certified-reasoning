# IA_m: adaptar las mediciones cuando fallan fuentes completas

Nota de investigación privada. Complemento a los planes fijos de [IA_m v0.2.3](https://github.com/sgarcia87/iam-certified-reasoning/blob/1567ace5e56d000507d70d652e83463e00ec4deb/integration/tests/robust_observation/README.md). No se reclama prioridad bibliográfica.

## Resultado exacto

Hay k coordenadas libres en un alfabeto finito. Cambiar una sola coordenada cambia el objetivo. Existen m≥2f+1 fuentes; cada una ofrece una lectura de cada coordenada. Cada par (fuente, coordenada) se puede consultar una vez. Hasta f fuentes pueden dar alguna o todas sus respuestas incorrectas; no se sabe cuáles. El coste positivo w_i de consultar la coordenada i es el mismo en todas las fuentes.

Ordenados los costes de mayor a menor, S=sum_i w_i y T_i=sum_{j>i} w_j:

- Mejor plan fijo: (2f+1)S.
- Mejor política adaptativa: (f+1)S+f·max_i(w_i−T_i), en el peor caso.

Con costes unitarios: (2f+1)k fijo frente a (f+1)k+f adaptativo. Con dos coordenadas, tres fuentes y un fallo completo: seis lecturas fijas frente a cinco adaptativas.

## Por qué funciona

**Fijo.** Si una coordenada se consulta en como máximo 2f fuentes, elige dos estados que difieren solo en ella y divide esas fuentes en dos conjuntos de tamaño como máximo f. Cada estado puede explicar el mismo reporte corrompiendo las fuentes de uno de los dos conjuntos. Hacen falta 2f+1 fuentes distintas para cada coordenada. Una mayoría por coordenada alcanza esa cota.

**Adaptativo, cota superior.** Empieza por la coordenada más cara. Con E fuentes aún potencialmente defectuosas, consulta fuentes distintas que no se hayan descartado, hasta que E+1 coincidan en un valor. Al menos una de esas fuentes es fiable, por tanto el valor queda determinado. Toda fuente que haya discrepado de él está demostrada defectuosa: retírala de futuras consultas y descuéntala del presupuesto. Si retiras a_i fuentes aquí, has usado E_i+1+a_i lecturas. Después de haber eliminado a fuentes, quedan al menos 2f+1−a≥2(f−a)+1, así que siempre se puede completar la comparación. El coste acumulado es (f+1)S+sum_i a_i(w_i−T_i), y sum_i a_i≤f.

**Adaptativo, cota inferior.** Los reportes con hasta f errores individuales son un subconjunto de los reportes admisibles: cada respuesta incorrecta pertenece a una fuente, de modo que como máximo f fuentes quedan comprometidas. Para el submodelo individual, toma el camino completamente fiel de una política cualquiera; cada coordenada debe llegar a f+1 lecturas. Ordénalas por el momento en que alcanzan esa cuota. Elige la coordenada i, sigue el camino fiel hasta justo antes de su lectura f+1 y da el valor alternativo en las siguientes f consultas de esa coordenada. Hasta pedirle otra lectura, los dos estados que solo difieren en i pueden explicar el historial usando a lo sumo f alteraciones cada uno. Las otras coordenadas deben haberse leído al menos una vez, y las completadas antes de i ya se leyeron f+1 veces. Así, esa rama cuesta al menos (f+1)S+f(w_i−T_i). Toma el máximo en i. El orden descendente minimiza el máximo: para un par contiguo a<b seguido de un sufijo de coste T, el máximo de sus dos términos es b−T; tras intercambiarlos resulta max(b−a−T,a−T)≤b−T, sin alterar los demás términos. El caso f=0 exige una lectura por coordenada.

El paso crucial es que se consume presupuesto al identificar una **fuente**, no al contar cuántas lecturas suyas parecieron erróneas. Repetir varias veces dentro de una misma fuente no equivale al esquema anterior.

## Ejemplo F_19 (sintético)

En cada una de tres fuentes están a=10u−v y b=−u. Se quiere v=−a−10b. Si una fuente responde (8,3) y las otras dos (9,17), al consultar primero a aparecen 8,9,9. La fuente que dio 8 queda descartada en ambas coordenadas y basta un 17 fiable para b; se recupera v=11. En esa rama se hacen cuatro lecturas. El peor caso exige cinco; para costes (5,2), el peor coste adaptativo es 17 y el fijo 21.

## Alcance y controles

El grafo fuente–medición debe ser completo en este resultado. No ocurre necesariamente con fuentes que miden distintas combinaciones, con precios distintos por fuente ni con una causa común que pueda afectar a más de f fuentes. Tampoco se estudia el ruido continuo. Aplicar esta estrategia fuera de sus hipótesis puede producir conclusiones injustificadas.

Se usa minimax sobre estados y fuentes compatibles por historial en 16 configuraciones binarias o ternarias, con 0–2 fuentes defectuosas. El control modular recorre todos los estados (u,v) y todos los vectores alterados de cualquiera de sus tres fuentes, incluyendo el caso limpio. No se ha modificado GitHub.

    sha256sum -c SHA256SUMS
    python3 verificar.py | cmp - resultados.json
