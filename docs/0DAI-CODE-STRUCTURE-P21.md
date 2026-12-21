# 0DAI · P21 · Representación estructural de código Python

**Versión 1.1 · Especificación de diseño.** Ante `return total` interesa poder señalar qué asignaciones podrían determinar `total`, qué condición las separa y dónde están las líneas que lo demuestran. Esta ficha define una representación local para responder a esas preguntas sobre el texto visible. La primera entrega futura se podrá comprobar sin entrenar una red.

**Orden propuesto.** Primero validar la correspondencia entre texto, sintaxis, ámbitos y dependencias. Después medir cobertura y coste. Solo entonces comparar un candidato que utilice la estructura con un control de texto bajo [P20](0DAI-EVALUATION-P20.md). La incorporación de una capa neuronal sería un experimento posterior. El núcleo, los pesos y el vocabulario de [P15](0DAI-BASELINE-P15.md) permanecen intactos.

## 1. Qué información puede entrar

[El esquema 2.0 de P19](0DAI-CODE-CORPUS-P19.md) separa las unidades originales, las vistas y las referencias privadas. P21 necesita dos recorridos con permisos distintos.

| Recorrido | Material de entrada | Producto y destinatario |
|---|---|---|
| Procedencia y revisión | Inventario autorizado, huellas, versiones, líneas, familias y relaciones comprobadas de P19. | Mapa privado de fragmentos a unidades y artefactos. El preparador controla el reparto y el evaluador verifica las citas. |
| Estructura visible | Exclusivamente la lista ordenada `fragments` de una petición. `prompt` se conserva como texto de la pregunta. | Un grafo local por fragmento de Python y un mapa de posiciones sobre la vista. Cualquier señal futura para el modelo se calcula de este lado. |

Las relaciones `tests`, `documents`, `revises`, `derived_from` y `duplicate_of` de P19 pueden revelar la respuesta. Quedan en el recorrido privado junto con las rutas, revisiones, permisos, etiquetas, partición, historial de exposición, solución y evidencias del corrector. El analizador visible nunca recibe el archivo completo si solo se autorizó mostrar una función. Los números de línea comienzan en 1 dentro de cada fragmento.

**Invariante de aislamiento.** Con los mismos fragmentos en el mismo orden y el mismo perfil, cambiar cualquier registro privado deja idénticos los grafos visibles y las señales derivadas. Si solo cambia la pregunta, permanecen los grafos por fragmento y se recalcula la alineación con la nueva entrada. Una vista solo puede recuperar representaciones autorizadas de esa misma vista. La existencia de una caché no concede acceso.

## 2. Recorrido de los bytes a las líneas

1. **Fijar la entrada.** Comprobar la vista de P19. Exigir cadenas UTF-8 reversibles, conservar espacios, tabulaciones, comentarios y finales de línea. No normalizar Unicode ni añadir una envoltura para que un fragmento encaje en la gramática. En el primer perfil se admiten LF y CRLF. Otras codificaciones o finales de línea requieren otro perfil.
2. **Formar el texto.** Usar [`format_code_view`](../engine/data/code_view.py) con la plantilla de [P19-2.1](0DAI-CODE-CORPUS-P19.md). `fragment_spans` y `prompt_span` delimitan los textos originales en bytes UTF-8 de la entrada. Los huecos son las cabeceras y los LF añadidos. Comprobar la reconstrucción exacta antes de tokenizar. Analizar únicamente el contenido original de cada fragmento.
3. **Analizar por separado.** Para el perfil inicial usar la gramática de CPython 3.13, `ast.parse` en modo `exec` sin optimizaciones, sobre cada fragmento como dato. El modo admite sentencias de módulo. Nunca ejecutar el texto, importar el proyecto representado, expandir sus dependencias ni evaluar expresiones. Una definición homónima de otra versión vive en otro fragmento.
4. **Conservar dos vistas complementarias.** El árbol de sintaxis abstracta (AST) representa construcciones y su jerarquía. Los bytes originales y la tabla de líneas conservan detalles como comentarios y sangría. Reconstruir las citas mediante cortes de los bytes originales. Volver a imprimir un AST puede alterar el texto.
5. **Construir y comprobar.** Crear ámbitos, símbolos y relaciones de control y datos dentro del subconjunto admitido. Verificar los extremos de cada relación, las posiciones y los límites antes de publicar el resultado. Declarar la cobertura disponible y separar toda incidencia de la entrada del modelo.

### Convenciones de posición

| Coordenada | Convención del piloto |
|---|---|
| Fragmento | Índice local desde 0 en el orden de la vista. Dos copias idénticas ocupan posiciones distintas. |
| Línea | Desde 1. Los intervalos de líneas de P17 y P19 incluyen ambos extremos. |
| Columna AST | Desde 0, en bytes UTF-8 de la línea. La columna final queda fuera del intervalo. Una tabulación ocupa un byte. |
| Intervalo de bytes | `[start, end)` relativo al fragmento. Exigir `0 ≤ start < end ≤ longitud` para una ocurrencia con texto. |
| Posición en la entrada | Sumar a los dos extremos locales el inicio de `fragment_spans[index]`. Verificar que el corte coincide byte a byte con el local. |
| Token BPE | Índice desde 0 en la secuencia completa. El intervalo de un token puede cubrir partes de varios elementos. |

Construir `line_start` con 0 y la posición posterior a cada LF. En CRLF el CR y el LF cuentan juntos como dos bytes originales. Para una posición AST, `byte = line_start[línea − 1] + columna`. Validar que la columna pertenece a su línea y que los límites de un nodo con texto caen en fronteras UTF-8. Las líneas inclusivas de una cita se obtienen localizando `start` y `end − 1`. Un final exclusivo al inicio de otra línea no incluye esa nueva línea.

Si un recorrido léxico devuelve columnas en caracteres, convertir el prefijo de cada línea a UTF-8 antes de sumar. Los nodos sintéticos, la raíz y los elementos sin ubicación propia no reciben posiciones inventadas. Un operador como `Mult` identifica una operación en el árbol. Para citar el signo exacto se necesitaría una correspondencia léxica comprobada. En su ausencia se cita la expresión situada.

Para una extracción contigua de líneas completas, la línea de origen es `first + línea_local − 1`. Verificarla contra `last`, la huella y la revisión del artefacto. Para recortes o composiciones exigir un mapa explícito por intervalo. Si no está disponible, impedir la cita al original. Una referencia de evaluación siempre se resuelve en privado.

## 3. Registros y relaciones del grafo

Cada grafo es un contenido versionado de un `Artifact` según [P17](0DAI-CONTRACTS-P17.md). La siguiente tabla especifica su contenido lógico. Los ID locales empiezan de nuevo en cada fragmento. No se crean contratos adicionales en P17.

| Registro | Campos mínimos | Regla de identidad |
|---|---|---|
| Cabecera técnica | `format_version`, `python_version`, `extractor_version` y `profile` como cadenas, `fragment_index` como entero, `status` como cadena | Fija gramática y reglas. Las huellas de procedencia y el dictamen de admisión se guardan en el inventario privado. |
| Nodo sintáctico | `id`, `kind`, `field?`, `index?`, `span?`, `scope_id`, `attributes` | Una ocurrencia en el AST. `field` identifica la rama del padre y `index` la posición si es una lista. `span` contiene los dos límites locales en bytes. |
| Ámbito | `id`, `kind`, `owner_id`, `parent_id?` | Un módulo por fragmento y un ámbito para cada cuerpo de función y clase admitido. El padre de anidación se distingue del camino de búsqueda de nombres. |
| Símbolo | `id`, `scope_id`, `name` | Un nombre ligado en un ámbito. Conservar su grafía en el texto y su nombre interpretado por el parser. |
| Punto de control | `id`, `owner_id`, `kind`, `node_id?` | Entrada, instrucción, decisión o salida de una misma función. Las entradas y salidas sintéticas carecen de línea propia. |
| Relación | `kind`, `from_id`, `to_id` | Extremos tipados y existentes dentro del mismo fragmento. Una arista idéntica se registra una sola vez. |
| Incidencia | `code`, `node_id?`, `span?` | Motivo técnico para revisión. No aporta variables predictoras ni etiquetas de respuesta. |

Los ID son cadenas locales con prefijos distintos por tipo de registro y numeración desde 0. `index` es un entero no negativo. `attributes` es un objeto con los nombres de operador y de contexto presentes, por ejemplo `{"op":"Mult"}` o `{"ctx":"Load"}`. Los literales conservan el intervalo del texto que los originó. Los nodos de definición se asocian al ámbito contenedor y los parámetros y el cuerpo al ámbito de la función. Cada raíz de módulo se vincula al ámbito del fragmento. Enumerar los nodos en preorden, por el orden de campos de la gramática fijada y por índice dentro de cada lista. Omitir valores opcionales ausentes. Para operadores y contextos usar su clase como atributo del nodo que los contiene. No usar la dirección del objeto del parser como identidad. Emitir ámbitos por orden de aparición, símbolos ordenados por número de ámbito y nombre en UTF-8, puntos de control por función y orden léxico, y relaciones por `(kind, from_id, to_id)`. Resolver empates por la ruta de campos e índices. Serializar como JSON UTF-8 con claves ordenadas, caracteres Unicode sin escape salvo los requeridos por JSON, separadores sin espacios y un LF final. Excluir las marcas de tiempo del contenido comparado.

| Relación | Dirección | Qué significa |
|---|---|---|
| `contains` | Nodo padre → hijo AST | Pertenencia sintáctica directa. Solo la raíz carece de padre. |
| `declares` | Definición de función o clase → símbolo del ámbito contenedor | El nombre queda ligado en el ámbito en que se define. |
| `reads` | Ocurrencia `Name(Load)` → símbolo | Lectura con vínculo léxico conocido. |
| `writes` | Parámetro `arg` o destino `Name(Store)` → símbolo | Definición que puede aportar un valor al flujo local. |
| `next`, `true`, `false`, `returns` | Punto de control → punto de control | Continuación normal, ramas de la decisión y final por retorno. |
| `may_reach` | Ocurrencia de escritura → ocurrencia de lectura | Existe un camino del grafo en que no se ha sustituido esa definición antes de la lectura. |

**Validación.** Las rutas de `contains` deben formar un árbol sin ciclos. Una relación de lectura o escritura apunta a un símbolo del ámbito resuelto. `may_reach` requiere el mismo símbolo y un camino admisible. Cada decisión tiene ambas ramas etiquetadas, incluso si confluyen. Un retorno no continúa por la sentencia siguiente. Validar cada clase de relación por separado. Un árbol sintáctico y un grafo de flujo tienen propiedades distintas.

## 4. Qué se puede deducir de la estructura

### Ámbitos y resolución de nombres

Recoger primero los enlaces de cada bloque y después resolver los usos. Un parámetro y una variable local homónima de otra función son símbolos distintos. Una asignación posterior puede hacer que una lectura anterior se refiera a una variable local todavía sin definir. Conservar el vínculo léxico y registrar la posible ausencia de valor. No buscar entonces un valor en otra función.

El nombre de una función o clase pertenece al ámbito que contiene la definición. El cuerpo abre otro ámbito. En un método ordinario los nombres sin calificar no se resuelven como atributos de la clase por compartir grafía. `obj.total` tampoco acredita que exista un símbolo local llamado `total`. Registrar los nodos de atributo sin inventar el receptor, el tipo dinámico ni el destino de una llamada.

### Flujo de control y datos

El primer perfil de flujo cubre cuerpos de funciones ordinarias con parámetros simples, asignaciones a un nombre, `if` con o sin `else`, `pass` y `return`. Admite expresiones con nombres, constantes, aritmética elemental y comparaciones simples. Representar el orden de evaluación de la expresión anterior a la escritura. Solo se describen caminos normales dentro de cada función. Los tipos, excepciones, efectos externos y la viabilidad real de cada camino requieren evidencias adicionales.

1. Crear una entrada con las definiciones de los parámetros y una salida común. La caída al final llega a la salida sin fabricar un `return` situado.
2. Para `if`, evaluar primero la condición y enlazar los dos posibles destinos. Si falta `else`, la rama falsa llega a la continuación. Unir únicamente las ramas que pueden continuar.
3. Para cada símbolo local conservar el conjunto de escrituras que pueden llegar al punto actual. En una unión tomar la unión de los conjuntos predecesores y conservar aparte si existe una ruta sin definición.
4. Cada lectura recibe una arista `may_reach` por definición candidata. Una asignación simple sustituye el conjunto de su destino después de leer el lado derecho. En `n = n + 1` la lectura pertenece al estado anterior a la escritura.
5. Si un camino no tiene definición, registrar esa posibilidad aunque otro sí la tenga. Una lectura sin vínculo confirmado carece de destino inventado. Una decisión de abstenerse le corresponde al modelo y se corrige con P20.

Para el módulo y las clases limitarse a las declaraciones y vínculos léxicos demostrables. La sintaxis de clases y métodos se conserva aunque solo se pueda calcular flujo dentro de algunos métodos. Las llamadas, importaciones, decoradores, valores por defecto, ámbitos anidados complejos, comprensiones, `global`, `nonlocal`, patrones, generadores, bucles y control excepcional pueden necesitar reglas adicionales. Cuando estén fuera del perfil, conservar la sintaxis disponible y marcar el nivel afectado como parcial. No simular una iteración, resolver imports en disco ni deducir efectos de llamadas. Las dependencias entre fragmentos quedan pendientes aunque compartan nombres. La relación entre dos versiones se evalúa usando su orden visible, sin mezclar sus símbolos.

## 5. Tres ejemplos para el futuro extractor

Los textos de control son públicos y están reservados para comprobar el preparador. Los objetos JSON son casos de aceptación con resultados parciales esperados. No son artefactos reales del piloto. Los saltos y tabulaciones se interpretan al decodificar cada cadena JSON.

### Una expresión y su cita

El primer fragmento reproduce U1 de P19. Tiene 31 bytes. El LF final queda fuera del intervalo de la definición. El recorrido omite como nodos independientes los marcadores de operador y de lectura.

```json
{
  "source": "def doble(n):\n    return n * 2\n",
  "line_start": [0, 14, 31],
  "occurrences": [
    ["n0", "Module", null],
    ["n1", "FunctionDef", [0, 30]],
    ["n2", "arguments", null],
    ["n3", "arg", [10, 11]],
    ["n4", "Return", [18, 30]],
    ["n5", "BinOp", [25, 30]],
    ["n6", "Name", [25, 26]],
    ["n7", "Constant", [29, 30]]
  ],
  "expected_edges": [
    ["contains", "n4", "n5"],
    ["contains", "n5", "n6"],
    ["writes", "n3", "s1"],
    ["reads", "n6", "s1"],
    ["may_reach", "n3", "n6"]
  ],
  "counts": [1, 0, 0, 0, 1, 0, 0, 1, 1, 1, 1, 0]
}
```

El símbolo `s0` corresponde a `doble` en el módulo y `s1` a `n` en la función. `n5` representa la multiplicación, con operador `Mult`. El corte `[25, 30)` recupera `n * 2` y se traduce a la línea local 2. En la entrada de P19-2.1 la cabecera `| F0\n` ocupa `[0, 5)` y el fragmento `[5, 36)`. La multiplicación ocupa `[30, 35)`. El LF separador ocupa `[36, 37)` y la cabecera `| P\n` ocupa `[37, 41)`. La pregunta empieza en el byte 41. El grafo no conoce la llamada de la pregunta ni el valor 6 de la referencia. La aserción U2 permanece fuera de la vista.

### Dos definiciones que llegan al mismo retorno

```json
{
  "source": "def ajuste(n):\r\n    total = n\r\n    if n < 0:\r\n        total = 0\r\n    return total\r\n",
  "line_start": [0, 16, 31, 46, 65, 83],
  "condition": [38, 43],
  "writes_total": [[20, 25], [54, 59]],
  "read_total": [76, 81],
  "reaching_lines": [2, 4],
  "counts": [1, 0, 2, 1, 1, 0, 1, 0, 3, 3, 4, 1]
}
```

```text
entrada → línea 2 → decisión de la línea 3
                        ├─ true  → línea 4 → línea 5 → salida
                        └─ false ──────────→ línea 5 → salida
```

La línea 5 y la salida son puntos únicos compartidos por ambas ramas. La escritura de la línea 4 reemplaza a la de la línea 2 solo en la rama verdadera. La lectura de `total` en la línea 5 admite ambas definiciones. Las otras dos relaciones `may_reach` enlazan el parámetro `n` con sus lecturas en las líneas 2 y 3. Una prueba de control elimina la asignación inicial. El camino falso pasa entonces a carecer de definición y debe registrarse esa posibilidad.

### Unicode, tabulación y CRLF

```json
{
  "source": "def eco(ñ):\r\n\treturn ñ + 1\r\n",
  "line_start": [0, 14, 30],
  "parameter": [8, 10],
  "read": [22, 24],
  "expression": [22, 28],
  "counts": [1, 0, 0, 0, 1, 0, 0, 1, 1, 1, 1, 0]
}
```

En la segunda línea el AST sitúa la lectura de `ñ` entre las columnas 8 y 10. Al sumar 14 se obtiene `[22, 24)`. Los bytes son `c3 b1`. La tabulación inicial cuenta como un byte con independencia del ancho que use el editor. Cambiar CRLF por LF desplazaría las posiciones y alteraría la huella.

## 6. Alineación entre estructura y tokens

[`ODAITokenizer.encode`](../core/language/tokenizer.py) devuelve una lista de ID de BPE de bytes. La API actual de 0DAI no entrega intervalos. Para el piloto se propone un adaptador de lectura que deje intactos el vocabulario, los ID y el tokenizador guardado.

1. Obtener la codificación de la entrada completa con el tokenizador congelado y conservar los ID exactos. Comprobar la reconstrucción completa de P19. Tokenizar cada nodo por separado podría cambiar las fusiones en los bordes.
2. Para cada token ordinario recuperar los bytes de su pieza mediante la correspondencia inversa de ByteLevel de esa versión, antes de decodificar Unicode. Acumular sus longitudes desde 0 y exigir que la concatenación de piezas reproduzca los bytes de entrada. Comprobar que los ID coinciden con `encode`. Una pieza aislada puede contener solo parte de un carácter.
3. Separar controles añadidos explícitamente de las piezas de texto. Un control carece de intervalo de origen y el relleno se excluye. Si un literal del código como `<pad>` se transforma en un control, bloquear la vista según P19. Nunca corregir el problema reasignando ID durante la evaluación.
4. Vincular un token `[a, b)` y un nodo trasladado a `[c, d)` en la misma entrada cuando `max(a, c) < min(b, d)`. Guardar la intersección exacta. Admitir varias relaciones por token y por nodo. No asignar una línea de fuente a la pregunta, los controles, las cabeceras o los separadores añadidos.
5. Conservar en privado los intervalos que enlazan fragmento y origen. Para una cita, resolver primero el fragmento y las líneas visibles y después el mapa al artefacto. El criterio de corrección lo fija P20. Compartir un token con la respuesta correcta no basta para justificarla.

**Comprobación de borde.** Si `eco` es F0 con la cabecera `| F0\n`, la lectura local `[22, 24)` de `ñ` ocupa `[27, 29)` en la entrada. Dos piezas hipotéticas `[27, 28)` y `[28, 29)` se asocian a esa lectura. Una pieza que empiece en 29 no la toca. Usar siempre el desplazamiento calculado porque el marcador y el índice pueden variar de longitud. Este ejemplo no presupone una segmentación concreta del tokenizador de P15.

## 7. Encaje en el Transformer y causalidad

En [`LanguageEmbeddings.forward`](../core/language/embeddings.py) se suman los vectores de token y posición. [`forward_features`](../core/language/model.py) aplica los bloques y la normalización. [`CausalSelfAttention.forward`](../core/language/attention.py) enmascara las posiciones futuras. La proyección de salida comparte los pesos del embedding de tokens.

| Tensor en una ventana completa de entrenamiento de P15 | `base` | `large` |
|---|---|---|
| ID y objetivos desplazados | `[4, 256]` | `[4, 256]` |
| Representación contextual | `[4, 256, 128]` | `[4, 256, 192]` |
| Consulta por cabeza | `[4, 4, 256, 32]` | `[4, 6, 256, 32]` |
| Logits | `[4, 256, 8192]` | `[4, 256, 8192]` |

### Límite causal

La máscara triangular impide atender a tokens posteriores. Si un vector asociado al primer token ya describe un `return` que aparece al final del documento, ese dato ha entrado antes de la máscara. Por ese motivo el entrenamiento documental de [`DocumentLanguageDataset`](../core/language/dataset.py) conserva su recorrido textual. P21 no añade un AST del documento completo a sus ventanas.

En una futura tarea supervisada con pregunta delimitada, llamar `P` a la longitud tokenizada del prefijo visible, incluidos los controles explícitos. Procesar la vista y congelar sus ID antes de unir los ID de la respuesta. Verificar los límites sin volver a fusionar piezas entre pregunta y respuesta. Con `1 ≤ P ≤ 160` y una reserva máxima de 96 según P20, toda la secuencia cabe en 256 posiciones. Conservar el límite por fila si hay relleno a la derecha.

La señal estructural solo estará disponible en la posición `P − 1`, que predice el primer token de respuesta. Las posiciones posteriores podrán atender a ella. Excluir de la pérdida supervisada los objetivos del prefijo y del relleno mediante `-100`. El objetivo en `P − 1` ya es el primer token de respuesta. Si `P = 37` y hay tres tokens de respuesta, puntúan las posiciones de logits 36, 37 y 38. Nunca analizar la solución, el sufijo futuro ni la continuación generada para construir la señal fija.

### Experimento propuesto tras validar el extractor

La primera comparación utilizaría un resumen pequeño del grafo. Permite aislar el valor de la estructura y medir el coste antes de elegir una red para grafos. Los doce recuentos se suman sobre los fragmentos de una vista, en el orden de la tabla. Los vectores `counts` de los tres ejemplos son resultados esperados antes de transformar los recuentos.

| Índices desde 0 | Contenido en orden |
|---|---|
| 0–3 | Nodos `FunctionDef`, `ClassDef`, `Assign`, `If`. |
| 4–7 | Nodos `Return`, `Call`, `Compare`, `BinOp`. |
| 8–11 | Aristas `reads`, `writes`, `may_reach` y número de lecturas con más de una escritura candidata distinta. |

Para cada recuento `k` usar `k / (1 + k)`. En la fórmula siguiente `B` designa el tamaño del lote. El vector `g` de forma `[B, 12]` se proyectaría mediante una matriz `W` de forma `[12, d_model]` sin sesgo e inicializada a cero. Añadir `gW` únicamente al vector de la última posición del prefijo, antes del dropout. Con `W = 0` y el modelo en evaluación se debe reproducir el control con los mismos pesos e ID. Verificar también que la proyección recibe gradiente en una muestra con recuentos no nulos y pérdida sobre la respuesta.

| Variante futura | Señal que llega a la proyección | Pregunta |
|---|---|---|
| Texto original | Ruta de referencia sin proyección. | ¿Qué permite el texto por sí solo? |
| Control de capacidad | Mismo tamaño de matriz, vector constante de unos en la frontera. | ¿Ayuda disponer de un ajuste aprendido en la frontera sin información del código? |
| Sintaxis | Primeros ocho valores transformados, cuatro ceros finales. | ¿Qué aportan los tipos de construcción? |
| Sintaxis y flujo | Los doce valores transformados. | ¿Qué aportan además los enlaces locales de lectura, escritura y flujo? |

El resumen pierde la identidad de los extremos y el orden exacto. `n * 2` y `n + 2` pueden producir los mismos doce recuentos aunque el AST distinga `Mult` de `Add`. Conservar ese par como control de limitaciones. Para concluir que el modelo usa relaciones concretas harían falta pruebas adicionales que varíen esas relaciones manteniendo constantes los recuentos y una representación que preserve los extremos.

Comparar sobre las mismas parejas, con igual inicialización de los parámetros compartidos, datos, presupuesto, semillas y política de inferencia. Las variantes de diagnóstico se estudian en validación. Fijar una única comparación principal antes de abrir la reserva de P20. Si solo se dispone de sintaxis parcial, no sustituir por ceros las relaciones desconocidas para la variante de flujo. Informar de cobertura sobre el inventario original y de resultados sobre la intersección común.

## 8. Límites, recursos y recuperación

### Estados de extracción

| Estado técnico | Uso permitido en la propuesta |
|---|---|
| `ready` | Extracción íntegra para el perfil solicitado, con extremos y posiciones comprobados. No implica que la pregunta sea resoluble. |
| `partial` | Sintaxis válida y alguna relación fuera del subconjunto. Declarar por fragmento qué capas se han verificado. Solo se puede usar un perfil cuyas capas estén completas. |
| `unsupported` | Gramática o formato para los que no se dispone siquiera de una capa de sintaxis compatible. Conservar el motivo y contabilizar la exclusión. |
| `parse_error` | El fragmento no se puede analizar tal como se muestra. Revisar la extracción y la versión de Python. No añadir líneas invisibles para completar el árbol. |
| `over_budget` | Exceso de bytes, profundidad, nodos, aristas, tiempo, memoria o posiciones. Detener la extracción afectada y registrar el límite. |
| `invalid` | Huella incorrecta, mapa incompatible, extremos ausentes o estructura inconsistente. Bloquear la publicación del derivado y revisar los resultados que dependan de él. |

El estado técnico pertenece al preparador. Es independiente del `context_status` de P19. Por ejemplo, las dos variantes de la tarifa pueden tener una sintaxis perfectamente válida y requerir respuestas diferentes. El piloto de flujo exige que todos los fragmentos tengan la capa requerida. Una referencia contradictoria, un error del extractor y una abstención del modelo se contabilizan por separado.

**Presupuesto propuesto para controles sintéticos.** Antes del análisis, limitar la vista a 16 fragmentos y 64 KiB de texto UTF-8 en total, incluida la pregunta. Por vista limitar el recorrido a 4.096 nodos AST, 128 niveles de anidación y 16.384 relaciones, incluidas las de alineación si se materializan. La raíz cuenta como nivel 1. Comprobar los límites al añadir cada elemento, antes de construir todas las combinaciones posibles. Para texto externo, el futuro analizador deberá ejecutarse en un proceso aislado con tiempo y memoria limitados desde el inicio. La comprobación de profundidad después del análisis no protege por sí sola al parser. Si el entorno no puede aplicar los límites autorizados, no iniciar el trabajo.

### Coste que puede calcularse y coste que habrá que medir

La proyección añadiría `12 × 128 = 1.536` parámetros a `base` y `12 × 192 = 2.304` a `large`. En FP32 ocuparían 6 KiB y 9 KiB respectivamente solo en pesos. El vector de entrada de cuatro ejemplos en FP32 ocuparía `4 × 12 × 4 = 192` bytes. Estas cifras excluyen gradientes, optimizador, activaciones, AST y sobrecoste del proceso. Conservar relaciones como listas de extremos evita exigir una matriz densa entre todos los nodos.

| Entorno de P18 | Comprobación pendiente antes de elegir un perfil |
|---|---|
| Mac M1, 16 GB | Empezar por extracción y referencias sintéticas en CPU. Medir bytes, tiempos y memoria residente. Para una comparación en MPS registrar el dispositivo efectivo y la memoria unificada sin duplicarla. |
| PC, 64 GB y RTX 5070 | Medir por separado CPU, RAM, memoria de vídeo disponible y coste de transferencia. La compatibilidad CUDA del proyecto está pendiente de comprobación. |

Registrar tiempos de análisis, construcción, alineación e inferencia por separado y el tiempo total de petición de P20. Informar de medianas, percentil 95, pico de memoria, tamaño de representaciones, porcentaje de alineación exacta y exclusiones por motivo. Distinguir caché fría y caliente. Activar otro dispositivo o degradar la variante exige una decisión explícita conforme a [P18](0DAI-AUTONOMY-P18.md).

### Identidad y compatibilidad

El inventario privado vincula la extracción con las huellas de la vista, el perfil, la gramática, la implementación, la versión del formato y el alcance autorizado. La alineación añade la identidad del tokenizador y de la plantilla. Serializar los fragmentos como lista ordenada con límites inequívocos al calcular la clave. La misma concatenación de texto puede proceder de cortes distintos. Separar cachés por proyecto, partición y finalidad. Una revisión de permisos puede invalidar su uso aunque no cambien los bytes.

Un derivado nuevo se prepara en un destino independiente y se publica solo después de comprobar integridad y permisos. Una interrupción deja disponible la versión anterior. Registrar incidencias y reintentos según P17 y P18. No reutilizar un archivo por compartir nombre. La retirada de una fuente obliga a localizar también las estructuras y los mapas derivados.

Añadir `W` alteraría el conjunto de parámetros. Ese candidato necesitaría una identidad de arquitectura, configuración, checkpoints y estado de optimizador propios, con carga estricta. Una futura inicialización desde pesos propios de 0DAI exigiría un adaptador aprobado y la prueba de equivalencia con proyección nula. La carga debe informar de toda clave incompatible. La recuperación consistiría en seleccionar el modelo y lector anteriores, conservados sin migración. No se modifica la interfaz de `BaseNetwork`, `LanguageConfig`, `Trainer` ni `DocumentStore` en esta fase.

## 9. Casos de aceptación y orden de implementación

| ID | Entrada o cambio | Resultado que deberá comprobarse |
|---|---|---|
| S01 | U1 de `doble` | Reproducir el preorden, los intervalos, los vínculos esperados y la cita de la línea 2. |
| S02 | Las dos ramas de `ajuste` | Obtener exactamente dos escrituras candidatas para la lectura final y cuatro aristas `may_reach` en total. |
| S03 | Se elimina la asignación inicial de `total` | Conservar la definición de la rama verdadera y la ruta sin definición de la falsa. |
| S04 | Dos funciones o dos versiones con un nombre idéntico | Crear símbolos independientes. Cero aristas de flujo entre sus cuerpos. |
| S05 | Asignación `n = n + 1` con parámetro `n` | La lectura del lado derecho depende del parámetro. La nueva escritura afecta a las lecturas posteriores. |
| S06 | `eco` con CRLF, tabulación y `ñ` | Reproducir los bytes y coordenadas del ejemplo. Las dos piezas hipotéticas se relacionan con una lectura. |
| S07 | Una pieza cruza el final de un fragmento | Registrar solo la intersección real con el nodo. Ninguna cita invade la pregunta. |
| S08 | Se cambia la solución, la ruta, U2 o el estado privado sin cambiar la vista | Obtener exactamente las mismas entradas y estructuras visibles. Revalidar los permisos en privado. |
| S09 | Un fragmento requiere un decorador, una importación o un bucle | Conservar la sintaxis que proceda y declarar la cobertura parcial. No ejecutar el material. |
| S10 | Fragmento incompleto, profundidad excesiva o extremo inexistente | Distinguir `parse_error`, `over_budget` e `invalid`. Impedir una representación supuestamente completa. |
| S11 | Dos extracciones independientes con el mismo perfil | Igualdad de registros deterministas y huellas. Cambiar gramática o tokenizador invalida el derivado correspondiente. |
| S12 | Mismo prefijo y dos respuestas de entrenamiento distintas | Mismas señales estructurales y mismos logits hasta `P − 1` inclusive en evaluación determinista. |
| S13 | Cambia una línea posterior al token observado en modelado documental | Los logits del prefijo de ID común permanecen iguales. Ningún AST completo alimenta esa ruta. |
| S14 | Proyección nula y después una actualización controlada | Igualdad inicial con el control, gradiente finito y no nulo de la proyección en el caso previsto, pesos de entrada y salida compartidos. |
| S15 | Entrada de 160 posiciones más reserva de 96 y después una posición adicional | Admitir el límite exacto. Marcar el segundo caso fuera de presupuesto para todos los sistemas de la comparación. |
| S16 | Se sustituye multiplicación por suma en `doble` | Cambia la clase de operador, se conservan los doce recuentos y se revisa el resultado esperado bajo P20. |
| S17 | Se interrumpe una publicación o se revoca un permiso | Conservar el original, bloquear derivados sin validar y aplicar la recuperación o retirada autorizada. |

**Primer hito futuro.** Validar S01–S11 y S16–S17 con material sintético, comprobar las posiciones y medir cobertura sin tocar el modelo. Antes de entrenar cualquier candidato, comprobar el límite de S15 y la causalidad de la ruta documental de S13. S12 y S14 exigen una variante experimental autorizada. Solo después tendría sentido medir si la estructura mejora las cinco tareas de P20. Ninguno de estos ensayos queda ejecutado por publicar esta especificación.
