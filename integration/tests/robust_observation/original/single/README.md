# IA_m experimental: identificar el objetivo aunque alguna lectura sea falsa

Complemento privado y reproducible para el planificador exacto incorporado en [v0.2.1](https://github.com/sgarcia87/iam-certified-reasoning/commit/22bc806972d387548ba0d95b33424ae70cb2c050). No altera el repositorio. Usa Python estándar.

## Modelo y criterio

Trabajamos sobre F_p. Las restricciones A x = b son fiables y consistentes. El objetivo es c·x. Hasta t valores de un plan fijo R_S x pueden haberse sustituido por valores arbitrarios, sin conocer su posición. Es un presupuesto por lectura, no por fuente compartida; no son intervalos de ruido analógico. El prototipo cubre 0, 1 o 2 sustituciones y un catálogo de hasta 12 lecturas.

Un plan identifica siempre el objetivo si y solo si, al borrar cualquier conjunto de min(2t, |S|) lecturas, c queda en el espacio generado por las filas supervivientes y A.

Prueba: dos estados x,x' con objetivos distintos tienen historiales que un mismo vector observado puede explicar si y solo si sus vectores de lecturas difieren en como máximo 2t posiciones. La ida es la desigualdad triangular de Hamming; para la vuelta, repartimos las discrepancias en dos bloques de tamaño como máximo t. Si coinciden fuera de un conjunto borrado, h=x'−x satisface Ah=0 y R_superviviente h=0. Que también deba satisfacer c·h=0 equivale al criterio de espacio fila. Es el criterio clásico de distancia de Hamming aplicado a separar valores del objetivo, no una nueva teoría de códigos.

Para un plan encontrado, se devuelve una combinación de filas por cada borrado. Si ni todo el catálogo basta, devuelve dos estados compatibles con la base y objetivos distintos que permiten un mismo reporte. La cardinalidad y el coste mínimos se obtienen por enumeración de subconjuntos, en ese orden; las combinaciones garantizan la suficiencia del plan, no son una prueba corta de optimalidad. La ruta de referencia independiente enumera estados y distancia, en lugar de eliminar filas.

Ante una lectura recibida, se prueban todos los conjuntos de min(t, |S|) posiciones posiblemente erróneas. Si todas las ramas factibles dan el mismo valor, se identifica. Si no queda ninguna, se declara incompatibilidad. Si quedan valores diferentes, se presentan dos estados compatibles. Si el catálogo es más grande o se desconoce el presupuesto de fallos, el resultado no lo cubre. No se afirma que la adaptación no pueda ayudar.

**No se debe eliminar una lectura proporcional sin mirar el modelo de fallos.** Con datos exactos, dos filas paralelas aportan la misma dirección. Si los errores cuentan por lectura, tres réplicas de una misma fila permiten corregir una sustitución; reducirlas a una sola destruye esa garantía. Si las tres provienen de una fuente que falla en bloque, ese argumento no protege.

## Ejemplo modular de la lemniscata

Sobre F_19, el modelo local tiene dos parámetros u,v. En el caso exacto, las lecturas conocidas de grados 13 y 9 son 10u−v y −u. Se añaden al catálogo dos sondas lineales abstractas u+v y u+2v. No se afirma que sean coeficientes o mediciones físicas disponibles. Las cuatro direcciones son distintas y ninguna mide directamente v: tres lecturas no garantizan la identificación con un error, y cuatro sí. Por ejemplo, del reporte [9,17,14,5], con una lectura errónea, se recupera v=11. Con tres, [8,0,0] es compatible tanto con (0,0) como con (18,1).

## Reproducción

    sha256sum -c SHA256SUMS
    python3 prueba.py | cmp - resultados.json

Se contrasta con enumeración de estados en 800 planes y 2.400 historiales pequeños, con 0, 1 o 2 sustituciones. Para el ejemplo sobre F_19 se prueban todas las 25.992 combinaciones de estado, posición errónea y cambio de valor. No se prueba ruido continuo, fallo de fuente completa, optimalidad adaptativa, ni superioridad sobre otros solucionadores. Este prototipo no integra el nuevo método en la interfaz publicada.
