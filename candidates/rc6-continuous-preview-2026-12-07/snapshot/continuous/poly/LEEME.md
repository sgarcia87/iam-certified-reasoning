# IAMath — extensión de lectura continua con errores politópicos

**Prototipo separado, 7 de diciembre de 2026.** Investigación dirigida por Sergi Garcia Mecinas, desarrollo y revisión asistidos por IA. No modifica RC5 Observation Preview, GitHub ni Zenodo. No se afirma novedad matemática ni validación instrumental.

## Auditoría de la entrega original

Se conserva `original_IAMath_selector_continuo.zip` byte por byte. Se verificaron sus seis hashes y se reprodujeron `prueba.py` (500 comparaciones exactas, 500 alteraciones rechazadas) y `contraste_rc5.py` (coste 2 con intervalos declarados, coste 1 con lectura exacta). Los 719 archivos de la extracción RC5 utilizada coincidieron byte por byte con el ZIP de RC5.

El resultado del prototipo es correcto en el modelo declarado. `minimum` devuelve una tupla (coste, plan, anchura), sin conservar los testigos de optimalidad. `widths` admite bandas previas, pero `minimum` usa un prior sin bandas. `check` verifica exactamente si recibe `Fraction`, como hace su productor; no impone ese tipo en una llamada externa. Contraejemplo de interfaz, no fallo de las 500 pruebas: `P=widths([],[],[],[0,0],[])`, `x=[1.0,1e-17,1.0,0.0]`, `y=[0]*len(P[1])`: `check(P,x,y)` devuelve True por redondeo, aunque la primera distribución no suma exactamente 1. Convertir esos floats a sus valores racionales binarios exactos hace que el comprobador rechace. El nuevo contrato rechaza los floats y no expone ese comprobador como frontera de confianza.

## Modelo ampliado

Sea p una distribución sobre n posiciones, p_i>=0, suma 1, con bandas lineales previas. Sea z un vector de errores latentes en un politopo racional cerrado y acotado E, descrito por cotas inferiores/superiores finitas y desigualdades adicionales H z <= b. Cada sonda j reporta un valor real y_j = a_j p + g_j z. El objetivo es h p para cualquier vector racional h. En cada mundo se usa el mismo z en todas las sondas: se admiten errores separados, sesgo común, combinaciones lineales de varias fuentes, restricciones asimétricas y correlaciones deterministas descritas por E. No son correlaciones probabilísticas. El mismo prior y E deben regir todos los planes; no se modelan efectos de las acciones sobre E.

Para un plan S, la anchura máxima de la fibra de lecturas es exactamente

    W(S) = max h(p-q)
    sujeto a p,q admisibles; z,w en E;
              a_j p + g_j z = a_j q + g_j w para j en S.

Necesidad: dos mundos que coinciden en la lectura satisfacen esas igualdades. Suficiencia: cualquier solución realiza una lectura compartida. Los conjuntos son compactos, por lo que el máximo se alcanza cuando son no vacíos. Se representan los errores latentes como z = lower + z', z'>=0; los desplazamientos se cancelan en las igualdades. Es un LP racional en forma Ax<=b, x>=0. SciPy/HiGHS propone x,y; se aceptan únicamente testigos de factibilidad exacta primal/dual, con c·x=b·y. La desigualdad débil de dualidad demuestra entonces optimalidad exacta. La verificación utiliza exclusivamente la biblioteca estándar de Python y no invoca SciPy ni repite la búsqueda LP.

## Certificación del coste y reducción de testigos

Añadir sondas restringe el conjunto de colisiones; W(T)<=W(S) si S es subconjunto de T. Los costes son enteros positivos aditivos. Un plan óptimo de coste C tiene certificado de anchura <= tolerancia y una colisión estrictamente superior a tolerancia para cada plan *maximal por inclusión* de coste < C. Cada plan más barato está contenido en uno de ellos, y su colisión se hereda. El verificador enumera los subconjuntos para comprobar cobertura exacta, no optimiza LP. Si incluso el plan completo tiene una colisión con diferencia > tolerancia, esa sola colisión demuestra imposibilidad de todo el menú. No se necesita un certificado de optimalidad de la anchura de cada plan perdedor. No se afirma complejidad polinómica.

## Resultado analítico: umbral de error diferencial

En el caso original de soporte {0,1,2}, h=x^3, a1=x y a2=x^2. Identidad exacta en ese soporte: x^3=3x^2-2x. Supongamos errores en unidades normalizadas, |e1|,|e2|<=1/10 y |e2-e1|<=eta, 0<=eta<=1/5. En dos mundos compatibles, |Delta h| <= 2 max_E |3e2-2e1| = 1/5+4 eta, porque 3e2-2e1=e2+2(e2-e1). El máximo de la expresión se logra en (e1,e2)=(1/10-eta,1/10), y su opuesto también es admisible.

La cota se alcanza: tomar diferencia de distribuciones d=(-1/5+3 eta, 1/5-4 eta, eta). Suma cero y su masa positiva es <=1 en todo el intervalo: d es combinación afín de sus valores en 0 y 1/5, ambos diferencias de distribuciones. Se construyen p,q usando las partes positiva y negativa de d, más la misma masa sobrante. Las diferencias de momentos son 1/5-2 eta y 1/5; eligiendo los errores de los dos mundos como los opuestos de los semidiferenciales, las lecturas coinciden. La diferencia del tercer momento es 1/5+4 eta. Por tanto W({1,2})=1/5+4 eta exactamente. Para eta>=1/5 el modelo se reduce a la caja y W=1.

Tolerancia de anchura 1/2: el plan de ambas sondas funciona si y solo si eta<=3/40 (0,075). Por separado no funcionan, porque la proyección de E en cada coordenada sigue siendo [-1/10,1/10], y sus anchuras son 19/5 y 7/5. El coste óptimo del menú es 5 hasta ese límite incluido; después no hay plan válido. Se probaron 41 valores en [0,1/5]. Este umbral es del caso sintético, no calibración de instrumento ni conclusión general sobre unidades físicas distintas.

## Pruebas y ejecución

- 41 puntos de frontera, cotejados con la fórmula demostrada.
- 400 anchuras de LP frente a geometría racional independiente (polígono de errores asimétrico; diferencia de dos puntos del politopo; intersección con el rayo de diferencias de señal; bandas previas). 100 resultados de coste óptimo o imposibilidad.
- 500 comparaciones adicionales sobre el hexágono de diferencias de dos distribuciones de tres puntos, para cajas y sesgo común.
- 30 menús de cinco sondas, 960 subconjuntos enumerados por el oráculo geométrico. Las 92 obligaciones de planes estrictamente más baratos se reducen a 58 testigos maximales. 393 mutaciones inválidas rechazadas en total (370 banco de dos sondas, 23 banco de cinco).
- 6 controles de borde, incluyendo prior y conjunto de error vacíos, soporte singleton sin sondas, dimensiones y floats. Las entradas incompatibles sin testigo primal producen abstención; no se certifica su incompatibilidad con Farkas.

Instalación para el productor: Python 3, SciPy (1.17.0 en el ensayo). Verificador: solo Python 3.

    sha256sum -c SHA256SUMS
    python -B test_certified.py
    python -B cli.py solve examples/threshold.json /tmp/record.json
    python -S -B cli.py verify examples/threshold.json /tmp/record.json
    python -S -B cli.py verify examples/above_threshold.json examples/above_threshold.certificate.json

`test_certified.py` regenera resultados y ejemplos; verificar primero el manifiesto. En `results.json` están las 41 anchuras exactas y conteos. Los cuatro ejemplos incluyen certificados verificables. El estado `infeasible` significa imposibilidad de satisfacer la tolerancia con el menú y el modelo, no ausencia física de estados. `abstain` no es certificado. Una entrada con variables racionales de gran tamaño puede impedir la reconstrucción exacta o exceder los límites numéricos de HiGHS; se abstiene. Límites de esquema: 10 sondas, 128 componentes de soporte, 12 errores latentes, 32 bandas/restricciones por bloque. Estos límites no constituyen una prueba de seguridad ni de rendimiento; la prueba se concentra en soportes de 2/3 elementos. No hay supervisor de tiempo/memoria en este add-on.

## Pendiente antes de integración estable

Adaptación con lecturas continuas, fase circular, uniones de hipótesis y costes de montaje no se incluyen en esta ruta. No se ha repetido toda la regresión histórica RC5 en este turno; solo el contraste declarado. No se modifica la versión base. Para integración en IAMath, incorporar ruta explícita supervisada y verificación separada, conservar las regresiones antiguas y auditar un banco externo. Si se estudia adaptación continua, no confundir discretizar salidas (contrato distinto) con certificar políticas sobre todas las lecturas reales. No se realiza ninguna afirmación física sobre costes/ruidos no medidos.
