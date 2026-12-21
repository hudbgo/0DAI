# 0DAI · P17 · Contratos del sistema

**Versión 1.0 · Especificación de diseño.** Esta ficha define los datos que podrán intercambiar el núcleo, los componentes de análisis y las interfaces de 0DAI. Los ocho contratos están pendientes de implementación. La [referencia P15](0DAI-BASELINE-P15.md) y sus archivos se conservan en su formato actual.

El criterio de aceptación es que, partiendo de una conclusión de un informe, otro lector pueda identificar qué se afirmó, quién lo comprobó, qué operación produjo la observación y qué versión de los datos se usó. Si falta una de esas piezas, el lector debe poder reconocer el límite de la conclusión.

## Cómo se relacionan los registros

| Pregunta | Recorrido |
|---|---|
| ¿Qué se examinó? | `Analysis.project_id` identifica un `Project`. Su alcance enumera los `Artifact` de entrada. |
| ¿Qué ocurrió? | Cada `Execution` identifica el análisis, el `Component` empleado, sus entradas y sus salidas. |
| ¿De dónde sale una cifra o una cita? | `Evidence` enlaza una ejecución con un lugar preciso de un artefacto. |
| ¿Qué se concluyó? | `Finding` formula una afirmación y enlaza las evidencias que la apoyan o contradicen. |
| ¿Qué se comunicó? | `Report` fija una revisión del análisis y de cada conclusión que incluye. |

Un análisis admite varias ejecuciones. Una ejecución puede terminar sin evidencias. Una misma evidencia puede intervenir en varias conclusiones del mismo análisis. Los componentes se pueden reutilizar entre proyectos. Los datos y las conclusiones de cada proyecto permanecen separados.

## Reglas comunes de intercambio

Cada registro se representa como un objeto JSON en UTF-8. Los nombres de campo y los estados distinguen mayúsculas de minúsculas. Todos los campos de esta tabla son obligatorios.

| Campo | Tipo | Regla |
|---|---|---|
| `type` | cadena | Uno de los ocho nombres de contrato de esta ficha. |
| `schema_version` | cadena | `1.0` para esta versión del contrato. |
| `id` | cadena | Identificador opaco, único y estable entre revisiones del mismo registro. |
| `revision` | entero | Empieza en 1. Cada cambio válido añade una revisión consecutiva. |
| `created_at` | fecha | Instante de creación de esta revisión en UTC, por ejemplo `2026-12-20T18:00:00Z`. |
| `producer_id` | ID de Component | Componente que emitió esta revisión, también cuando adapta un archivo anterior. |
| `producer_version` | cadena | Debe coincidir con `version` del componente emisor. |
| `metadata` | objeto | Información auxiliar. Se admite `{}`. Ninguna clave concede permisos ni sustituye un campo obligatorio. |

En las fichas siguientes, `?` marca un campo opcional y no forma parte del nombre. Se omiten los opcionales ausentes. Las cadenas son no vacías, las listas de referencias no admiten duplicados y los números deben ser finitos. Las fechas siguen el formato UTC de la tabla. Una huella SHA-256 se escribe con 64 caracteres hexadecimales en minúsculas.

**Identidad e historial.** Solo `Analysis` y `Finding` cambian de estado. Cada revisión posterior a la primera incluye `change`, un objeto con `actor_id` y `reason` de tipo cadena. El actor identifica a la persona o componente que tomó la decisión. El productor identifica al componente que la registró. Se conserva la revisión anterior. Dos escrituras distintas con el mismo par `(id, revision)` son un conflicto. Recibir de nuevo el mismo registro es una operación idempotente.

Las referencias por ID exigen que el tipo de destino sea el declarado. Al importar un conjunto se pueden resolver al final de la lectura. Una referencia ausente, de otro tipo o de otro proyecto impide aceptar el conjunto como válido. Las referencias a `Analysis` y `Finding` sin número de revisión identifican la entidad estable. Cuando se indica una revisión, se consulta exactamente esa versión. La única autorreferencia prevista es el registro inicial de un componente que publica su propia identidad.

## 1. Project · Proyecto y procedencia

Un proyecto identifica una versión concreta del material de trabajo. Dos revisiones del mismo repositorio pueden compartir nombre y origen. Cada una recibe su propio `id` de proyecto para conservar las referencias anteriores.

| Campo | Tipo | Significado |
|---|---|---|
| `name` | cadena | Nombre visible. |
| `source` | cadena | Origen lógico del proyecto, sin credenciales ni rutas personales. |
| `source_revision` | cadena | Versión fija del origen, por ejemplo un commit completo o una versión de corpus. |
| `manifest_sha256?` | huella | Huella del manifiesto cuando el conjunto procede de un corpus. |

Un nombre de rama que puede cambiar requiere además una revisión fija. `source_revision` identifica el origen y `revision` identifica la revisión del registro de intercambio.

## 2. Artifact · Archivo o contenido identificado

| Campo | Tipo | Significado |
|---|---|---|
| `project_id` | ID de Project | Proyecto al que pertenece esta copia. |
| `kind` | cadena | `DOCUMENT`, `MODEL`, `TOKENIZER`, `MANIFEST`, `METRICS`, `RESULT` u `OTHER`. |
| `relative_path` | cadena | Ruta relativa a la raíz del proyecto, con separadores `/` y sin segmentos `..`. |
| `sha256` | huella | Huella de los bytes identificados. |
| `size_bytes?` | entero ≥ 0 | Tamaño de esos mismos bytes. |
| `media_type?` | cadena | Tipo de contenido, por ejemplo `application/json`. |

La ruta permite localizar el contenido. La huella permite comprobarlo. Si cambian los bytes, se crea otro artefacto y se conservan las referencias originales. Dos rutas distintas pueden contener bytes idénticos. No se debe deducir la procedencia solo a partir de la huella.

## 3. Component · Identidad del productor o ejecutor

| Campo | Tipo | Significado |
|---|---|---|
| `name` | cadena | Nombre estable del componente. |
| `version` | cadena | Versión concreta de la implementación. Un cambio de versión recibe otro ID. |
| `kind` | cadena | `MODEL`, `TOOL`, `ADAPTER`, `REVIEWER` o `INTERFACE`. |
| `capabilities` | lista de cadenas | Operaciones que declara admitir. La lista puede estar vacía. |
| `implementation_sha256?` | huella | Huella de la implementación distribuida cuando se conoce. |

Para declarar su propia identidad, un componente puede usar su `id` y `version` como `producer_id` y `producer_version`. Esta declaración no acredita autoridad. Los pesos concretos de un modelo se identifican entre las entradas de la ejecución, de modo que el mismo código puede usar distintos pesos.

## 4. Analysis · Objetivo, alcance y ciclo de vida

| Campo | Tipo | Significado |
|---|---|---|
| `project_id` | ID de Project | Único proyecto de la operación. |
| `objective` | cadena | Pregunta concreta a resolver. |
| `scope_artifact_ids` | lista de ID de Artifact | Entradas delimitadas, al menos una del proyecto indicado. |
| `status` | cadena | Estado de la tabla siguiente. |
| `authorization_ref?` | cadena | Referencia externa a la decisión de alcance que definirá P18. |

El objetivo y el alcance se fijan en la primera revisión. Ampliarlos requiere otro análisis. P17 reserva la referencia de autorización. P18 definirá cómo emitirla, validarla y revocarla. Un registro importado no autoriza a ejecutar acciones.

| Origen | Destinos admitidos |
|---|---|
| `CREATED` | `PENDING_APPROVAL`, `CANCELLED` |
| `PENDING_APPROVAL` | `READY`, `CANCELLED` |
| `READY` | `RUNNING`, `PENDING_APPROVAL`, `CANCELLED` |
| `RUNNING` | `PAUSED`, `COMPLETED`, `FAILED`, `CANCELLED` |
| `PAUSED` | `READY`, `PENDING_APPROVAL`, `FAILED`, `CANCELLED` |
| `COMPLETED`, `FAILED`, `CANCELLED` | Ninguno. Son estados terminales. |

La primera revisión empieza en `CREATED`. Entrar en `READY` o `RUNNING` exige una autorización vigente para ese alcance. Si deja de ser válida durante la ejecución, se detiene el trabajo y se registra la pausa o la cancelación. Solo se puede completar cuando han terminado los intentos iniciados. Un análisis completado puede dejar conclusiones abiertas.

## 5. Execution · Un intento terminado

| Campo | Tipo | Significado |
|---|---|---|
| `analysis_id` | ID de Analysis | Análisis que solicitó el intento. |
| `analysis_revision` | entero ≥ 1 | Revisión en estado `RUNNING` en la que se inició. |
| `component_id` | ID de Component | Implementación que realizó la operación. |
| `operation` | cadena | Una de las capacidades declaradas por el ejecutor. |
| `input_ids` | lista de ID de Artifact | Al menos una entrada admitida por el alcance. |
| `output_ids` | lista de ID de Artifact | Resultados nuevos del mismo proyecto. Puede quedar vacía. |
| `parameters` | objeto | Ajustes efectivos necesarios para interpretar o repetir el intento, sin secretos. |
| `started_at`, `ended_at` | fechas | Inicio y fin del intento, en ese orden temporal. |
| `outcome` | cadena | `SUCCEEDED`, `FAILED` o `CANCELLED`. |
| `error?` | objeto | Obligatorio si falla. Incluye `code` y `message` de tipo cadena. |
| `retry_of?` | ID de Execution | Intento anterior del mismo análisis y operación. |

Cada reintento recibe un ID nuevo. `retry_of` solo puede apuntar a un intento ya terminado. Las salidas pueden documentar el resultado. Para usarlas como entradas de otro análisis se incluyen expresamente en su alcance. Un fallo de ejecución no demuestra que la afirmación examinada sea falsa.

## 6. Evidence · Observación localizable

| Campo | Tipo | Significado |
|---|---|---|
| `execution_id` | ID de Execution | Intento en el que se registró la observación. |
| `artifact_id` | ID de Artifact | Una entrada o salida de ese intento. |
| `origin` | cadena | `MEASURED` para una medición directa, `RETRIEVED` para un dato leído, `GENERATED` para texto generado. |
| `locator` | objeto | Indica con precisión dónde comprobar el valor. |
| `value` | valor JSON | Dato observado, conservando el tipo y la precisión del original. |
| `unit?` | cadena | Unidad, por ejemplo `ratio`, `seconds` o `tokens`. |

Se admite una de estas tres formas de `locator` por observación.

| Forma | Campos obligatorios | Regla |
|---|---|---|
| Documento JSON | `kind = JSON_POINTER`, `pointer` de tipo cadena | La ruta debe resolver al valor indicado, por ejemplo `/test/accuracy`. |
| Texto | `kind = LINES`, `first` y `last` enteros | Líneas inclusivas desde 1 con `first ≤ last`, dentro del documento. |
| Archivo completo | `kind = FILE` | Se exige además `property` con valor `sha256` o `size_bytes`. |

El lector comprueba primero los bytes del artefacto y después el localizador. Para `JSON_POINTER`, el puntero empieza por `/` y conserva el tipo JSON del valor de destino. Debe conservar la procedencia original al copiar resultados. Por ejemplo, una continuación generada sigue siendo `GENERATED` aunque otro componente la lea de un JSON. Puede demostrar qué texto se produjo. Su contenido por sí solo no verifica un hecho externo.

## 7. Finding · Afirmación y revisión

| Campo | Tipo | Significado |
|---|---|---|
| `analysis_id` | ID de Analysis | Análisis de origen. |
| `claim` | cadena | Una afirmación concreta y comprobable, estable durante la revisión. |
| `status` | cadena | Estado de la tabla siguiente. |
| `supporting_ids` | lista de ID de Evidence | Observaciones a favor. |
| `contradicting_ids` | lista de ID de Evidence | Observaciones en contra. |
| `review?` | objeto | Decisión de revisión con `reviewer_id`, `method` y `reason` de tipo cadena. El revisor coincide con `change.actor_id` de la decisión. |
| `confidence?` | número entre 0 y 1 | Estimación opcional. Si se aporta, `metadata.confidence_method` describe cómo se obtuvo. |

Las listas pueden empezar vacías. No pueden compartir una misma evidencia. Todas sus referencias deben pertenecer al análisis. El proponente queda identificado por el productor de la primera revisión y, si intervino un modelo, por la ejecución que generó la propuesta en `metadata.proposal_execution_id`.

| Origen | Destinos admitidos |
|---|---|
| `PROPOSED` | `UNDER_REVIEW` |
| `UNDER_REVIEW` | `VERIFIED`, `REJECTED`, `INCONCLUSIVE` |
| `INCONCLUSIVE`, `VERIFIED`, `REJECTED` | `UNDER_REVIEW` si hay nueva evidencia o se documenta un error de revisión. |

Toda conclusión empieza en `PROPOSED`. Se admite otra revisión en `UNDER_REVIEW` para añadir evidencia sin cambiar de estado. Para salir de revisión se exige `review`. El revisor debe ser una persona o un componente de revisión independiente del proponente. Si intervino un modelo, la ejecución de propuesta debe pertenecer al mismo análisis. Cambiar de intermediario no permite que ese modelo confirme sus propias afirmaciones.

- `VERIFIED` requiere al menos una evidencia a favor comprobada, de origen `MEASURED` o `RETRIEVED`, y una explicación de cualquier contradicción.
- `REJECTED` requiere al menos una evidencia en contra comprobada de esos mismos orígenes y una explicación del descarte.
- `INCONCLUSIVE` documenta qué falta o por qué no se pudieron resolver las contradicciones.

La confianza no produce transiciones automáticas. Al reabrir una conclusión, la decisión anterior queda en su revisión histórica. Cambiar la afirmación exige un nuevo ID.

## 8. Report · Informe reproducible

| Campo | Tipo | Significado |
|---|---|---|
| `analysis_id` | ID de Analysis | Análisis resumido. |
| `analysis_revision` | entero ≥ 1 | Revisión exacta resumida. |
| `findings` | lista de objetos | Cada entrada contiene `id` de Finding y `revision` entera positiva del mismo análisis. |
| `summary` | cadena | Resumen que distingue resultados comprobados, pendientes y descartados. |
| `limitations` | lista de cadenas | Cobertura incompleta, errores y datos ausentes. Puede estar vacía. |
| `supersedes_id?` | ID de Report | Informe anterior del mismo análisis al que sustituye esta edición. |

Un informe puede contener cero conclusiones. En ese caso el resumen indica qué se examinó y las limitaciones explican la cobertura. Si la revisión del análisis no es `COMPLETED`, el informe indica su estado y el motivo de la cobertura parcial. Se permite una sola revisión de cada conclusión por informe. Una corrección genera otro informe. El anterior sigue resolviendo las mismas revisiones.

## Compatibilidad con 0DAI y evolución

El formato de intercambio es independiente de las tablas SQLite y de los checkpoints. Los componentes existentes siguen leyendo sus archivos actuales. Una adaptación futura deberá conservar el original y declarar qué campos ha podido recuperar.

| Origen actual | Correspondencia propuesta |
|---|---|
| [Document.content_hash](../engine/data/document.py) y [DocumentStore.add](../engine/data/storage.py) | El hash identifica el texto codificado en UTF-8. Solo coincide con `Artifact.sha256` si los bytes son los mismos. El almacén deduplica por contenido. Conservar las rutas alternativas del manifiesto. |
| [Corpus.metadata e iter_texts](../engine/data/corpus.py) | Usar la revisión de origen, la huella del manifiesto, la ruta relativa y la partición de cada documento. |
| [BaseNetwork.get_info](../interfaces/base_network.py) | Tomar nombre y versión de la red. Identificar los pesos por separado mediante el artefacto del checkpoint. |
| [train y RunFiles](../engine/training/language.py) | Conservar `run_id` en `metadata.training_run_id` y `step` en `metadata.step` del checkpoint. Un entrenamiento puede incluir varios intentos tras una reanudación. |
| [evaluate_run](../experiments/evaluate_language.py) | Representar `evaluation.json` como artefacto de resultado. Asociar la prueba al candidato indicado por `selected`. |
| [selected_model y search](../experiments/complete.py) | Mantener las comprobaciones de huella, ejecución y paso. Vincular cada cita a su archivo y revisión. |

Si una fecha, una decisión de aprobación o una identidad histórica no consta, el adaptador debe señalar el dato ausente. Puede registrar una lectura actual del archivo. No puede inventar una ejecución histórica completa para rellenar los campos.

**Evolución del contrato.** Una versión menor añade campos opcionales con significado compatible. Un lector de la misma versión mayor puede conservar campos opcionales desconocidos al reenviar el registro. Si no puede conservarlos, debe advertirlo antes de reescribir. Cambiar tipos, unidades, campos obligatorios o el significado de un estado requiere una versión mayor. Una versión mayor desconocida, un estado desconocido o una transición inválida detienen la interpretación del registro. Se conserva el original para revisión.

## Ejemplo trazable con la evaluación de P15

¿Qué acierto del siguiente token registra la prueba del modelo seleccionado? El [resultado guardado](../models/language/cpython-v1/evaluation.json) contiene dos entrenamientos y una sola prueba final. El siguiente recorrido describe una lectura hipotética del archivo. Los alias y la revisión son ilustrativos. Las cifras y los identificadores de entrenamiento proceden del resultado real.

| Registro | Datos relevantes para esta lectura |
|---|---|
| `Project P` | 0DAI en el commit `8511643cddca47d3e08cfd1b769d2f3a1359d680` que contiene la referencia de P16. |
| `Artifact A` | `models/language/cpython-v1/evaluation.json`, tipo `RESULT`, SHA-256 `93f9f434f71fc35396c51c9e080faff029c340e36a21788ec9532f65ebe9b3ef` según P16. |
| `Component C` | Adaptador ilustrativo de lectura de métricas, versión `1.0`, capacidad `read_metrics`. |
| `Analysis Q` | Proyecto `P`, alcance `[A]`, objetivo limitado a comprobar qué publica el archivo. |
| `Execution X` | Lectura de `A` por `C` para `Q`. No vuelve a ejecutar el entrenamiento ni la prueba. |
| `Evidence E1–E4` | Cuatro datos recuperados en `X`. Los localizadores exactos figuran debajo. |
| `Finding F` | «El informe asigna a large un acierto del 32,18 % sobre 197.150 objetivos de prueba». La revisión 1 queda en `PROPOSED` con las cuatro referencias. |
| `Report R` | Cita `F` en revisión 1 como propuesta y aclara que solo se consultó el contenido del archivo. |

| Evidencia | Puntero en `A` | Valor recuperado |
|---|---|---|
| E1 | `/selected` | `"large"` |
| E2 | `/candidates/large/run_id` | `"ded81aabfe2d4008b2d882255f00eaea"` |
| E3 | `/test/accuracy` | `0.3217955871164088` |
| E4 | `/test/targets` | `197150` |

Este ejemplo de `Evidence` muestra la forma completa de E3. Los ID cortos y la fecha pertenecen al ejemplo de lectura. El formato mantiene la fracción original hasta presentar el porcentaje en el informe.

```json
{
  "type": "Evidence",
  "schema_version": "1.0",
  "id": "E3",
  "revision": 1,
  "created_at": "2026-12-20T20:00:00Z",
  "producer_id": "C",
  "producer_version": "1.0",
  "metadata": {},
  "execution_id": "X",
  "artifact_id": "A",
  "origin": "RETRIEVED",
  "locator": {"kind": "JSON_POINTER", "pointer": "/test/accuracy"},
  "value": 0.3217955871164088,
  "unit": "ratio"
}
```

Una revisión independiente podría confirmar la transcripción contrastando las cuatro referencias y el redondeo. La afirmación «el resultado se reprodujo al ejecutar el modelo en otro equipo» quedaría `INCONCLUSIVE` con estos datos. Requeriría una medición independiente en ese equipo.

## Casos de aceptación para una implementación futura

| Caso | Resultado esperado |
|---|---|
| Leer E3 con la huella de A correcta, la ruta existente y el mismo valor | Aceptar la evidencia como dato recuperado. |
| Usar `/candidates/large/validation/accuracy` para justificar un 32,18 % en prueba | Rechazar la atribución. Esa ruta contiene un 32,91 % de validación. |
| Atribuir la prueba a `base` usando el paso 7.908 | Rechazar. Ambos modelos comparten el paso y `selected` identifica a `large`. |
| El archivo mantiene la ruta pero cambia de huella | Detener la comprobación y conservar la referencia antigua. |
| Enlazar una evidencia de otro análisis, incluso del mismo proyecto | Rechazar el enlace. |
| Pasar directamente de `CREATED` a `RUNNING` o de `PROPOSED` a `VERIFIED` | Rechazar ambas transiciones. |
| Un modelo propone y confirma su propia afirmación con confianza 1 | Rechazar la confirmación. Falta revisión independiente. |
| Falla una ejecución y no quedan observaciones suficientes | Registrar el fallo. Permitir `INCONCLUSIVE` tras la revisión motivada. |
| Reabrir una conclusión citada por un informe previo | El informe previo conserva el estado y las evidencias de la revisión citada. |
| Repetir un registro idéntico o recibir dos contenidos para el mismo ID y revisión | Aceptar la repetición sin duplicar. Marcar los contenidos distintos como conflicto. |
| Recibir una versión mayor desconocida | Conservar los datos originales y rechazar la interpretación automática. |

P17 termina en la definición de estos contratos. La política de permisos pertenece a P18. El almacenamiento, los validadores y las pruebas ejecutables quedan pendientes de implementación.
