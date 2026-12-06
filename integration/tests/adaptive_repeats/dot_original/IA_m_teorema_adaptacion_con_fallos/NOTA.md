# IA_m: una separación exacta entre plan fijo y adaptativo

Nota privada. Resultado para un catálogo preciso; no se reclama prioridad bibliográfica.

## Pregunta científica

En el modelo lineal con lecturas exactas de [IA_m v0.2.1](https://github.com/sgarcia87/iam-certified-reasoning/blob/22bc806972d387548ba0d95b33424ae70cb2c050/integration/tests/scalable_observation/README.md), elegir la consulta siguiente según lo ya observado no reduce el mínimo garantizado. ¿Sigue siendo cierto cuando pueden aparecer valores incorrectos? No, incluso sobre F₂ y con solo dos variables.

## Enunciado

Sean k≥1 bits libres x_1,...,x_k y un objetivo que es su paridad. El catálogo permite releer cada bit hasta 2t+1 veces, pero no permite medir directamente combinaciones de bits. Cada lectura cuesta una unidad. En todo el historial pueden cambiarse arbitrariamente hasta t respuestas: el presupuesto cuenta lecturas individuales, no fuentes que fallan en bloque. Se exige acierto garantizado en el peor caso para todos los bits y todos los patrones de error.

- Plan fijo óptimo: k(2t+1) lecturas.
- Política adaptativa óptima: k(t+1)+t lecturas.
- Diferencia exacta: t(k−1). Para un error y dos bits: 6 frente a 5.

Por una transformación lineal invertible, también vale para un catálogo de k formas lineales independientes con réplicas, si el objetivo es la suma de las k formas en F₂. No es lo mismo que permitir cualquier forma lineal: si se puede consultar directamente la paridad, se puede proteger esa consulta con 2t+1 repeticiones.

## Demostración

**Plan fijo.** Si un bit tiene como máximo 2t lecturas, dos estados que difieren solo en ese bit tienen paridades opuestas y reportes verdaderos que difieren en como máximo 2t posiciones. Repartiendo las posiciones discordantes en dos bloques de tamaño como máximo t se construye un mismo reporte compatible con ambos. Para garantizar la paridad se necesitan, pues, 2t+1 lecturas por bit. La mayoría de cada grupo prueba suficiencia.

**Política adaptativa, cota superior.** Lee un bit hasta que un valor aparezca t+1 veces. Ese valor es correcto porque el historial completo admite a lo sumo t errores. Repite con los demás bits. Cada bit cuesta t+1 respuestas correctas, más las erróneas que se hayan recibido; estas últimas suman a lo sumo t en toda la política.

**Política adaptativa, cota inferior.** Ante cualquier política que garantice decidir, considera el camino en que todas las respuestas sean cero. Para terminar en ese camino tiene que haber preguntado por cada bit al menos t+1 veces: de lo contrario, cambiar solo ese bit y declarar incorrectas sus respuestas sigue siendo compatible con el historial. Sea L la primera lectura que completa t+1 preguntas para todos los bits; L≥k(t+1). Sea j el bit leído en L. Repite el historial de ceros hasta L−1. En L y en las siguientes t−1 lecturas del bit j, responde uno; en los demás bits, sigue respondiendo cero. Hasta L+t−1 inclusive, la política ha recibido como máximo t unos en total y el bit j todavía acumula exactamente t ceros. Por tanto, ese mismo historial es compatible tanto con el estado todo cero como con el estado que solo tiene un uno en j, y las paridades difieren. No puede decidir antes de L+t≥k(t+1)+t. Para t=0, basta el propio camino sin errores. El argumento también aplica a políticas aleatorias con garantía para cada semilla; no estudia error probabilístico ni coste medio.

## Qué comprueba el código

El programa obtiene el valor minimax para 24 pares (k,t), con k=1..6 y t=0..3. En 16 de ellos recalcula la condición de parada enumerando de forma explícita los estados compatibles y también enumera la asignación fija de lecturas. Simula exhaustivamente todos los estados y patrones de sustitución (hasta t) en tres instancias del algoritmo que alcanza la cota. Python estándar.

    sha256sum -c SHA256SUMS
    python3 verificar.py | cmp - resultados.json

## Siguiente pregunta

En un catálogo general, puede haber medidas combinadas y fuentes que fallan conjuntamente. Repetir una lectura puede entonces no dar evidencia nueva. El caso cerrado aquí sirve de control positivo para un planificador minimax; el caso afín exacto sirve de control negativo. Falta caracterizar qué estructura del catálogo y de los bloques de fallo permite una separación y qué garantías se mantienen con ruido continuo. No se ha modificado GitHub ni se ha probado nada sobre la hipótesis de Riemann.
