# IA_m experimental: fallos compartidos entre fuentes

Este complemento distingue una lectura aislada incorrecta de un origen que puede alterar varias a la vez. Acepta una familia explícita de escenarios de fallo, incluidos los que se solapan. No cambia la versión pública. Python estándar.

## Modelo

Estado en F_p, premisas fiables Ax=b, objetivo c·x, medidas lineales R_i x. Cada máscara de fallos contiene las lecturas que pueden reemplazarse arbitrariamente en un escenario. Si solo puede fallar una fuente, añadir una máscara por fuente. Para fallos simultáneos permitidos, declarar explícitamente su unión. Si una calibración afecta a dos fuentes, añadir su propia máscara. Una lectura puesta bajo sospecha aún puede dar el valor correcto. La máscara vacía es implícita como subconjunto de las declaradas.

Contra dos estados x,x' con objetivo distinto, un mismo reporte se puede explicar desde ambos si y solo si todas las posiciones de discrepancia quedan dentro de la unión de dos escenarios permitidos. En tal caso elegimos la lectura de x' en la primera máscara y la de x fuera de ella; respeta el segundo escenario porque no hay discrepancia restante fuera de su máscara. Por tanto, para un plan fijo, basta y es necesario comprobar que el objetivo sigue en el espacio de filas tras quitar cada unión de dos máscaras. Máscaras contenidas y uniones contenidas pueden omitirse, por monotonía. Es la idea clásica de separación bajo errores, aquí para un objetivo lineal y escenarios declarados; no se reclama prioridad matemática.

## Qué devuelve

- Plan válido: una combinación de filas por cada unión máxima. Si ni todo el catálogo basta: dos estados con objetivos distintos y un mismo reporte admisible.
- Dado un reporte: si las ramas factibles coinciden en el objetivo, un valor y sus combinaciones; si discrepan, dos testigos; si ninguna encaja, una combinación contradictoria por rama.
- Hasta 12 lecturas: busca el plan fijo de menor cardinalidad, luego el de menor coste. Con más de 12 (hasta 512) verifica el catálogo dado, pero no promete un óptimo. Hasta 64 escenarios declarados. La búsqueda pequeña usa enumeración, no es una aceleración universal. No cubre ruido continuo, fuentes no declaradas o políticas adaptativas.

## Ejemplo

Modelo local modular de la lemniscata en F_19. Las lecturas de grados 13 y 9 son 10u−v y −u; se añaden sondas sintéticas u+v, u+2v, u+3v, u+4v. Con cuatro lecturas distribuidas en dos fuentes de dos, un fallo de fuente completa permite compartir el reporte [18,0,0,0] a (0,0) y (0,1). Con tres fuentes de dos lecturas, para distinguir v hay que mantener dos filas independientes tras excluir cualquier par de fuentes. En este catálogo las seis lecturas son necesarias y suficientes. A partir de [4,5,13,5,16,8], donde la primera fuente se ha alterado entera, se verifica v=11. Si una calibración común puede inutilizar las dos primeras fuentes, ni siquiera las seis garantizan la respuesta.

## Reproducción

    sha256sum -c SHA256SUMS
    python3 pruebas.py | cmp - resultados.json

Se cotejan 600 problemas de planificación y 1.800 reportes parciales contra enumeración de estados, y se validan sus certificados con productos modulares. Se añaden 2.166 controles del ejemplo (todos los reemplazos de una fuente para un estado, y todos los estados con un reemplazo por fuente) y una prueba de factibilidad de 96 lecturas. Una regresión detectó que un caso ambiguo devolvía tres testigos en vez de dos; corregido, sin cambio de veredicto. También se reejecutó el prototipo anterior, que reprodujo su JSON byte a byte. El archivo robusto.py se conserva sin cambios como dependencia de eliminación lineal.
