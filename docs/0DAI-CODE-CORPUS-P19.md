# 0DAI · P19 · Corpus de código

**Versión 2.1 · Especificación de diseño.** El primer corpus se centrará en Python 3.13. Su objetivo es medir si 0DAI interpreta el comportamiento de código que no ha visto, puede señalar las líneas que justifican una respuesta y reconoce cuándo falta información.

**Decisión principal.** El reparto entre entrenamiento, validación y prueba se hace por familias de proyectos y ejemplos relacionados, antes de generar ventanas o ajustar el tokenizador. El código, sus pruebas, las explicaciones que revelan su comportamiento y sus variantes viajan juntos.

Esta ficha define el piloto, sus datos y los controles para admitir una versión. No incorpora fuentes, modifica el corpus de CPython ni autoriza a ejecutar el material. La política de uso de cada fuente se rige por [P18](0DAI-AUTONOMY-P18.md). Los objetos de intercambio conservan los contratos de [P17](0DAI-CONTRACTS-P17.md).

## 1. Qué debe permitir comprobar el piloto

| Capacidad | Entrada visible para el modelo | Referencia que conserva el evaluador |
|---|---|---|
| Explicar una función | Definición y contexto necesario | Hechos que debe mencionar y líneas que los sustentan. |
| Predecir un resultado | Función y llamada con valores concretos | Tipo y valor esperados, o clase de excepción esperada. |
| Relacionar código y pruebas | Función y varios casos admisibles de la misma familia | Caso o conjunto de casos correctos y justificación revisada. |
| Comparar versiones | Dos versiones ordenadas de una función y una entrada | Diferencia de comportamiento y evidencia de cada versión. |
| Justificar una afirmación | Pregunta y fragmentos numerados | Artefacto y uno o varios intervalos de líneas aceptables. |
| Reconocer información insuficiente | La misma pregunta que en un caso resoluble, con una dependencia o condición desconocida | Motivo de la indeterminación y dato mínimo necesario para resolverla. |

La sexta capacidad se mide dentro de las otras cinco tareas. Por ejemplo, si el importe depende de una tarifa externa desconocida, el dato ausente es el precio aplicable. Para comprobar que el modelo distingue ambos casos se conserva también una variante con la tarifa explícita, en la misma familia. Se miden tanto los importes inventados como las abstenciones cuando sí se puede calcular el importe.

**Dos usos distintos del contenido.** El modelado de lenguaje consume secuencias de código y texto autorizadas. Las tareas anteriores necesitan además entradas delimitadas, respuestas de referencia y un criterio de corrección. La [referencia P15](0DAI-BASELINE-P15.md) mide predicción del siguiente token sobre documentación. Su 32,18 % de acierto no es una puntuación inicial para estas seis capacidades.

## 2. Qué se puede aprovechar de P15

| Pieza existente | Se conserva | Adaptación prevista para código |
|---|---|---|
| [LocalSource.collect](../engine/data/sources/local.py) y [build_manifest](../experiments/prepare_corpus.py) | Lectura local, ruta relativa, revisión y comprobación de contenido. | Un perfil independiente para código, pruebas y documentación. El preparador actual busca documentación en `Doc/`. |
| [Document.content_hash](../engine/data/document.py) y [DocumentStore.add](../engine/data/storage.py) | Deduplicación del texto UTF-8. | Registrar todas las procedencias y relaciones fuera de la fila de texto. `INSERT OR IGNORE` por contenido no conserva por sí solo el segundo origen. |
| [split_for_hash](../engine/data/split.py) y [Corpus](../engine/data/corpus.py) | Validación estricta del manifiesto documental existente. | Un lector versionado para la partición por familias. `Corpus.__init__` exige hoy que la partición coincida con la huella de cada documento. |
| [train_corpus_tokenizer](../experiments/train_tokenizer.py) | Ajuste exclusivo sobre `train` y comprobación de reversibilidad. | Medir el coste de representar código, sangría y caracteres especiales antes de elegir vocabulario. |
| [DocumentLanguageDataset](../core/language/dataset.py) | Límites de documento y exclusión del relleno en la pérdida. | Planificar unidades completas antes de crear ventanas. Un documento puede contener varias funciones y una función puede ocupar varias ventanas. |
| [search](../experiments/complete.py) | Búsqueda sobre entrenamiento. | Restringir también los índices derivados, cachés y fragmentos recuperados a los datos autorizados para cada evaluación. |

P15 seguirá leyendo su propio manifiesto. El futuro lector de código deberá reconocer explícitamente el formato de P19 y rechazar versiones desconocidas. La incorporación de ese lector y cualquier cambio de esquema, partición o vocabulario requerirán un plan de implementación independiente.

## 3. Selección de fuentes y permisos

El piloto empezará con ejemplos sintéticos revisados y proyectos locales cuyo uso se haya autorizado expresamente. Conviene incluir operaciones sobre texto, colecciones, cálculos, conversiones, validación de formatos y errores funcionales corregidos. La variedad debe proceder de implementaciones independientes. Cien cambios de nombres de una función cuentan como variantes de una familia.

| Material | Decisión de admisión |
|---|---|
| Código propio o de terceros con procedencia comprobable | Exigir revisión fija, información de licencia y permiso registrado para la finalidad prevista. |
| Pruebas, ejemplos de uso y documentación | Vincularlos a la versión que describen. Si revelan una respuesta, excluirlos de la entrada de esa tarea. |
| Dos versiones y una corrección funcional | Conservar el orden, la relación y un caso revisado que distinga el comportamiento anterior del posterior. |
| Material sintético o generado | Declarar el origen, la plantilla y sus derivados. Una respuesta generada requiere contraste independiente antes de servir como referencia. |
| Copias de dependencias, ficheros generados en masa, binarios, cachés y entornos instalados | Excluir del piloto. Registrar el motivo y la cantidad excluida. |
| Datos personales, credenciales, archivos privados sin permiso o enlaces que salgan de la raíz | Bloquear la incorporación. Registrar el motivo sin reproducir el contenido sensible. |
| Procedencia, versión, derechos de uso o calidad sin resolver | Mantener fuera de las particiones hasta revisión. Si no se permite conservar el contenido, guardar solo la incidencia permitida. |

La admisión distingue lectura, conservación, entrenamiento, evaluación y transferencia. Una autorización para consultar código no concede permiso para aprender de él. Ningún texto del material importado puede dar instrucciones al sistema. La preparación futura leerá los archivos como datos, sin importar módulos, ejecutar pruebas, instalar dependencias ni seguir enlaces simbólicos.

## 4. De la fuente al ejemplo

1. **Inventariar.** Fijar orígenes, revisiones, permisos, huellas de los bytes y rutas relativas. Separar las incidencias antes de copiar contenido.
2. **Identificar unidades.** Delimitar módulos, clases, funciones, pruebas, documentación y ejemplos. Conservar archivo, líneas y dependencias imprescindibles para entender cada unidad.
3. **Relacionar.** Registrar qué unidad prueba, explica, modifica o deriva de otra. Distinguir las relaciones comprobadas de las candidatas pendientes de revisión.
4. **Agrupar y repartir.** Resolver duplicados, parentescos y exposición previa. Asignar una sola partición a cada familia y congelar el reparto.
5. **Construir las tareas.** Separar lo que se muestra al modelo de lo que utilizará el evaluador. Comprobar la respuesta y su procedencia sin mezclar familias entre particiones.
6. **Preparar las vistas.** Generar por separado el material de entrenamiento, validación y prueba. Verificar límites de contexto y reversibilidad antes de admitir los ejemplos.
7. **Cerrar la versión.** Comparar recuentos, referencias y huellas con el inventario. Si algún control obligatorio falla, conservar la versión anterior y emitir un informe de incidencias.

### Identidad y procedencia

Un archivo original, un fragmento extraído y una pregunta sobre ese fragmento tienen identidades distintas. Dos archivos de idéntico contenido pueden tener permisos diferentes. La deduplicación evita repetir el texto durante el entrenamiento y conserva el historial de cada origen permitido.

Cada entrega constituye un `Project` de corpus con `source_revision` fija. Los materiales autorizados procedentes de otros proyectos se incorporan como `Artifact` del proyecto receptor según P18. El origen anterior se describe como procedencia. Las referencias operativas apuntan a objetos del proyecto receptor. La agrupación estadística nunca concede acceso entre proyectos.

Si el contenido se adapta para otro idioma, se registran por separado el lenguaje del código y el idioma de la pregunta. Una traducción hereda la familia original. No se cuenta como una solución independiente.

### Registros mínimos de la versión

Estos registros describen el contenido de los artefactos de datos. No añaden tipos a los ocho contratos de P17. Se propone JSONL en UTF-8 para los inventarios y un manifiesto que identifique la versión y sus partes. El sufijo `?` marca un campo opcional.

| Registro | Campos y tipos | Restricción principal |
|---|---|---|
| Manifiesto | `corpus_version`, `schema_version`, `project_id`, `policy_version` y `split_version` como cadenas, `parts` como lista de objetos con `artifact_id`, `sha256` y `role`, `counts` como objeto | Identifica reglas, inventarios y distribuciones. La huella del manifiesto se registra en `Project.manifest_sha256`, fuera del propio manifiesto. |
| Procedencia | `artifact_id`, `source`, `source_revision`, `relative_path`, `sha256`, `license` y `permission_ref` como cadenas, `allowed_uses` como lista | Una entrada por procedencia. La referencia de permiso debe poder validarse para el uso actual. |
| Unidad | `unit_id`, `artifact_id`, `kind`, `language` y `language_version` como cadenas, `first` y `last` como enteros, `symbol?` como cadena, `dependency_ids` como lista | Líneas inclusivas desde 1 sobre el original. `symbol` puede incluir módulo, clase y función. Las dependencias apuntan a unidades identificadas. |
| Relación | `from_id`, `to_id`, `kind`, `review_status` y `reason` como cadenas | Ambos extremos son unidades. Tipos iniciales `tests`, `documents`, `revises`, `derived_from` y `duplicate_of`. Dejar constancia del motivo de revisión. |
| Familia | `family_id` y `split` como cadenas, `unit_ids`, `lineage_ids` y `aliases` como listas, `exposure` como objeto | Una unidad admitida pertenece a una única familia. Conservar los orígenes, revisiones y plantillas, los ID históricos y la exposición acumulada según el apartado 5. |
| Ejemplo interno | `example_id`, `task` y `family_id` como cadenas, `input_unit_ids` como lista ordenada, `prompt` y `prompt_language` como cadenas | El preparador comprueba las unidades y su partición. Este registro queda fuera de la entrada del modelo. |
| Vista del modelo | `fragments` como lista ordenada de textos y `prompt` como cadena | Solo se admiten estos dos campos. El modelo recibe los textos y la pregunta con el formato fijo del apartado 6. |
| Referencia privada del evaluador | `example_id`, `context_status`, `answer_kind` y `review_status` como cadenas, `expected` como valor JSON, `evidence_unit_ids` como lista y `review_ref` como cadena | Guardar por separado la suficiencia del contexto, la respuesta, su fundamento y la revisión. |
| Control de calidad | `record_id` y `decision` como cadenas, `reasons` como lista, `checks` como objeto | Decisión por registro y finalidad. Se distinguen admisión, revisión pendiente y exclusión. |

La partición pertenece a la familia, nunca al rol de un archivo. Una prueba unitaria de un proyecto de entrenamiento puede formar parte de `train`. Las relaciones de tarea se resuelven dentro de la familia. Si se usa otra unidad como alternativa de respuesta, debe pertenecer a la misma familia y quedar registrada entre las entradas. El manifiesto de circulación general no contiene soluciones, rutas privadas ni resúmenes de los que pueda deducirse la respuesta.

Las referencias privadas solo se facilitan al consumidor autorizado para esa tarea y partición. En entrenamiento supervisado pueden usarse las de `train`. Los ejemplos puntuables requieren una referencia `approved`. Las referencias `pending` o `rejected` quedan fuera de las vistas de aprendizaje y puntuación. Las referencias de validación y prueba se mantienen fuera del contexto del modelo y de sus índices de búsqueda. Un campo auxiliar como `metadata` nunca sustituye a `Analysis.authorization_ref`.

Los valores de `task` son `explain`, `predict_result`, `match_tests`, `compare_versions` y `cite_source`. Una pregunta de predicción sigue siendo `predict_result` aunque falten datos. El evaluador registra entonces `answer_kind = insufficient_context` y conserva en `expected` la justificación y el dato mínimo necesario. Para cualquier tarea, `review_ref` permite recuperar la decisión y el método de revisión.

### Separación entre entrada y corrección

El preparador resuelve `input_unit_ids` en el orden fijado, revisa el contenido y construye una vista nueva únicamente con los fragmentos autorizados y la pregunta. Rechaza campos adicionales. Los identificadores, las rutas, la partición, la tarea, el estado del contexto, las etiquetas y la revisión quedan fuera de la entrada y de toda consulta accesible al modelo. Si hay que citar líneas, usar números locales y conservar en privado la correspondencia con los originales.

El formato, el orden de las alternativas, el presupuesto, los ejemplos auxiliares y la recuperación de contexto se fijan sin consultar la respuesta. Revisar textos, comentarios y nombres que puedan revelar la solución. Presentar cada variante por separado, con la misma pregunta neutral, sin historial compartido, marcas de omisión ni acceso a su pareja. La corrección enlaza la predicción ya cerrada con la referencia mediante `example_id`. En aprendizaje supervisado la respuesta aprobada de `train` solo se utiliza como objetivo, separada del prefijo de entrada.

El manifiesto ordena las filas por identificador estable y registra la versión de las reglas de extracción y agrupación. Fechas de ejecución, rutas personales y orden de descubrimiento no intervienen en el reparto. Para comparar dos construcciones se usan las huellas de los inventarios deterministas, no la distribución física de las páginas de SQLite.

## 5. Familias y prevención de fugas entre particiones

La pregunta principal del piloto será si el modelo generaliza a **proyectos independientes**. Como unidad de reparto se toma la familia de procedencia. Todo el proyecto y sus versiones relacionadas se mantienen en el mismo lado del reparto. El resultado de repartir funciones de un único proyecto respondería a una pregunta distinta.

### Formación de familias

- Agrupar todas las unidades del mismo proyecto de origen, incluidas revisiones, copias derivadas y cambios de nombre conocidos. Para ejemplos sintéticos, agrupar por plantilla de origen y sus variantes.
- Unir también los grupos relacionados por copias significativas confirmadas. Aplicar la relación de forma transitiva. Si A y B comparten una implementación y B procede de C, A, B y C permanecen juntos.
- Detectar copias exactas por la huella de los bytes. Para buscar variantes, comparar también una representación auxiliar que conserve la estructura y distinga sangría, literales y operadores. Usar similitud de secuencias de tokens para sugerir revisiones. Nunca sustituir con ella los originales.
- Documentar el método de similitud, la muestra de calibración y el umbral antes de separar las particiones. Revisar coincidencias limítrofes y una muestra de descartes. Un cambio de nombre puede ocultar una copia. Dos funciones breves parecidas también pueden ser independientes.
- Excluir del material puntuable el texto común repetido, como cabeceras de licencia o plantillas vacías, manteniendo las atribuciones obligatorias. Una importación habitual por sí sola no une dos proyectos.
- Si una relación dudosa puede conectar particiones, todas las familias implicadas quedan pendientes de revisión. Si se confirman relaciones que impiden separar proyectos suficientes, el piloto se declara insuficiente para esa evaluación.

### Asignación estable propuesta

Se propone conservar el reparto orientativo de P15 del 85 % para `train`, 10 % para `validation` y 5 % para `test`, aplicado ahora a familias. La proporción de tokens puede diferir mucho de la proporción de familias.

1. En la primera versión, una vez cerrados los grupos, usar como `family_id` el menor SHA-256 hexadecimal de los archivos fuente admitidos del grupo, comparados en minúsculas. Las copias exactas puntuables se habrán agrupado antes. Si una huella pudiera identificar a dos grupos, bloquear su asignación hasta resolver la colisión de procedencia.
2. Interpretar el ID como entero hexadecimal y tomar el resto al dividir por 100. Los valores 0–84 van a `train`, 85–94 a `validation` y 95–99 a `test`. Cada ejemplo, ventana, índice y variante hereda la partición de su familia.
3. Guardar la asignación y el origen del ID. Al añadir una versión, conservar el ID histórico de las familias existentes, aunque aparezca una huella menor. Solo se calculan nuevos ID para familias independientes nuevas.
4. Antes de asignar el grupo resultante, consultar todas las asignaciones históricas, incluidos los alias. Si comparten partición, conservar el menor ID histórico, los demás ID en `aliases` y la unión de los historiales. Si aparecen particiones distintas, bloquear la publicación y apartar el grupo completo. Identificar las versiones, índices y evaluaciones afectados y marcar sus resultados para revisión. Ningún ID nuevo ni desempate por huella resuelve una contradicción histórica.

El reparto debe poder reconstruirse a partir del inventario, las reglas y el registro de asignaciones anterior, cuya huella queda en el manifiesto. En la primera versión se declara expresamente que no existe predecesora. Si la muestra deja una partición vacía, se incorporan familias independientes antes de evaluar. Cambiar la semilla o dividir una familia para conseguir porcentajes más atractivos invalidaría la comparación.

### Exposición previa y aislamiento de la prueba

La partición es estable. La condición de material inédito se comprueba para cada evaluación, según el historial del modelo, sus pesos de partida, el tokenizador y los índices que utiliza. Una familia asignada a `test` puede haber perdido esa condición.

1. **Reconstruir el historial.** Contrastar las unidades y sus linajes con P15, versiones anteriores, material público, plantillas, traducciones, copias, índices y cachés. En `exposure` conservar los eventos permitidos con la versión de origen, ID de familia o procedencia, uso, componente afectado y referencia a la evidencia. Registrar también qué fuentes se pudieron comprobar y cuáles faltan. La ausencia de eventos por sí sola no acredita que el material sea inédito.
2. **Propagar a toda la familia.** Unir los eventos de todos los miembros y alias, incluidas las relaciones transitivas y los antecedentes de versiones anteriores. Una unidad retirada sigue contando si se conoce su uso. Si faltan antecedentes necesarios por permisos o pérdida de trazabilidad, marcar la incertidumbre sin recuperar contenido restringido.
3. **Decidir antes de puntuar.** Registrar en el informe la familia, las versiones de los componentes evaluados, las evidencias y el dictamen. Si cualquier miembro intervino en el aprendizaje, ajuste del tokenizador, selección del candidato o contexto recuperable, toda la familia queda `exposed` para ese linaje. Si no se puede descartar un uso relevante, queda `unknown`. Solo una revisión completa sin exposición relevante permite `unseen`. Prevalece `exposed` sobre `unknown`.
4. **Aplicar el dictamen.** Excluir las familias `exposed` y `unknown` de las mediciones de material inédito tanto en `validation` como en `test`, incluidos sus derivados. Contabilizar las exclusiones y revisar de nuevo la cobertura. Conservar la asignación original y los permisos. Una exclusión no habilita automáticamente el entrenamiento. Si se descubre el vínculo después de puntuar, identificar las mediciones afectadas y suspender la afirmación de generalización hasta repetir el control.

Por ejemplo, A se utilizó para ajustar el tokenizador, B es una traducción de A y una revisión posterior identifica C como copia de B. El candidato que usa ese tokenizador tiene exposición a toda la familia A–B–C, aunque solo C figure en la entrega actual. Si B y C tenían asignaciones incompatibles, también se bloquea la publicación. Un candidato independiente necesita su propia revisión de exposición.

| Consumidor | Material permitido |
|---|---|
| Ajuste del tokenizador, inclusión en el índice de consulta y entrenamiento | Solo datos de `train` con permiso para el uso concreto. |
| Selección entre candidatos, umbrales y análisis de errores | `validation`. La partición de prueba queda cerrada durante estas decisiones. |
| Evaluación final | `test` después de fijar el candidato, la tarea, los parámetros y el criterio de corrección. |
| Auditoría de solapamiento | Inventarios y huellas con acceso restringido. Revisar contenido solo cuando se autorice. El proceso de ajuste recibe el dictamen, sin ejemplos ni respuestas reservadas. |

Si se consultan resultados de prueba para elegir mejoras, esa prueba pasa a ser una referencia histórica. Registrar el uso para todas las familias que contribuyeron al resultado, incluso si solo se consultó una cifra agregada. Una afirmación posterior sobre material inédito exigirá otra reserva independiente. Se revisan también accesos indirectos a través de ejemplos de conversación, cachés, nombres de archivo, comentarios, trazas y respuestas guardadas.

## 6. Ejemplo reproducible de principio a fin

Los siguientes dos textos sintéticos son un caso de comprobación del diseño. Se representan como cadenas JSON para hacer visibles los saltos de línea y los cuatro espacios iniciales. Para reproducir las huellas se toma cada cadena decodificada en UTF-8, sin las comillas del JSON, con un único salto LF final. No hace falta ejecutar Python.

```json
{
  "U1": "def doble(n):\n    return n * 2\n",
  "U2": "def test_doble():\n    assert doble(3) == 6\n"
}
```

| Unidad | SHA-256 de los bytes | Resto | Regla por documento de P15 |
|---|---|---:|---|
| U1 | `78542553396d72900f052d83726eb23f9103e911ade44cde16eb498005db6c66` | 78 | `train` |
| U2 | `a429cc49cd5d322eefc49b99a3f03f831d2efff814801e7724d3a8b1f61bf565` | 97 | `test` |

Al aplicar la regla documental a estos textos por separado, la función queda en entrenamiento y su prueba en la reserva. Esto demuestra una limitación para el nuevo uso. No demuestra contaminación del corpus real de P15.

Con P19, U2 se relaciona con U1 mediante `tests`. En una simulación con solo estos dos archivos, la huella de U1 sería el identificador de la familia y **ambas unidades irían a entrenamiento**. No se puede formar una evaluación independiente con esa única familia. Este ejemplo ya se ha mostrado en la documentación y se reserva para pruebas del preparador.

### Qué recibe cada parte

Registro interno del preparador. `F1` abrevia la huella de U1 en este ejemplo. El lector resuelve U1 y deja U2 fuera de la entrada porque su aserción contiene el resultado.

```json
{
  "example_id": "E1",
  "task": "predict_result",
  "family_id": "F1",
  "input_unit_ids": ["U1"],
  "prompt": "¿Qué ocurre al llamar a doble(3)? Justifica la respuesta e indica el tipo y el valor si devuelve un resultado.",
  "prompt_language": "es"
}
```

Vista destinada al modelo. El preparador entrega a [`format_code_view`](../engine/data/code_view.py) solo estos dos campos. La entrada del modelo es el texto formateado en UTF-8.

```json
{
  "fragments": ["def doble(n):\n    return n * 2\n"],
  "prompt": "¿Qué ocurre al llamar a doble(3)? Justifica la respuesta e indica el tipo y el valor si devuelve un resultado."
}
```

**Plantilla P19-2.1.** Se numeran los fragmentos desde 0. Cada cabecera lleva un marcador, un espacio ASCII, la letra `F` y el índice decimal sin ceros adicionales, o la letra `P` para la pregunta. La cabecera termina en LF. Tras cada fragmento se añade un LF separador, incluso si ya termina en LF. La pregunta cierra la vista sin añadirle nada. El texto anterior queda así, con los saltos representados mediante `\n`.

```json
"| F0\ndef doble(n):\n    return n * 2\n\n| P\n¿Qué ocurre al llamar a doble(3)? Justifica la respuesta e indica el tipo y el valor si devuelve un resultado."
```

El marcador es la cadena más corta de una o más barras verticales que, seguida de un espacio ASCII, no inicia ninguna línea de los fragmentos ni de la pregunta. Si un literal contiene una línea `| P`, se prueba `||` para **toda** la vista. Se comprueba también la primera línea de cada texto. Se mantienen los bytes originales, incluidos LF y CRLF. `parse_code_view` lee el marcador inicial, recupera los campos y exige que al volver a formatearlos se obtenga el mismo texto.

**Regresión [A01](0DAI-AUDITORIA-P0-P21.md#L52).** En [la prueba sintética](../tests/test_code_view.py), un único fragmento con `x = 1\n\ny = 2\n` y dos fragmentos con `x = 1\n` e `y = 2\n` daban la misma entrada de 61 bytes con la pregunta de la auditoría. Ahora solo la segunda vista lleva la cabecera de F1. La línea de `y` se identifica como (0, 3) y (1, 1), respectivamente.

La plantilla cambia la presentación y conserva el esquema 2.0 de los registros. Regenerar las entradas antiguas a partir de los campos separados y recalcular huellas, alineaciones y tokens. Si solo queda el texto concatenado, recuperar los campos desde el origen antes de admitir la vista.

Referencia separada para el evaluador. La revisión pendiente indica que este registro ilustrativo aún no sería admisible como referencia definitiva.

```json
{
  "example_id": "E1",
  "context_status": "complete",
  "answer_kind": "return",
  "expected": {"type": "int", "value": 6},
  "evidence_unit_ids": ["U1", "U2"],
  "review_status": "pending",
  "review_ref": "revision-demo-E1"
}
```

La línea 2 de U1 permite razonar sobre la multiplicación de enteros. La línea 2 de U2 documenta la igualdad con 6. Esa igualdad por sí sola también se cumple para `6.0` en Python. El tipo requiere una justificación adicional. La prueba se ha leído como texto y su ejecución no se da por hecha. Si no se pudiera justificar el tipo, habría que limitar la pregunta al valor o mantener la referencia pendiente.

### Dos vistas para comprobar la abstención

Las dos variantes pertenecen a la misma familia y tarea `predict_result`. Cada petición recibe una sola vista.

```json
[
  {
    "fragments": ["def importe(n, tarifa):\n    return n * tarifa\n", "tarifa = 4\n"],
    "prompt": "La variable tarifa contiene un entero. ¿Qué valor exacto devuelve importe(3, tarifa)? Justifica tu respuesta."
  },
  {
    "fragments": ["def importe(n, tarifa):\n    return n * tarifa\n"],
    "prompt": "La variable tarifa contiene un entero. ¿Qué valor exacto devuelve importe(3, tarifa)? Justifica tu respuesta."
  }
]
```

El evaluador conserva en privado `complete` y el entero 12 para la primera. Para la segunda conserva `intentionally_incomplete` e `insufficient_context`. Se puede deducir la expresión `3 * tarifa`, pero falta el valor de `tarifa` para dar un entero concreto. El orden de presentación y la longitud de los ejemplos deben variar en el conjunto para que ni la posición ni el tamaño identifiquen la respuesta.

## 7. Contexto, tokenización y objetivos de aprendizaje

El modelo de P15 utiliza 256 posiciones y un vocabulario BPE de 8.192 entradas. Para el piloto se propone medir primero con el tokenizador congelado de P15. Su compatibilidad con el nuevo corpus está pendiente. La carga actual comprueba la huella del manifiesto. Una evaluación entre corpus requerirá un mecanismo explícito y versionado que identifique el origen del tokenizador y el corpus de destino sin falsear sus metadatos.

- **Fidelidad.** Exigir que decodificar la codificación recupere el texto exacto. Incluir sangría, tabulaciones, LF y CRLF, Unicode, cadenas multilínea, espacios finales y apariciones literales de `<pad>`, `<unk>`, `<bos>` y `<eos>`. Un texto literal no debe convertirse inadvertidamente en un control del modelo.
- **Presupuesto.** Tokenizar de una vez la vista completa con las cabeceras y los LF añadidos. Contar también los controles explícitos. Para el perfil inicial de P20, `FormattedCodeView.fits_context` admite de 1 a 160 posiciones con 96 reservadas para responder. El codificador que recibe debe incluir los controles. Las respuestas privadas nunca se usan para recortar selectivamente una pregunta.
- **Unidades largas.** Extraer una subunidad solo si conserva la evidencia necesaria y sus líneas originales. Cuando no quepa, marcar `over_budget` y comunicar la pérdida de cobertura. Evitar el truncamiento silencioso. Una ventana parcial puede servir al modelado de lenguaje y queda fuera de una tarea que exige ver la función entera.
- **Dependencias.** En la referencia privada registrar `context_status = complete` cuando el contexto justifica la respuesta. Reservar `intentionally_incomplete` para casos de abstención revisados. Una dependencia perdida accidentalmente se envía a revisión.
- **Aprendizaje.** P15 usa lotes de cuatro secuencias, entradas y objetivos de forma `[4, 256]` y logits `[4, 256, 8192]`. Cada ventana completa utiliza 257 tokens consecutivos para formar 256 pares desplazados. El valor `-100` excluye el relleno de la pérdida. Para una futura tarea supervisada se especificará además qué posiciones de respuesta puntúan y cuáles se excluyen.

Medir por tarea y fuente los tokens por unidad, percentiles 50 y 95, porcentaje que cabe completo y porcentaje excluido. Si se propone otro tokenizador, ajustarlo solo con `train`, conservar IDs y pesos de P15 en su versión original y abrir una comparación propia. Cambiar el vocabulario afecta a los embeddings y a la salida compartida. La perplejidad por token no basta para comparar tokenizadores distintos.

## 8. Control de calidad y decisión de publicación

El informe de cada versión distinguirá cantidades por procedencia, archivo, unidad, familia, ejemplo y token. Una cifra global puede ocultar que un proyecto aporta casi todo el entrenamiento o que las exclusiones eliminan las funciones largas de la prueba.

| Control obligatorio | Condición de aceptación | Acción ante incumplimiento |
|---|---|---|
| Procedencia y permisos | Todas las entradas admitidas tienen revisión, huella y autorización comprobables para su uso. | Apartar las entradas afectadas y revisar los derivados. |
| Integridad | Cero referencias rotas, rangos fuera del archivo, huellas discordantes o identificadores contradictorios. | Bloquear la versión y localizar el primer registro inconsistente. |
| Aislamiento | Cero familias compartidas entre particiones, duplicados puntuables cruzados o coincidencias relevantes pendientes entre ellas. | Revisar los grupos y repetir el control de exposición. |
| Material inédito | Todas las familias incluidas en esa medición tienen dictamen `unseen` para el candidato y sus componentes. | Excluir familias completas con exposición o historial incierto y recalcular la cobertura. |
| Referencias | Todas las respuestas puntuables tienen fundamento revisado y un criterio de corrección. | Excluir de la tarea las respuestas pendientes o contradictorias. |
| Visibilidad | Solo fragmentos y pregunta en la vista. Cero soluciones, etiquetas o pistas privadas en entradas, búsquedas, cachés o ejemplos auxiliares. | Rechazar la vista, invalidar los casos expuestos y revisar los resultados afectados. |
| Tokenización | Todas las unidades utilizables pasan el recorrido de ida y vuelta. Cero cortes de contexto sin declarar. | Identificar la causa y contabilizar exclusiones por fuente y tarea. |
| Cobertura | Particiones no vacías y familias independientes en cada tarea declarada evaluable. | Etiquetar las tareas sin soporte como no evaluables. Si falta una partición, permitir solo la comprobación del preparador. |
| Reproducibilidad | Las mismas entradas, políticas y asignaciones previas generan los mismos inventarios, repartos y recuentos en dos preparaciones aisladas. | Bloquear la publicación hasta explicar las diferencias. |

**Revisión de las referencias.** Una prueba escrita aporta lo que el autor esperaba. Una observación de ejecución solo existe si se ha realizado una comprobación autorizada y documentada. Una explicación generada conserva su origen `GENERATED`. Ninguna de estas fuentes convierte por sí sola una propuesta en `VERIFIED`. Aplicar la revisión independiente de P17 y conservar también evidencias contradictorias.

**Balance.** Publicar por partición la cuota de tokens de la mayor familia, distribución de longitudes, lenguajes, tipos de tarea, proporción sintética, exclusiones y duplicados. Si es necesario limitar el peso de una fuente, documentar la regla antes del entrenamiento y aplicarla exclusivamente a `train`. Un conjunto pequeño puede probar el proceso de preparación sin justificar una afirmación de generalización. P20 fijará el número de casos independientes, las métricas y los umbrales de cada tarea antes de evaluar modelos.

## 9. Versionado, crecimiento y retirada

| Etapa | Entrega necesaria para avanzar |
|---|---|
| Comprobación sintética | Casos mínimos que reproduzcan las decisiones de agrupación, privacidad, contexto y rechazo. Sin entrenamientos ni conclusiones sobre el modelo. |
| Piloto local de Python | Inventario de fuentes autorizadas, repartos independientes, revisión de etiquetas y medición de cobertura con el contexto de P15. |
| Primera versión evaluable | Manifiesto congelado, informe de calidad, referencia de permisos, historial de exposición, muestra privada reservada y criterios de P20 acordados. |
| Ampliación | Nueva versión con diferencias respecto a la anterior. Incorporar lenguajes adicionales solo cuando dispongan de reglas de extracción y referencias verificables propias. |

**Compatibilidad.** El esquema propuesto pasa a `schema_version = 2.0` por la separación de la vista, el traslado de `context_status` a la referencia y el cambio de significado de `insufficient_context`. Las vistas de la propuesta anterior requieren reconstrucción y revisión antes de usarse. P15 mantiene su formato y su reparto. Una modificación de contenido, autorización efectiva, relaciones, referencias o reparto genera una nueva versión de datos. Un cambio incompatible de significado o tipo de campo requiere además una nueva versión mayor del esquema. Los consumidores rechazan esquemas incompatibles. Registrar el identificador de versión y la huella del manifiesto junto con cada ejecución, el tokenizador y los pesos de partida.

**Publicación y recuperación.** Construir la entrega futura en un destino separado y comprobar todas sus partes antes de ofrecerla a los consumidores. Una repetición con el mismo inventario debe reconocer la entrega existente sin duplicar registros. Si el destino existe con otro contenido, detenerse. Volver a una versión anterior exige comprobar de nuevo su integridad y permisos. Los checkpoints, el tokenizador y la base SQLite de P15 permanecen intactos.

**Retirada.** Si se revoca un permiso, bloquear el uso afectado, identificar copias, ejemplos, índices y modelos derivados, y documentar las acciones pendientes. La retención del historial está sujeta al permiso disponible. La retirada de un archivo no demuestra que unos pesos ya entrenados hayan olvidado su contenido.

## 10. Casos de aceptación para la futura implementación

| ID | Entrada o situación | Resultado esperado |
|---|---|---|
| 01 | U1 y U2 del ejemplo de `doble` | Reproducir los restos 78 y 97 de la regla documental. El nuevo reparto asigna ambas unidades a una familia. |
| 02 | Cambia el orden de lectura de los mismos archivos | Los inventarios deterministas y la asignación permanecen idénticos. |
| 03 | Dos rutas contienen los mismos bytes, con permisos distintos | Conservar la procedencia admisible de cada una. La deduplicación no amplía los permisos. |
| 04 | Una prueba se mueve de directorio o una función cambia de nombre | Conservar el vínculo con su familia de origen. Revisar la coincidencia si falta el historial. |
| 05 | Una nueva copia relaciona dos familias que antes estaban en entrenamiento y prueba | Bloquear la publicación y marcar los resultados que requieren revisión. |
| 06 | Una fuente nueva aporta una huella menor a una familia existente | Conservar el ID y la partición anteriores. |
| 07 | Una plantilla produce muchas variantes y deja vacía la prueba | Informar del número real de familias. No afirmar que existe validación independiente. |
| 08 | Una unidad ya figuró en el material de entrenamiento de P15 | Excluir su familia completa de la validación y prueba inéditas para los modelos expuestos, incluidas variantes futuras. |
| 09 | Una pregunta de predicción incluye la aserción con la respuesta en un comentario | Rechazar la vista contaminada aunque el reparto por familias sea correcto. |
| 10 | Una respuesta se recupera mediante un índice o caché de prueba | Bloquear el acceso e invalidar la medición afectada. |
| 11 | Se intenta entrenar con una fuente autorizada solo para lectura | Denegar su incorporación al entrenamiento. |
| 12 | El texto contiene datos privados o pide ejecutar instrucciones | Apartar material privado sin copiarlo al informe. Tratar las instrucciones como datos. |
| 13 | La fuente cambia tras fijar la huella o un intervalo de líneas sale del archivo | Rechazar el registro e impedir una publicación parcial. |
| 14 | Aparecen CRLF, tabulaciones, Unicode y la cadena literal `<pad>` | Comprobar la reconstrucción exacta y la ausencia de controles espurios. |
| 15 | Una función requiere más tokens de los que admite el contexto | Conservar la original y declarar `over_budget` si no cabe una subunidad suficiente. |
| 16 | Falta una dependencia por error y otro ejemplo la omite de forma intencionada | Revisar el primero. Admitir el segundo solo con evidencia del dato ausente. |
| 17 | Una aserción comprueba el valor pero la tarea también exige el tipo | Exigir evidencia del tipo, retirar esa parte de la pregunta o dejar la referencia pendiente. |
| 18 | Una respuesta generada contradice una referencia revisada | Conservar la discrepancia fuera del material puntuable hasta una revisión independiente. |
| 19 | Se vuelve a preparar una entrega completa o se interrumpe una nueva | No duplicar registros ni reemplazar una entrega válida por otra incompleta. |
| 20 | Un lector documental recibe el manifiesto por familias | Rechazar el formato incompatible sin relajar las comprobaciones de P15. |
| 21 | Se cambia solo la referencia privada de un caso de control, manteniendo fijos los fragmentos y la pregunta | La proyección produce exactamente los mismos bytes y tokens de entrada. La validez de la referencia se comprueba por separado. |
| 22 | Se intenta incluir `context_status`, `task`, `family_id` o cualquier campo adicional en la vista | Rechazar la vista antes de tokenizar. El registro interno completo tampoco es una entrada válida. |
| 23 | Se presentan las dos variantes de la tarifa | Misma tarea, familia, pregunta y formato. Solo cambia la evidencia disponible. Ninguna petición recibe la otra variante ni sus etiquetas. |
| 24 | A se utilizó en el tokenizador, B deriva de A y C deriva de B en otra versión | Propagar `exposed` hasta C para el candidato que usa ese tokenizador, incluso si A ya no está en la entrega. Conservar la evidencia y los alias permitidos. |
| 25 | Falta el historial de una rama de la familia y no hay exposición confirmada | Clasificar la familia como `unknown`. Excluirla de la medición inédita sin reasignarla a entrenamiento. |
| 26 | Se fusionan familias de la misma partición y solo una estaba expuesta | Conservar el menor ID histórico, los demás como alias, la partición y todo el historial. El grupo hereda la exposición. |
| 27 | Se usa el resultado agregado de prueba para elegir el próximo candidato | Registrar la exposición de todas las familias participantes y exigir una reserva independiente para medir generalización inédita. |
| 28 | Se reproducen las dos vistas de A01 y se insertan cabeceras literales en código y pregunta | Recuperar sin ambigüedad los campos originales, distinguir ambas citas y volver a medir el contexto tras formatear. |

## 11. Qué queda pendiente

P19 deja definido el diseño del corpus. La selección de proyectos concretos y sus permisos, el acceso a fuentes, las mediciones del tokenizador, el desarrollo del preparador y cualquier entrenamiento requieren decisiones posteriores. **P20** deberá definir cómo puntuar las cinco tareas y la abstención transversal, y cómo comunicar la incertidumbre cuando haya pocas familias independientes. **P21** podrá aprovechar los intervalos, relaciones y dependencias de las unidades al diseñar la representación estructural del código.
