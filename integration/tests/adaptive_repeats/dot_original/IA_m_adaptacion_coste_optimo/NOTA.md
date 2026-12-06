# IA_m: coste óptimo de observación adaptativa con lecturas de precio desigual

Complemento privado al caso con coste unitario. No reclama prioridad bibliográfica y no modifica GitHub.

## Enunciado

Hay K coordenadas libres en un alfabeto finito. Cambiar una sola coordenada, manteniendo las otras fijas, cambia el objetivo. La lectura i cuesta w_i>0 y puede repetirse. En total, hasta e respuestas individuales pueden ser sustituidas arbitrariamente. La garantía es de peor caso. No se admiten otras sondas, ni se impone que las réplicas sean de una fuente que pueda fallar en bloque.

Ordenando los costes de mayor a menor, sea S=sum_i w_i y T_i=sum_{j>i} w_j. Entonces:

- Coste óptimo fijo: (2e+1)S.
- Coste óptimo adaptativo: (e+1)S+e·max_i(w_i−T_i).

## Demostración

Para el plan fijo, dos estados que difieren solo en i son indistinguibles con hasta e alteraciones por hipótesis si se consulta i como máximo 2e veces: basta dividir las discrepancias en dos bloques de tamaño como máximo e. Para recuperar el objetivo hacen falta 2e+1 lecturas por coordenada; la mayoría alcanza el coste.

Para el plan adaptativo, procesa las coordenadas en orden descendente. Si quedan E posibles alteraciones no identificadas, lee la coordenada actual hasta que un valor se repita E+1 veces. Ese valor es correcto. Cuenta a_i respuestas distintas de ese valor y descuéntalas del presupuesto. El coste real es sum_i w_i(E_i+1+a_i)=(e+1)S+sum_i a_i(w_i−T_i), con E_i=e−sum_{j<i} a_j y sum_i a_i≤e. El máximo w_i−T_i es positivo porque el último término es el último coste. Esto da la cota superior.

Cota inferior, incluso si se intercalan lecturas: fija el historial donde todas las respuestas coinciden con un mismo estado. Cualquier política que termine en ese historial habrá hecho al menos e+1 lecturas por coordenada, pues de otra manera un estado que cambia solo la coordenada insuficientemente medida también encaja. Ordena las coordenadas según el instante en que alcanzan su lectura e+1, en el historial fiel. Elige cualquiera, i. Repite el historial fiel hasta justo antes de ese instante. En las siguientes e lecturas de i responde con un segundo valor; en todas las otras coordenadas conserva las respuestas fieles. Mientras no haya una consulta adicional a i, el historial tiene como máximo e respuestas de cada valor en i y admite los dos estados que solo difieren ahí. Así se necesitan 2e+1 consultas a i en esa rama, e+1 a las coordenadas anteriormente completadas y al menos una a las demás (una coordenada sin consultar puede cambiar libremente). La rama cuesta al menos S+e·sum_{j<i}w_j+2e w_i=(e+1)S+e(w_i−T_i). Para e=0 basta una consulta por coordenada. Cada i da una rama inferior, así que hay que tomar el máximo.

Entre todos los órdenes, el descendente minimiza ese máximo: si se colocan costes contiguos a<b en dicho orden, y la cola posterior cuesta T, los dos términos del máximo son a−b−T y b−T. Intercambiarlos produce b−a−T y a−T, ninguno mayor que b−T, y no cambia los términos de las demás coordenadas.

## Control modular F_19

Las direcciones del ejemplo de la lemniscata son a=10u−v y b=−u. Son independientes y v=−a−10b. Para costes (5,2) y un error de lectura, el mínimo fijo es 21 y el adaptativo 17. La misma política secuencial en orden inverso tiene peor caso 19. Se consideran réplicas sintéticas que pueden equivocarse individualmente, no fallos comunes de calibración.

## Reproducción

    sha256sum -c SHA256SUMS
    python3 verificar.py | cmp - resultados.json

Se cotejan 50 casos ponderados con minimax exacto sobre estados binarios o ternarios. El ejemplo se comprueba enumerando estados y sustituciones de una lectura; el recuento deduplica historiales por estado. No se cubren medidas mixtas fuera del catálogo, valores continuos con errores acotados, costes que dependan del historial ni fallos por fuente.
