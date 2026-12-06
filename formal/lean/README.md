# IA_m — verificación formal de observabilidad, fase 1

Dirección de investigación: Sergi Garcia Mecinas. Formalización asistida por ChatGPT. Esta fase se mantiene separada de la versión candidata rc2 y de las investigaciones sobre theta.

## Resultado comprobado

Los tres módulos Lean de este paquete **han compilado correctamente** en Lean 4.19.0, usando Mathlib v4.19.0 para los dos módulos geométricos. Contienen 35 declaraciones `theorem`; las 18 proposiciones principales seleccionadas se sometieron además a `#print axioms`. Los registros muestran solo axiomas estándar de Lean (o ninguno); no se detectó `sorryAx` ni un axioma generado por evaluación nativa. Las advertencias de estilo no son errores de demostración.

Ejecución satisfactoria de los tres módulos: https://github.com/sgarcia87/iam-certified-reasoning/actions/runs/47716622818

Commit exacto comprobado: https://github.com/sgarcia87/iam-certified-reasoning/tree/c62eb19885f6cf2fdc5ecba91dd4815b03cf5d9a/formal/lean

| Módulo | Aportación formal |
|---|---|
| `FormalCore.lean` | Dualidad minimax, monotonicidad del presupuesto, optimalidad mediante dos cotas, semántica de mundos compatibles y criterio abstracto de las dos últimas decisiones. |
| `FieldGeometry.lean` | Identificabilidad en seis sondas, partición exacta de las colisiones en cinco, construcción canónica de todos los informes ambiguos y no nulidad de sus restricciones a cuatro sondas. |
| `ResidualGeometry.lean` | Interpolación y normalización de informes, equivalencia entre órbitas afines y direcciones residuales, correspondencia exacta entre extensiones ambiguas y direcciones de colisión. |

## Qué significa la última equivalencia

Sea un cuerpo F, seis formas de medida `u+s_i*v` con pendientes distintas, y un conjunto de causas de fallo admitidas, cada una de tamaño a lo sumo dos. Una explicación consta de un estado y una única causa de fallo; distintas explicaciones del mismo informe pueden usar distintas causas. No se combinan causas de fallo dentro de una explicación.

Para cuatro filas observadas I y una quinta J\I, `collision_extension_iff_direction` demuestra que existe un informe ambiguo en J que extiende el de I **si y solo si** el residuo proyectivo calculado en I pertenece al conjunto generado por las particiones en dos parejas admitidas. La prueba no presupone esa correspondencia. El cero residual es una clase separada y nunca es una dirección de colisión. `two_stage_last_choices` demuestra, a partir de estos conjuntos y de la sobreyectividad de la normalización, la reducción de las dos últimas decisiones a los casos de residuo nulo y no nulo; `field_normalization_surj` satisface esa premisa algebraica sobre cuerpos.

La afirmación es universal dentro de las hipótesis formalizadas. No se deduce de pruebas numéricas sobre F7 o F11.

## Fronteras de la fase 1

No se ha reunido todavía todo el argumento en un único teorema que identifique el óptimo adaptativo global con la búsqueda de una terna inicial. Permanecen como obligaciones la conexión de las primeras decisiones con las simetrías de los informes, la cota adversarial de cuatro lecturas, y la validación formal de los ejemplos concretos 5 frente a 6 y del comprobador ejecutable de rc2. Las lemas de esta fase no certifican el código Python existente, ni los modelos de ruido continuo, ni los teoremas de theta. No hay revisión humana, prueba de prioridad ni demostración de ventaja industrial.

El flujo de GitHub utilizó el binario oficial de Lean 4.19.0, el checkout oficial fijado por SHA, permisos de contenido de solo lectura y las bibliotecas compiladas del cache de Mathlib fijado por commit. Se comprobó el hash SHA-256 de cada fuente, coincidente con este paquete. No se recompiló toda Mathlib desde fuentes. Las primeras ejecuciones con Mathlib fallaron por rutas de importación y, después, por sintaxis y uso de un argumento implícito. Se corrigieron y la ejecución final está en verde. Esto es una comprobación formal reproducible de los enunciados, no una auditoría humana del significado o novedad de esos enunciados.

El archivo IA_m_v0.3.0-rc2.zip permanece congelado (SHA-256 4458bab49d741bba465537bdf226ca3cbded30bf53b5c7d3e447c318737b5028). No se modifica la rama main ni Zenodo en esta fase.

Consultar `REPRODUCIR.md` y `VERIFICACION.json`.
