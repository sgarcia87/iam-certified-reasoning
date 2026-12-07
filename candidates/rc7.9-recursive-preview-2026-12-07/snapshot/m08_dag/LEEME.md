# IAMath · M08 DAG — certificados recursivos, 16.384 bits

Dirección de investigación: Sergi Garcia Mecinas. Desarrollo y pruebas asistidos por IA. Candidata experimental RC7.9, no versión estable ni resultado revisado por pares. RC7.8 y todos sus ejecutables y contratos se conservan; GitHub y Zenodo no se modifican. Esta entrada tiene su propio supervisor y no convierte el backend GMP en autoridad de las rutas históricas.

## Ejecutar

Linux/POSIX, Python 3, compilador C++17 y GMP con cabeceras (`libgmp-dev` en Debian/Ubuntu). No se distribuyen binarios. Compilar exclusivamente fuentes locales confiables. Desde el directorio raíz de la candidata, primero verificar la distribución y después construir:

```sh
python -B verify_package.py
bash m08_dag/BUILD.sh
python -B iam_m08_dag.py --list
python -B iam_m08_dag.py m08_dag/examples/large_batch.json --jobs 4 --timeout 120
```

En el subdirectorio `m08_dag`, los mismos comandos de M08 funcionan con `python -B iam_m08_dag.py examples/large_batch.json ...`. `verify_package.py --allow-extra` admite después los binarios locales no distribuidos. El comprobador se ejecuta en un proceso separado del supervisor, y no llama al generador ni a PARI/FLINT. La construcción y la comprobación son responsabilidades distintas.

Códigos: 0 `valid` (todas las afirmaciones demostradas), 1 `invalid` (contrato incumplido o prueba refutada), 3 `inconclusive` (interrupción, backend indisponible, etc.); 2 error de uso. `--list` no se combina con un archivo. El resultado contiene el SHA-256 de los bytes de entrada, hash canónico del lote cuando se pudo analizar, hash de cada afirmación aceptada y del binario local utilizado. El hash identifica contenido; no es una firma ni una prueba matemática.

`--timeout` es un único plazo de pared supervisado desde el exterior para todo el proceso de verificación, incluido arranque, análisis y llamadas nativas. La limpieza y la salida pueden añadir tiempo; no es una garantía de tiempo real. `--jobs 1..4` limita trabajadores nativos simultáneos. El proceso de verificación y sus hijos heredan límites POSIX de memoria de 1 GiB por proceso, CPU, ficheros abiertos y ausencia de core dumps. No es un sandbox de seguridad para un host hostil; no se limita a 1 GiB la suma de todos los procesos. No se ejecutan comandos ni rutas procedentes de un certificado. No hay confianza persistente ni resultado parcial aceptado en un lote inconcluso.

## Formato matemático `iamath-prime-dag-v1`

Objeto JSON con `format`, `nodes`, `claims`. Cada clave de `nodes` es SHA-256 del JSON de su nodo, codificado UTF-8 con claves ordenadas, separadores compactos y sin floats. Los naturales se representan por cadenas decimales canónicas; exponentes son enteros JSON, no booleanos. Límites: 16 MB de entrada, 16.384 bits (cota de intervalo exclusiva también puede ser 2^16384), 4.096 nodos, 128 afirmaciones, 20.000 aristas, 50.000 testigos de intervalo en total, 2.048 factores por nodo. No son límites de complejidad matemática. No se admiten claves duplicadas, referencias desconocidas, nodos no utilizados ni saltos de contrato.

Tipos de nodos:
- `prime2`: `n="2"`, caso terminal.
- `pocklington`: `n`, `factors=[{prime:hash,e:exponente,a:testigo}]`. Factores distintos, estrictamente menores que n; cada `prime` refiere a otra prueba. Se exige F=producto(q^e) divisor de n-1 y F²>n. GMP comprueba a^(n-1)=1 mod n y gcd(a^((n-1)/q)-1,n)=1 por cada factor.
- `elliptic`: `n,q:hash,s,a,x,y`. Se exige (q-1)²>4n. Se reusa la implementación proyectiva de la entrega anterior con las mismas comprobaciones de unidades de Z, ramas excepcionales y orden. El nodo exige que q esté demostrado por otro nodo. No se presupone que n sea primo.
- `gap`: `lo`, `hi` (extremo exclusivo) y `witnesses`, una fila por entero. `divisor`, `MR` (testigo fuerte de Miller–Rabin que prueba compositividad), o `neither` para 0/1; el valor del testigo es una cadena natural. El comprobador no considera que un test MR favorable sea prueba de primalidad.

Afirmaciones:
- `prime`: `{kind:"prime",prime:hash}`.
- `next_prime`: `{kind:"next_prime",prime:hash,start:"...",gap:hash}`; el intervalo debe ser exactamente [start+1,prime).
- `largest_below`: `{kind:"largest_below",prime:hash,bound:"...",gap:hash}`; el intervalo debe ser exactamente [prime+1,bound).
- `no_primes`: `{kind:"no_primes",gap:hash}`. No afirma que los extremos sean primos.

### Por qué funciona la composición

Las aristas entre pruebas de primalidad apuntan a números estrictamente menores; por tanto no pueden formar ciclos. En un nodo Pocklington, para cualquier divisor primo r de n, el orden del testigo módulo r divide n-1 pero no (n-1)/q. Contiene la potencia completa de q que divide n-1, y en particular q^e. Como los q son primos distintos demostrados por las dependencias, F divide r-1. Si F²>n, no puede existir un divisor primo r<=sqrt(n) de un compuesto n. La prueba elíptica conserva la justificación del piloto: discriminante unidad y coordenadas finitas con Z unidad permiten reducir todas las operaciones al cuerpo de cada divisor primo r; sP tiene orden q y por la cota trivial de conteo q<=2r+1, incompatible con un divisor r<=sqrt(n) bajo (q-1)²>4n.

La inducción por valores crecientes prueba todos los nodos una vez comprobadas las obligaciones locales. Es lícito verificar las igualdades aritméticas en paralelo sin esperar a la validez de cada dependencia, porque **no se acepta ninguna afirmación hasta que ha pasado el grafo entero**. No basta que un nodo tenga un hash correcto. La deduplicación es por prueba canónica idéntica (no por entero si hay pruebas distintas).

## Manipular lotes (no equivale a certificar)

Desde `m08_dag/`:

```sh
python -B src/import_bundle.py subset examples/large_batch.json /tmp/prime.json 4 --prime-only
python -B src/import_bundle.py subset examples/large_batch.json /tmp/gap.json 4 --interval-only
python -B iam_m08_dag.py /tmp/prime.json --jobs 4
python -B iam_m08_dag.py /tmp/gap.json --jobs 4
python -B src/import_bundle.py merge /tmp/merged.json /tmp/prime.json /tmp/gap.json
python -B iam_m08_dag.py /tmp/merged.json --jobs 4
```

Índices desde cero. El lote grande contiene, en orden: next-prime 925, 1.001, 1.101 y 1.234 cifras; mayor primo inferior a 2^4096; dos primos de 8.192 bits; primo de 16.384 bits. `subset` conserva solo dependencias alcanzables y devuelve copias independientes. `merge` elimina identidades repetidas de contenido y afirmaciones idénticas. Las operaciones de importación, selección y unión **solo construyen datos**. Para una garantía matemática se necesita ejecutar la verificación posterior. `import-next` admite los registros históricos especificados en `src/import_bundle.py`, respetando sus techos de 3.072 o 4.096 bits; otros registros requieren un adaptador explícito. No reetiqueta registros antiguos.

`extend-pock BUNDLE HASH_DEPENDENCIA PROPUESTA_JSON OUT` añade una nueva afirmación y un nodo de Pocklington de factor único. La propuesta tiene exactamente `n,q,a` como cadenas decimales. Puede generarse con `build/search J_INICIAL < q.txt` (búsqueda acotada en una progresión; no presupone validez del certificado de q; salida es propuesta y estadísticas, no certificado). El resultado de la búsqueda debe reducirse a los campos `n,q,a`, adjuntarse a una prueba de q y verificarse. `results/*_proposal.json` son ejemplos. El generador cribado prueba 30.000 posiciones a partir de J_INICIAL, primos pequeños hasta 100.000 y después filtros de primalidad probable y testigos. No es un generador general de siguiente primo; un fallo de búsqueda no implica inexistencia.

## Nuevo resultado

q=2^4096-2549. p=q(q-287)+1. Nuevo hermano s=q(q-7109)+1 (8.192 bits; J=3554, 351 supervivientes examinados desde J=144, 31,7637 s). Nuevo descendiente r=p(p-609)+1 (16.384 bits; J=304, 29 supervivientes, 17,9284 s). Los tres enlaces usan a=2. Todos se comprobaron por el nuevo DAG/GMP proyectivo y, por separado, con el comprobador afín original para q y potencias modulares exactas de Python para los tres enlaces. Son primos demostrados por construcción, no pruebas de que sean los siguientes a un inicio arbitrario ni máximos de 8.192/16.384 bits. Pocklington, las fórmulas elípticas y los grafos de pruebas son técnicas conocidas; no se afirma novedad matemática.

## Reproducción

Desde `m08_dag/`: `bash REPRODUCIR.sh` ejecuta la construcción local, regeneración del lote desde los archivos originales, controles pequeños y el lote grande, en una copia temporal. Opcional `--benchmark` para los cinco casos compartidos; `--independent` para contraste afín y Python; `--large-controls` para mutaciones grandes y deadline. Los tiempos dependen del entorno. Las pruebas no modifican las evidencias del paquete distribuido. Consultar `REGRESION.md`, `RESULTADOS.json` y `results/`.
