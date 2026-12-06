# IA_m matemático · elegir una o dos observaciones sin recorrer pares

Prototipo privado de investigación. Extiende la idea del ensayo anterior de observación mínima, que enumeraba subconjuntos de un catálogo de hasta 12 lecturas. No modifica la integración pública v0.2.0. No hay entrenamiento ni modelo de lenguaje. No es una afirmación de novedad bibliográfica.

## Entrada y salida

Sobre el cuerpo finito F_p, el estado desconocido x satisface A x = b. Queremos saber c·x; el catálogo R indica las formas lineales de las lecturas futuras. Se da prioridad al menor número de lecturas (0, 1, 2), luego al coste total, y finalmente a los índices. Los costes opcionales no cambian la prioridad del número de lecturas. El resultado es identificabilidad, plan, tres o más necesarias, imposible incluso con todo el catálogo, o premisas inconsistentes. No calcula un óptimo cuando hacen falta tres o más lecturas. Las lecturas son exactas, sin ruido ni fallos.

Un plan incluye la fórmula explícita para recuperar c·x de sus lecturas. Un veredicto de imposibilidad trae una dirección h tal que Ah=Rh=0 y c·h=1: si x es compatible, x+h da todas las mismas lecturas pero otro objetivo.

## Por qué bastan los grupos, sin enumerar pares

Reducimos objetivo y lecturas módulo el espacio de filas de A, obteniendo t y r. Si t es cero, el objetivo ya se conoce. Si r es múltiplo no cero de t, una lectura basta. Para el resto escribimos r=a t+s, donde s tiene un pivote de t a cero. Normalizamos s a dirección canónica d y escribimos u r=λ t+d. Dos lecturas que no bastan por separado aíslan t si y solo si tienen la misma d y distinto λ. La diferencia de sus formas normalizadas elimina d. Para cada d guardamos solo las dos lecturas menos costosas con λ distintos; al llegar una nueva, basta la mejor previa de pendiente distinta. Cualquier otro par o bien no cancela d, o bien cancela también t. El recorrido del catálogo no enumera pares. La eliminación cuesta O(N D²) operaciones de campo como cota para N lecturas en dimensión D, aparte de procesar las ecuaciones iniciales. El agrupamiento usa tablas hash.

## Ejemplo ya estudiado en la familia perturbada de la lemniscata

p=19. La lectura del grado 9 ve −u; la del grado 13 ve u/2−v; el objetivo es v. El grado 13 por sí solo no distingue (0,0) de (2,1). El plan recupera v=−(lectura 9)/2−(lectura 13). Esto es un ejemplo de observabilidad de un modelo auxiliar, no una afirmación sobre todas las soluciones de la EDO original.

## Reproducción

    sha256sum -c SHA256SUMS
    python3 observacion_escalable.py ejemplo.json
    python3 pruebas.py | cmp - resultados.json

Se cotejan 2.000 sistemas generados con una ruta de referencia que enumera estados, no hace eliminación para determinar identificabilidad y enumera pares solo en las instancias pequeñas. También hay un catálogo sintético de 20.000 lecturas con repeticiones, para probar tamaño de entrada, no 20.000 direcciones independientes ni una comparación de velocidad frente a otros programas.
