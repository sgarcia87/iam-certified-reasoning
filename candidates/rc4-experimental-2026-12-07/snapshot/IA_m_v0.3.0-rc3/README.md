# IA_m v0.3.0-rc3

**Candidata privada · 7 de diciembre de 2026**  
Dirección de investigación: Sergi Garcia Mecinas. Desarrollo asistido por IA. No es una versión estable, revisión humana ni una reivindicación de originalidad. La rc2 congelada conserva el SHA-256 `4458bab49d741bba465537bdf226ca3cbded30bf53b5c7d3e447c318737b5028`.

## Empezar aquí

Extraiga el ZIP en una carpeta nueva. Python 3.10+ sin `-O`; los comprobadores Python compactos e híbridos usan la biblioteca estándar. Para generar pruebas con Pocklington se necesita SymPy. Para los módulos heredados: `python -m pip install -r core/requirements.txt` y Node.js para M11. FLINT y PARI/GP son generadores opcionales, no requisitos para verificar certificados importados. Ejecutar código de investigación y datos desconocidos en un entorno desechable y sin secretos.

```sh
sha256sum -c SHA256SUMS
python iam.py --list
python iam.py examples/compact-A.json > registro.json
python iam.py examples/compact-A.json --verify registro.json
python proof.py check-compact proof_examples/compact-B.json
python iam.py examples/hybrid-generate.json
python proof.py check-hybrid 1000000000000000000000000000000000000000 1000 certifiers/m8/records/39.json
```

Para el registro de 601 cifras, se puede verificar el intervalo y el candidato con Python sin instalar PARI, FLINT o Lean:

```sh
python proof.py check-hybrid "$(python -c 'print(10**600)')" 1000 certifiers/m8/records/600.json --timeout 120
```

El archivo contiene todos los datos matemáticos de los diez certificados históricos. Generar un certificado nuevo no consulta esos archivos; la importación de un certificado histórico y la generación son operaciones diferentes.

## Interfaz unificada

La entrada de `iam.py` sigue siendo `{"module": "...", "operation": "...", "problem": {...}}`. Se preservan las operaciones de M1–M12 y los cuatro accesos experimentales de rc2. `iam_rc2.py`, `proof_rc2.py`, `README_rc2_HISTORICO.md` y `RC2_SHA256SUMS` retienen el original. `core/` no se modifica.

| Módulo / operación nueva | Problema | Resultado |
|---|---|---|
| `m01/finite_compact_minimum` | `p`, `d`, `evaluation_points`, `allowed_pairs` como en rc2; F7/F11, d=2 | Dos certificados; mínimo 5 o 6 |
| `m01/check_compact_minimum` | `certificate`: bundle Dot con request, upper, lower | Mínimo solo si ambas cotas pasan |
| `m01/observe_compact` | `certificate`, `history`: lista ordenada de [sonda, respuesta] | `awaiting`, `identified` o `incompatible` bajo la política certificada |
| `m08/next_hybrid` | `start`: cadena decimal natural; `max_steps`: entero 1–1000; `verification` opcional | Busca un certificado de siguiente primo y lo verifica |
| `m08/check_hybrid_next` | Los mismos campos, más `certificate`: registro híbrido completo | Comprueba certificado aportado; no busca primos |

`verification` admite `python` (por defecto) o `lean` (explícito). Para un historial compacto use primero `history: []`, obtenga `next_slot`, adjunte `[next_slot, valor]` y vuelva a llamar. Las respuestas han de ser residuos naturales en el cuerpo indicado. Un informe incompatible no es una identificación. No se repiten sondas y se rechazan lecturas fuera de política, incluso si el dato aislado es plausible.

### Semántica de los registros

- `verified`: contrato histórico de v0.2.x, no modificado ni elevado retrospectivamente a prueba formal.
- `research_replayed`: operaciones originales de rc2. Se devuelve la versión rc2 deliberadamente; verificar equivale a repetir la investigación, no a comprobar un certificado independiente.
- `certificate_checked`: nuevo certificado matemático comprobado por el verificador Python independiente de su productor. La observabilidad y M8 comparten esta etiqueta sin afirmar que sus programas Python estén formalizados.
- `lean_checked`: nuevo M8, solo cuando se solicita expresamente Lean **y el adaptador ejecuta con éxito** el comprobador Lean con fuentes fijadas. No se asigna al consultar un resultado congelado de GitHub. No afirma que se haya elaborado una demostración individual mediante evaluación del núcleo para cada entero.
- `abstain`: resultado no certificado, modelo fuera de alcance, falta de backend, prueba inválida o límite de tiempo. Nunca se transforma en éxito por tener un candidato probable.

`--verify` en los nuevos registros comprueba el certificado aportado y compara todos los campos del resultado; no llama al generador ni confía en un campo `status` suministrado. El registro vincula mediante SHA-256 la solicitud completa. Los certificados compactos de Dot mantienen su formato y su hash sobre la solicitud subyacente `finite_adaptive_budget`; el envoltorio rc3 añade su propio hash sobre la operación nueva. Se distingue el certificado de cota inferior del superior.

## Diseño de M8

El portafolio de generación usa el Pocklington del núcleo, opcionalmente factorización FLINT y, si está instalado, PARI/GP. Cada generador es un proponente no confiable. La conversión de ECPP usa la condición más conservadora `(q-1)^2 > 4*n` y termina en Pocklington. Si no puede convertir una cadena o demostrar su terminal, se abstiene. La salida de GP se analiza como datos numéricos. El texto generado no se ejecuta. No se asegura recuperar cualquier posible prueba ECPP. La comprobación de cada inverso modular y el punto afín no nulo son esenciales. Miller–Rabin se usa para rechazar primalidad, nunca para aceptarla.

Las diez cadenas originales se conservan normalizadas en `certifiers/m8/records`. La de 601 cifras tiene 81 enlaces elípticos y 542 testigos de intervalo. La garantía del comprobador Lean está en [el commit fijado](https://github.com/sgarcia87/iam-certified-reasoning/tree/7c0498f59351b0f144e500e03324b289ecf5eab2/formal/m8) y [la ejecución verde](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47725394414): 38 declaraciones de teorema y 28 auditorías de axiomas. Se usa una cota elemental de puntos, no una prueba completa de Hasse. Los datos de 40, 81 y 601 cifras pasaron el evaluador de Lean en dicha ejecución. La prueba universal es del código Lean, no de esta implementación Python o del runtime/compilador.

### Activación explícita de Lean (Linux/Bash)

Requiere Lean 4.19.0 y un checkout confiable y desechable de Mathlib fijado a `c44e0c8ee63ca166450922a373c7409c5d26b00b`. No se descarga ni instala nada durante una solicitud.

```sh
bash formal/prepare_lean.sh /ruta/mathlib4
export IAM_M8_MATHLIB=/ruta/mathlib4
python iam.py examples/hybrid-import-lean.json --timeout 300
```

Las 17 fuentes Lean originales de M8 y observabilidad están incluidas y verificadas por SHA-256. El preparador recupera únicamente fuentes faltantes mediante `formal/fetch_sources.py` y comprueba su SHA-256; prepara las dependencias con la caché de Mathlib. El adaptador compila fuentes fijadas en un directorio temporal separado y comprueba la salida exacta del lector. Si no existe Lean, las fuentes no coinciden, falla la compilación o se agota el tiempo, se devuelve abstención **sin degradar a Python**. Se confía en la instalación local del compilador, Git, Lake, dependencias y cachés. El adaptador exacto pasó un [ensayo remoto](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47781063604): positivo de 40 cifras, intervalo incompleto rechazado y falta de configuración detectada. El gateway completo en modo Lean no se ejecutó localmente. Véase `formal/README.md`. No hay promesa de resistencia a agotamiento de recursos. El aislamiento de grupo de procesos en Linux no es una sandbox para código hostil.

## Observabilidad: qué está formalizado

El resultado Lean `minimum_five_or_six` se refiere a seis formas afines de pendientes distintas sobre un cuerpo, objetivo pendiente, coste unitario, sin repetir lecturas y una sola máscara admisible de hasta dos fallos, con las tres parejas y los fallos individuales obligatorios. Seis módulos, 69 declaraciones y 30 dependencias de axiomas auditadas. [Prueba y fuentes](https://github.com/sgarcia87/iam-certified-reasoning/tree/107757afef7f51e2b1e03cee29f39bb1d07cf027/formal/lean); [compilación](https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47718670186). El productor compacto nuevo construye directamente la rama normalizada de las dos primeras lecturas. El comprobador superior reconstruye mundos y el inferior verifica dos máscaras fijas y dos pendientes diferentes en cada hoja; las pruebas son las de Dot preservadas. Sus implementaciones Python no están formalizadas. Las dimensiones 3–4 y el ruido continuo mantienen sus accesos rc2 de investigación; un intervalo verificado no demuestra optimalidad adaptativa.

## Estado de theta y archivos históricos

Se conserva la clasificación original de rc2, con sus límites y su versión de registro, para no invalidar los registros anteriores. El addendum de p=4217 se conserva íntegro en `evidence/rc3/Theta_addendum_segundo_orden_p4217.zip` (cota inferior 9, construcción de 46, 47 a grado mínimo según las demostraciones allí expuestas). No se convierte en una afirmación formalizada en Lean ni en una nueva operación estable. El criterio general de soporte mínimo permanece abierto. No se modifica la rama estable ni Zenodo.

## Pruebas y auditoría

`audit_rc3/summary.json` resume los resultados ejecutados para esta candidata; los archivos `audit_logs` y `rc2_audit` son históricos. Se verificaron 413 entradas de seis manifiestos de procedencia, incluida la rc2. Los 159 archivos originales del núcleo se compararon byte a byte. En rc3: 24/24 registros históricos de núcleo, 24/24 catálogos nuevos contrastados con el control de estados, 2.000 trayectorias válidas, 44 rechazos de mutaciones/entradas, 64 problemas nuevos de siguiente primo (productor y comprobador en proceso, referencia por división exacta), diez registros híbridos revalidados por la interfaz, 20 pruebas finitas heredadas y 49 envolventes continuas heredadas, tres casos de investigación finita, siete theta y ocho abstenciones de entrada inválida. Los recuentos se solapan y no se suman como un banco independiente. Se preserva el banco rc2 de evaluación independiente en el archivo original correspondiente. No se trata de una evaluación ciega externa.

```sh
python tests/test_legacy.py 0 10
python tests/test_legacy.py 10 19
python tests/test_legacy.py new
python tests/test_proofs.py
python tests/test_candidate.py 0 3
python tests/test_candidate.py 5 12
python tests/test_candidate.py invalid
python tests/test_rc3.py finite 0 12
python tests/test_rc3.py finite 12 24
python tests/test_rc3.py controls 0
python tests/test_rc3.py controls 1
python tests/test_rc3.py controls 2
python tests/test_rc3.py small 0 64
python tests/test_rc3.py historical 0 7
python tests/test_rc3.py historical 7 9
python tests/test_rc3.py historical 9 10
```

Algunas ejecuciones combinadas alcanzaron el límite del entorno; se dividieron en grupos y se conservan solo los resultados completados. La optimización simbólica continua íntegra no se ha repetido en rc3. Las dependencias opcionales FLINT/PARI no estaban disponibles localmente; su generación nueva no se ha probado en esta ejecución. No confundir importación y verificación de los diez registros con capacidad de generarlos de nuevo. Los certificados pueden contener datos grandes: no hay auditoría de seguridad de producción. No se modifica la rc2 ni la rama estable de GitHub; la rama separada `research/rc3-runtime-check` contiene solamente el adaptador y los flujos de ensayo/recuperación de fuentes ya publicadas, no el ZIP privado. La revisión humana especializada y la evaluación externa ciega siguen pendientes.
