# IA_m v0.3.0-rc4-experimental

**Candidata de integración experimental — 7 de diciembre de 2026.**
Dirección de investigación: Sergi Garcia Mecinas. Integración de los prototipos
de Dot y del worker supervisado. No publicada. No reemplaza la rc3 congelada.

## Alcance y estructura

* `IA_m_v0.3.0-rc3/`: los **426 archivos originales**, byte a byte, incluidos
  sus verificadores, certificados, fuentes Lean y sus manifestos. SHA-256 del
  ZIP original: `b9c55f6b2943a95335fb87bf0fdd1782045d005d60dd4fc4b37e13a47aaffc1f`.
* `iam_rc4.py`: nueva interfaz protegida, no un sustituto universal del
  gateway antiguo. Admite `m01/linear_batch`, `m01/linear` (traducción a un
  lote de una sola afirmación) y `m09/bounds_exact`.
* `experimental/`: supervisor Linux, roles productor/verificador separados,
  comprobador M01 entero estricto, normalización, reescalado, respaldo
  racional y segundo comprobador M09.
* `tests_rc4/` y `validation/`: entradas, referencias, registros completos,
  mutaciones y resultados de esta integración. `PROVENANCE_SHA256` identifica
  los paquetes anteriores de origen; no todos esos ZIP se duplican aquí.

El gateway experimental se abstiene ante cualquier operación fuera de su
alcance; no delega silenciosamente en el comprobador legado. Las restantes
operaciones M1–M12, observabilidad compacta, M8 híbrido y theta siguen
disponibles explícitamente desde el gateway rc3 archivado. No están
protegidas por estas nuevas garantías. El código antiguo de M01 tiene el
defecto conocido del coeficiente float; no utilizarlo como verificador
protegido de certificados de terceros.

## M01

Los dos modos de ejecución utilizan el productor y comprobador original y el
contrato entero independiente. Admite p primo hasta 100000, 1–64 variables,
hasta 128 filas y 128 afirmaciones, entradas enteras de hasta 1024 bits.
`linear` devuelve la prueba de lote de una afirmación, no el formato
histórico de certificado individual. No se confunde el tipo int con float
o bool. El ejemplo de ataque original está en `tests_rc4/attack.json`.

## M09

Se trata de cotas de momentos/funcionales lineales sobre una distribución
de probabilidad finita, con x>=0 y suma x=1; **no** de un solucionador LP
general ni de lenguaje natural libre. La nueva operación requiere:

```json
{
  "module":"m09","operation":"bounds_exact",
  "problem":{
    "semantics":"exact",
    "target":[0,1],
    "equalities":[
      {"row":[1,1],"value":1},
      {"row":[1,"1.00000001"],"value":"1.00000000375"}
    ],
    "intervals":[]
  }
}
```

Resultado: ambas cotas son 3/8. Para medias medidas con tolerancia,
`semantics:"bounded"` y filas `{"row":[...],"lo":"...","hi":"..."}`.
No se presupone que una medida sea exacta. La CLI conserva el lexema
decimal del JSON antes de convertirlo a racional; se almacena como cadena
en el problema original del registro. La API Python acepta enteros y
cadenas racionales, nunca float ni bool. El hash enlaza la representación
JSON canónica así obtenida, no los bytes/espacios del archivo original.
Los coeficientes de las filas son exactos, no intervalos independientes
para cada coeficiente. Límite experimental: 1–8 variables de probabilidad,
12 igualdades y 12 intervalos, con límites adicionales de tamaño.

Ruta provisional: resolución racional primero para <=3 variables;
para 4–8, propuesta numérica reescalada, después respaldo racional si
hace falta. Si la primera ruta no consigue certificado se intenta la
otra dentro del plazo. La enumeración exacta tiene límite de 6000 bases,
0,6 s cooperativos y límites de dimensiones/tamaño racional; el
supervisor también impone el plazo externo. No se afirma un umbral óptimo.
Cada certificado de óptimo primal-dual o incompatibilidad Farkas se
verifica exactamente sobre las premisas originales, con el comprobador
rc3 y otro independiente. El mapa de reescalado debe tener T cuadrada e
invertible, S diagonal estrictamente positiva (sin cambiar las variables
de probabilidad), A' S=T A, b'=T b y c' S=c. Así se conservan las
soluciones y el objetivo. La ruta racional no necesita mapa. El campo
`route` describe la ruta declarada por el productor, no es una prueba de
su procedencia; el contenido matemático y el mapa sí se comprueban.
Ante datos fuera del contrato o presupuesto agotado, abstención.

## Ejecutar (Linux/POSIX)

Entorno de las pruebas: Python 3.13.5, NumPy 2.3.5 y SciPy 1.17.0.
No se incluyen binarios de estas dependencias. Se recomienda un venv limpio.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-experimental.txt
python iam_rc4.py --list
python iam_rc4.py ejemplo_m09.json > registro.json
python iam_rc4.py ejemplo_m09.json --verify registro.json
python iam_rc4.py --serve --mode persistent
```

El modo `--serve` usa NDJSON, un objeto por línea:
`{"request":...}` o `{"request":...,"record":...}`.
El registro se revalida sin generar una prueba nueva. Modo aislado por
defecto, persistente explícito. API `Gateway` con context manager y
`cancel` de tipo threading.Event. En modo persistente, un proceso por
backend/rol, un trabajo simultáneo por slot, concurrencia entre slots;
por defecto reciclado cada 128 peticiones. El supervisor impone timeout,
limita la memoria virtual y CPU de vida del proceso, retira y reinicia
tras fallo, valida el marco y su identificador. No hay caché de respuestas.
Estos límites y la limpieza de procesos no equivalen a un sandbox de
seguridad completo. La espera de limpieza y el código de validación del
padre pueden añadir latencia al timeout. El entorno local y sus binarios
se consideran de confianza. No utilizar como servicio público expuesto.

## Auditoría ejecutada en esta integración

| Banco | Resultado |
|---|---:|
| M01 históricos: 36 lotes × 2 backends × 2 modos | 144/144, hashes iguales a Dot |
| M09 cinco bancos anteriores (con repeticiones) | 319 certificados correctos, 16 abstenciones previstas |
| M09 solicitudes distintas en esos bancos | 287 certificadas, 1 solicitud sin precisión declarada |
| Banco nuevo, 48 M01 y 48 M09, ocho hilos | 96/96 |
| Alteraciones de certificados de los bancos anteriores | 957/957 rechazadas |
| Alteraciones del banco nuevo, revalidación sin productor | 288/288 rechazadas |
| Controles específicos de ataque, CLI y recuperación | 20/20 |

El banco nuevo de 96 solicitudes distintas se generó y fijó antes de
ejecutarlo, semilla 274091, SHA-256 en `tests_rc4/HOLDOUT_SHA256`.
El oráculo M01 enumera asignaciones de campos pequeños, M09 enumera
vértices racionales; las referencias de los cinco bancos anteriores se
conservan de sus auditorías. Los 16 casos de abstención esperada son
repeticiones de una misma solicitud sin declaración de precisión.
El banco histórico M01 contiene 1152 posiciones de afirmación, evaluadas
4608 veces en los cuatro recorridos. No se presentan esas repeticiones
como pruebas independientes nuevas. Los registros nuevos se verificaron
otra vez sin arrancar ningún productor. No se detectaron falsos
certificados aceptados en esta batería. Se incluyen resultados
`validation/summary.json`, CSV y JSONL completos.

## Reproducción y límites

`bash REPRODUCIR.sh` comprueba el manifiesto, repite los cuatro recorridos
históricos y los cinco bancos, el holdout y sus ataques, y los controles
específicos, conservando las mediciones originales. `PYTHON` puede
seleccionar el intérprete del venv. Las pruebas deben ejecutarse con
aserciones habilitadas. La rc3 archivada se cotejó con el ZIP original en
sus 426 archivos (cero diferencias) además de comprobar su manifiesto.

Esta entrega **no es una formalización Lean del nuevo M01/M09**, no
certifica todos los módulos antiguos, no mide de nuevo el rendimiento del
worker ni el test heterogéneo de 200 solicitudes completo y no constituye
una evaluación externa ciega. La política exacta/numérica y los límites
son decisiones conservadoras de integración, aún por afinar. Las pruebas
de esta entrega no sustituyen la auditoría exhaustiva anterior. La
interrupción de la respuesta anterior dejó fuentes y bancos recuperables;
la interfaz, la batería conjunta y el empaquetado se completaron ahora.
La rc3 original, GitHub y Zenodo no se han modificado en esta integración.
