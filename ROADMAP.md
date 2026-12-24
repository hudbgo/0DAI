# 0DAI · Hoja de ruta

**Objetivo.** Construir una IA propia que convierta documentación y evidencias técnicas en conclusiones que Hugo pueda comprobar. Un núcleo común dará servicio a dos especializaciones independientes de ciberseguridad. El desarrollo se organiza por capacidades demostradas, sin plazos fijos ni una cifra obligatoria de redes neuronales.

> **Para continuar desde cualquier equipo:** lee primero [AGENTS.md](AGENTS.md) y luego este documento. El primero regula permisos y forma de trabajo. Este archivo conserva el rumbo, el punto de reanudación y los criterios para avanzar. Leerlo o subirlo al repositorio no autoriza a implementar nada.

**Ruta rápida** · Fundamentos → modelo de lenguaje → corpus y evaluación → [ampliación y validación de C6](#ampliación-de-c6) → contratos y casos sintéticos de P21 → integración de respuestas con fuentes, memoria y razonamiento → dos especializaciones → entrega reproducible.

## Dónde retomar el trabajo

| Campo | Estado al 24 de diciembre de 2026 |
|---|---|
| Prioridad actual | **C6-OPT**. Terminar la medición del entrenador antes de continuar la [ampliación de C6](#ampliación-de-c6). El siguiente ensayo requiere autorización. |
| Referencia histórica comprobada en archivos | CPython v1, P15 documentada en P16. El ZIP de referencia identifica la revisión `8511643cddca47d3e08cfd1b769d2f3a1359d680`. |
| Avance posterior comunicado | Hugo informó del cierre de la auditoría hasta P21. Los documentos P17–P21 no están en ese ZIP. Hay que contrastarlos con la copia de trabajo antes de usarlos. |
| P21 · pausado hasta cerrar y validar C6 | Validar con datos sintéticos los casos **S01–S11 y S16–S17** de P21. Son 13 casos. Su significado y sus resultados esperados deben salir del contrato original. |
| Decisión pendiente | Hugo revisa el alcance y las pruebas antes de autorizar una implementación. No hay un P22 aprobado en esta referencia ni autorización para crear un extractor. |
| Límites de esta tarea | Preservar el corpus, los pesos y las pruebas de P15. No descargar datos, entrenar, editar ni cambiar Git durante la inspección. |

### Si Hugo escribe «continúa»

1. **Sitúate en la copia correcta.** Identifica raíz, rama, revisión y cambios locales en solo lectura. Comprueba qué instrucciones se han cargado y busca decisiones más recientes. No asumas que la rama se llama `main` ni que dos equipos tienen el mismo contenido.
2. **Localiza la evidencia.** Mientras siga abierta la ampliación, contrasta el estado de C6-OPT y las [condiciones para retomar P21](#condiciones-para-retomar-p21) con los informes disponibles. Una vez cumplidas, busca P21, su contrato y los identificadores de los casos en documentos, código y pruebas. Si ya hay resultados, verifica qué cubren. Una auditoría documental cerrada y una validación ejecutada son hitos distintos.
3. **Si falta el contrato**, di qué documento o revisión falta y pide localizarlo. No deduzcas los casos por el nombre, no inventes una fase ni vuelvas al paso 8 por defecto. Si existe un cierre posterior verificable, usa ese cierre y señala qué parte de este resumen ha quedado antigua. Si dos documentos vigentes se contradicen sobre el alcance, presenta la discrepancia antes de proponer código.
4. **Si el objetivo sigue abierto**, presenta un único plan breve con rutas exactas, criterio de éxito, prueba, efectos y forma de deshacer el cambio. Espera la aprobación explícita que exige `AGENTS.md`. El identificador de un plan de trabajo es local a la conversación y no crea un hito del proyecto.

**Primera respuesta útil:** «Estoy en [revisión]. He comprobado [hito y ruta]. Falta [evidencia o capacidad]. Propongo [un cambio o comprobación]. Daremos el paso por cerrado cuando [resultado observable]. Sin cambios».

## Ampliación de C6

**C6-OPT es la prioridad actual. P21 sigue pausado.** Este plan conserva la continuidad de C6 y el orden de las decisiones. Cada ejecución requiere la autorización prevista en [AGENTS.md](AGENTS.md).

### Punto de partida

La [sexta época de C6](docs/0DAI-C6-comparison.md) terminó en el paso 148.698. La [verificación de la ampliación](models/language/technical-25m-v2-24x768-2048/verification.json) documenta la conversión de esos pesos a `init.pt`. La arquitectura ampliada tiene **184.266.240 parámetros**, 24 bloques, dimensión 768, 12 cabezas, capa intermedia de 3.072 unidades, contexto de 2.048 tokens y vocabulario de 16.384. Es la inicialización de la continuación. Las seis épocas corresponden al modelo anterior a la conversión.

La medición parcial de C6-OPT en la RTX 5070 de 12 GB completó los perfiles A y B con BF16, SDPA y recálculo de activaciones. B alcanzó 17.305 objetivos útiles/s con ventanas completas de 2.048 tokens, microlote 2 y acumulación 2. El perfil C, sin recálculo, se detuvo durante la retropropagación por un error de memoria CUDA. El perfil D y el informe final quedaron pendientes. Los pasos de medición fueron desechables.

### Orden de trabajo y dependencias

1. **Cerrar C6-OPT.** La propuesta C6-OPT-R1 sigue pendiente de autorización. Comprobar gradientes y cambios de pesos por grupo de unidades nuevas, descontando el decaimiento de AdamW. Medir el perfil D con las longitudes reales del corpus y la configuración B. Registrar RAM, VRAM, carga de datos, objetivos útiles/s y estimaciones para 500 y 1.000 millones de tokens. Distinguir las mediciones de las proyecciones.
2. **Preparar datos y evaluación.** Partir de `technical-25m-v2` con 25.590.969 tokens de entrenamiento. Planificar una colección autorizada de 500 a 1.000 millones de tokens en español, inglés y código, con procedencia y licencias verificables. Separar por familias antes de ajustar el tokenizador. Reservar problemas inéditos, casos límite y pruebas ocultas. Excluir enunciados, soluciones y variantes de evaluación del entrenamiento y del índice de recuperación. Fijar por adelantado las métricas, umbrales, presupuesto de intentos y tolerancias de regresión.
3. **Decidir vocabulario y preparar el contexto.** Antes del entrenamiento largo, comparar el BPE de 16.384 entradas con una extensión hasta 32.768 ajustada solo con entrenamiento. Medir caracteres por token, fragmentación de identificadores y coste por idioma y en código sobre los mismos textos de validación. Ampliar solo si la mejora justifica el coste. Conservar los ID y pesos compartidos existentes siempre que sea posible, documentar cualquier correspondencia y probar la recarga y la vuelta atrás. Preparar la ampliación de las posiciones aprendidas y medir el coste de atención en la RTX. Registrar el nuevo recuento de parámetros si cambian las tablas.
4. **Continuar el preentrenamiento.** Usar el vocabulario elegido y los pesos ampliados de C6. Incorporar secuencias largas de forma progresiva en la misma continuación, de 2.048 a 4.096 y **8.192 tokens**. Llegar a **16.384** si aporta una ventaja medible y cabe en el presupuesto. En cada longitud comprobar el uso de información distante, el rendimiento y la conservación de capacidades en textos cortos. Guardar los checkpoints anteriores y reanudar desde el último estado compatible.
5. **Integrar memoria externa persistente y recuperación.** La preparación de la búsqueda puede avanzar desde la separación de datos del punto 2. Reutilizar la búsqueda documental, conservar fuente, versión, vigencia y ámbito, y permitir retirar correcciones aprobadas sin reentrenar. Medir recuperación y respuesta por separado, con y sin memoria. Comprobar aislamiento entre casos, citas y abstención cuando falte evidencia.
6. **Ajustar con supervisión.** Sobre el checkpoint seleccionado por validación, combinar instrucciones bilingües, comprensión informática, razonamiento, resolución de problemas y generación y corrección de código funcional. Usar ejemplos propios o permitidos con resultados comprobables. Incluir tareas con evidencia recuperada y tareas que deban resolverse sin ayuda.
7. **Aprender mediante verificación automática.** Validar primero el verificador con soluciones correctas y erróneas conocidas. Evaluar las propuestas de entrenamiento en un entorno aislado autorizado, sin acceso a red ni al anfitrión y con límites de recursos. Usar los resultados para seleccionar ejemplos verificados y corregir fallos recurrentes. Mantener las pruebas finales fuera del ciclo de aprendizaje.
8. **Seleccionar y documentar el núcleo común.** Comparar los checkpoints en validación con entradas y condiciones equivalentes. Medir bits por byte (BPB) sobre textos comunes si cambia el tokenizador. Reservar la prueba final para el candidato seleccionado. Publicar localmente la referencia oficial con su configuración, tokenizador, procedencia, resultados, ejemplos, limitaciones y vía de recuperación una vez demostradas las capacidades acordadas.

### Condiciones para retomar P21

| Capacidad | Evidencia necesaria para cerrar la ampliación |
|---|---|
| Programación y generalización | Resolver **20/20** ejercicios con todos los casos límite. Medir por separado la resolución de ejercicios inéditos de dificultad equivalente con pruebas ocultas y el presupuesto de intentos acordado. |
| Comprensión y razonamiento | Resolver problemas técnicos nuevos con resultados verificables y revisar conclusiones ante evidencias contradictorias. Comparar con C6 de la sexta época. |
| Bilingüismo y coherencia | Evaluar preguntas equivalentes en español e inglés, exactitud por idioma, aciertos en ambos idiomas, coherencia semántica y repeticiones. |
| Contexto y memoria | Demostrar uso de información distante en el contexto alcanzado. Comprobar por separado persistencia, recuperación, retirada de correcciones y separación de casos. |
| Integridad y reproducibilidad | Documentar regresiones, indicios de memorización, coste, aislamiento, versiones y restauración del candidato elegido. |

**P21 solo se retomará cuando la ampliación esté cerrada, las pruebas funcionales cumplan los criterios acordados y la referencia oficial de C6 esté documentada.** Al volver, conservar los 13 casos originales y reutilizar las pruebas ya válidas. Las capacidades comunes de búsqueda, memoria, razonamiento y aprendizaje desarrolladas con C6 se comprobarán en su nuevo ámbito sin repetir entrenamientos que ya hayan demostrado su utilidad.

## Qué queremos tener al final

Hugo podrá seleccionar un caso autorizado, indicar qué fuentes se pueden usar y elegir una especialización. Recibirá una respuesta que separe hechos, fuentes, inferencias, incertidumbre y preguntas abiertas. Podrá inspeccionar el recorrido de cada conclusión, corregirla y repetir la evaluación con la misma versión.

| Parte | Responsabilidad | Qué debe permanecer separado |
|---|---|---|
| Núcleo compartido | Lenguaje y código, conocimiento documental, recuperación, comparación de evidencias, estimación de incertidumbre y evaluación. | La información confidencial de cada caso y las decisiones particulares de cada especialización. |
| Bug bounty autorizado | Ordenar evidencias aportadas por el investigador, contrastar el alcance declarado y preparar borradores de informes con limitaciones y medidas correctivas. | Datos por programa, criterios de entrega y aprobación humana de cualquier comunicación. |
| Investigación de fallos inéditos en laboratorio | Estudiar registros y resultados de experimentos aislados aportados por Hugo, contrastar explicaciones y documentar qué queda por comprobar. | Datos por laboratorio, hipótesis pendientes y conclusiones revisadas. Una anomalía no demuestra por sí sola una vulnerabilidad inédita. |

**Flujo previsto de una consulta.** La interfaz recibe una pregunta y el ámbito autorizado. El núcleo recupera fuentes, elabora una respuesta y comprueba su respaldo. La rama elegida organiza el resultado para revisión. Solo una corrección aceptada puede pasar a memoria persistente. El registro conserva las versiones usadas para poder repetir el caso.

**Decisiones de identidad.** Un repositorio modular. Modelos propios en PyTorch, entrenados desde cero, sin pesos preentrenados ni APIs de IA como parte del producto. Codex ayuda a desarrollar. Hugo decide qué se incorpora. Las cifras de 6, 28 o más módulos, los tamaños de futuros modelos y las familias de arquitecturas exploradas son opciones de investigación. Cada componente nuevo deberá resolver una limitación medida.

## Recorrido de inicio a fin

Las primeras filas reconstruyen lo ya trabajado. Las siguientes marcan el orden recomendado y qué evidencia permite avanzar. **Las etapas futuras son orientativas.** No crean tickets aprobados ni sustituyen contratos posteriores que Hugo haya aceptado.

| Etapa | Resultado que se busca | Evidencia para cerrarla |
|---|---|---|
| Fundamentos · comprobado | Entorno local, Git, clase común, entrenamiento, guardado e inspección. | Neurona y XOR reproducibles, restauración de pesos, comparación tras reanudar y ablación. |
| Lenguaje · comprobado | Pasar de promediar embeddings a representar secuencias con orden, BPE propio y Transformer causal. | Tokenización reversible en las muestras, causalidad, gradientes, generación y pesos compartidos comprobados. |
| Datos · comprobado | Importar documentación con procedencia, detectar duplicados y separar documentos antes de ajustar el vocabulario. | Manifiesto estable, fuentes identificadas, particiones independientes por contenido exacto y tokenizador ajustado con entrenamiento. |
| Referencia CPython v1 · comprobado | Entrenar dos candidatos, comparar en validación y conservar una referencia recuperable. | Referencia P15, métricas, hashes y ficha P16 disponibles. Separación explícita de búsqueda y generación. |
| Ampliación de C6 · prioridad actual | Continuar desde los pesos de la sexta época y consolidar el núcleo común. | [Resultados funcionales y referencia oficial](#condiciones-para-retomar-p21). |
| Contratos y validación · P21 pausado hasta validar C6 | Convertir lo documentado hasta P21 en casos comprobables. | Cada caso del alcance tiene entrada sintética, expectativa previa, observación y veredicto. Los fallos quedan visibles. |
| Conocimiento verificable · integrar lo validado en C6 | Recuperar fuentes útiles y asociar cada afirmación técnica a la evidencia que la respalda. | Comparación con la búsqueda actual sobre consultas reservadas, incluidas preguntas sin respuesta. |
| Razonamiento y memoria · integrar lo validado en C6 | Relacionar hechos, conservar contradicciones y recordar correcciones aprobadas sin mezclar proyectos. | Una corrección y su retirada se pueden rastrear. Un caso aislado no recibe datos de otro. |
| Dos especializaciones · propuesto | Resolver un flujo útil de cada rama con el mismo núcleo versionado. | Cada rama supera su prueba independiente y las pruebas comunes siguen pasando. |
| Integración y entrega · propuesto | Usar el sistema completo, revisar resultados, reproducirlo en otro equipo y recuperar una versión anterior. | Una segunda instalación reproduce los casos de aceptación dentro de tolerancias acordadas. Se demuestra una reversión. |
| Mejora continua · recurrente | Incorporar datos, aprendizaje o módulos cuando una evaluación muestre la necesidad. | Comparativa frente a la versión vigente y decisión documentada de aceptar, corregir o descartar. |

## Qué hay construido y dónde buscarlo

| Componente | Referencia en la copia revisada | Decisión que preserva |
|---|---|---|
| Contrato y entrenamiento general | [BaseNetwork](interfaces/base_network.py), [Trainer](engine/training/trainer.py), [inspector](engine/inspection/linear.py) | Mantener reutilizables la red neuronal, el aprendizaje y el análisis. |
| Experimentos de texto | [Codificador por promedio](core/text/encoder.py), [clasificador contextual](core/language/classifier.py) | Poder explicar por qué dos frases con las mismas palabras pueden exigir resultados distintos. |
| Modelo de lenguaje | [Configuración](core/language/config.py), [tokenizador](core/language/tokenizer.py), [atención](core/language/attention.py), [modelo](core/language/model.py) | Conservar el vínculo entre tokenizador, parámetros, arquitectura y formato de entrada. |
| Datos | [Fuente local](engine/data/sources/local.py), [almacén](engine/data/storage.py), [corpus](engine/data/corpus.py), [particiones](engine/data/split.py) | Mantener procedencia, revisión, licencia y separación de datos. El importador del antiguo paso 8 ya existe. |
| Entrenamiento documental | [Ventanas](core/language/dataset.py), [motor](engine/training/language.py), [guardado](engine/safe_save.py) | Separar documentos, ignorar relleno y distinguir el mejor modelo del último estado reanudable. |
| Evaluación y uso | [Evaluador](experiments/evaluate_language.py), [terminal](experiments/complete.py), [pruebas](tests/) | Distinguir las continuaciones generadas de los fragmentos recuperados mediante `/buscar`. |

### Referencia numérica que se debe conservar

El primer prototipo tenía 887 040 parámetros y 476 tokens de vocabulario. Con solo 674 tokens de entrenamiento memorizaba fragmentos. Esta fue la razón para priorizar la calidad del corpus y de la evaluación. Su tokenizador es distinto al de CPython v1.

La [ficha de P15](docs/0DAI-BASELINE-P15.md), el [informe de evaluación](models/language/cpython-v1/evaluation.json) y los [metadatos del tokenizador](datasets/cpython-3.13-split-v1/tokenizer_meta.json) describen la siguiente referencia.

| Medida | CPython v1 |
|---|---|
| Documentos de entrenamiento / validación / prueba | 431 / 55 / 31 |
| Tokens de entrenamiento · vocabulario · contexto | 2 645 328 · 8192 · 256 |
| Modelo base | 1 874 688 parámetros · pérdida de validación 3,9088 |
| Modelo seleccionado, `large` | 3 401 856 parámetros · paso 7908 · pérdida de validación 3,6934 |
| Prueba del seleccionado | Pérdida 3,6859 · perplejidad 39,88 · 32,18 % de acierto del siguiente token |

El 32,18 % mide predicción del siguiente token. Para conocer la calidad de una respuesta técnica hay que evaluarla con evidencias y criterios propios. Los modelos de 8,5 y 48,6 millones fueron pruebas de velocidad con datos sintéticos. No sustituyen a `large`.

## Cómo avanzar desde la referencia actual

### Validar los casos de P21 tras cerrar la ampliación de C6

Si P21 confirma el alcance comunicado, prepara una tabla de 13 filas. Para cada caso registra el identificador original, la referencia al contrato, la entrada sintética, el resultado esperado, el resultado observado y el veredicto. Marca como **bloqueado** un caso sin definición y como **pendiente** uno que aún no se haya ejecutado. No rellenes lagunas por analogía.

- Si el contrato es ambiguo, presenta la duda a Hugo antes de escribir una prueba que convierta tu interpretación en requisito.
- Si falta un componente, identifica el mínimo comportamiento ausente y plantea una sola modificación verificable. Una prueba fallida es información útil.
- Si ya existen pruebas, revisa qué afirman y si cubren los casos antes de proponer otras. Al cerrar, conserva el resultado y la revisión a la que corresponde.

### Convertir la búsqueda en respuestas verificables

1. **Medir la búsqueda actual.** Preparar consultas con un pasaje esperado y otras sin respuesta en el corpus. Medir cuántas veces aparece el pasaje correcto entre los tres primeros resultados y registrar dónde falla.
2. **Conectar evidencia y respuesta.** Mostrar fragmento, ruta, línea y revisión junto a la afirmación que sustentan. Si falta respaldo, decir qué información falta. Si dos fuentes discrepan, conservar ambas versiones.
3. **Comparar alternativas.** Medir citas correctas, afirmaciones sin respaldo, abstenciones justificadas, latencia y memoria. Considerar representaciones neuronales de búsqueda solo si resuelven errores que la referencia por palabras no cubre.

Ejemplo de aceptación propuesto: ante una consulta sobre una función de Python, Hugo puede abrir la línea que justifica cada afirmación. Ante una función ficticia, el sistema reconoce la falta de evidencia. Un texto plausible sin respaldo cuenta como fallo.

### Pasar de completar texto a seguir instrucciones

El modelo de CPython aprende a predecir el siguiente token. Para pedirle una respuesta útil, el siguiente trabajo de lenguaje se organiza así, una vez acordado qué se considerará una respuesta correcta.

1. Preparar ejemplos propios o permitidos de **pregunta, evidencia, respuesta y referencia esperada**. Incluir preguntas sin respaldo y ejemplos en español e inglés. Separar por familias de documentos para que una paráfrasis no reaparezca en la evaluación.
2. Comparar una respuesta sencilla que cita el fragmento recuperado con una generada a partir del mismo fragmento. Si el generador pierde hechos o inventa detalles, conservar visible el original y registrar el error.
3. Si la limitación es seguir instrucciones, proponer un ajuste supervisado de una copia del modelo propio. Si falta vocabulario técnico o cobertura lingüística, evaluar primero el corpus y el preentrenamiento. Cambiar una sola variable en cada comparación.
4. Promover una variante solo si mejora la tarea en ejemplos inéditos con el coste y los límites acordados. Una pérdida más baja al completar texto, por sí sola, no demuestra esa mejora.

### Desarrollar el núcleo compartido

| Capacidad | Primera entrega útil | Prueba decisiva |
|---|---|---|
| Conocimiento técnico y código | Incorporar una segunda colección autorizada con versión y procedencia, incluyendo documentación en español. | Una consulta distingue dos versiones incompatibles y permite recuperar el original. |
| Memoria | Separar documentos, historial de casos, hipótesis y correcciones confirmadas. Registrar fuente, ámbito y vigencia. | Una corrección aprobada cambia la respuesta del caso correspondiente. Al retirarla se recupera el estado previo sin reentrenar. |
| Razonamiento y autocrítica | Comparar explicaciones alternativas mostrando evidencias a favor, en contra y datos que faltan. | Al introducir una contradicción en un caso sintético, la conclusión se revisa o queda en suspenso. |
| Aprendizaje | Convertir correcciones revisadas en ejemplos versionados y comparar una variante con la referencia. | Mejora la métrica acordada en casos reservados y mantiene las capacidades anteriores dentro de tolerancias fijadas de antemano. |
| Coordinación | Elegir el módulo apropiado y registrar qué fuentes y versión intervinieron. Mantener permisos y aislamiento fuera de las redes neuronales. | Una petición ambigua solicita aclaración y una fuente fuera del ámbito queda excluida. |

Una conversación, una hipótesis o una salida generada no se incorporan automáticamente a los pesos. Para crecer, identifica primero el fallo. Si falta una fuente, revisa la colección. Si la fuente existe pero no aparece, mide la recuperación. Si aparece y la respuesta sigue siendo incorrecta, investiga el modelo y la evaluación.

### Especializar sin duplicar el núcleo

**Rama de bug bounty.** Primera entrega propuesta: a partir de un expediente sintético y un alcance facilitado por el investigador, producir un informe revisable con evidencias, impacto justificado, incertidumbres y correcciones. El ensayo debe incluir información incompleta, duplicada y fuera de alcance. La salida debe identificar esas diferencias y quedar pendiente de revisión humana.

**Rama de investigación en laboratorio.** Primera entrega propuesta: comparar resultados experimentales ya obtenidos en un entorno aislado, registrar discrepancias y separar lo observado de las hipótesis. Usar casos sintéticos con resultados conocidos y un control sin fallo. Medir falsos positivos y comprobar que el informe distingue un resultado aislado de uno reproducible.

Ambas ramas comparten los modelos y el conocimiento general aprobado. Cada una conserva sus datos, permisos, evaluaciones e historial. Un cambio en una rama debe poder retirarse sin reentrenar la otra. Los casos de clientes, objetivos reales y operaciones externas quedan fuera de esta hoja de ruta.

### Cerrar la primera versión integral

El objetivo final de esta hoja de ruta es una versión local que Hugo pueda usar, auditar, trasladar y mejorar. Para declararla lista, debe poder demostrar lo siguiente.

- [ ] En un segundo equipo se identifica y recupera la misma combinación de código, configuración, corpus, tokenizador y modelo.
- [ ] Una interfaz local permite elegir el caso y la especialización, consultar evidencias y exportar el informe para revisión.
- [ ] El mismo conjunto de aceptación cubre ambas ramas, una consulta sin respuesta, una contradicción y la separación entre casos.
- [ ] Las métricas se comparan con una referencia bajo condiciones declaradas. Se registran también errores, consumo, dispositivo y limitaciones.
- [ ] Puede retirarse una actualización y recuperar la versión anterior con sus resultados de referencia.
- [ ] Hugo revisa las evidencias y decide si acepta la versión o qué capacidad concreta falta.

## Cómo evitar que el proyecto pierda el rumbo

**Una decisión por iteración.** Antes de empezar, especificar qué fallo medido o qué capacidad pendiente justifica el cambio. Fijar la referencia, el criterio de aceptación y el presupuesto antes de mirar el resultado. Si dos caminos resuelven el mismo problema, presentar la diferencia de coste y de calidad para que Hugo elija.

**Evolución del modelo.** Conservar P15 intacto y usar directorios de ejecución distintos. No mezclar el tokenizador de 476 entradas con el de 8192. Elegir candidatos mediante validación. Reservar la prueba para el candidato seleccionado y renovar los casos reservados si ya influyeron en decisiones. Al cambiar vocabulario o partición, establecer una nueva referencia comparable. Escalar parámetros, contexto o número de redes solo con una hipótesis medible.

**Cambio de dispositivo.** El estado compartido depende de la revisión disponible y sus artefactos. No asumir que un ZIP contiene historial Git ni que los archivos ignorados están en otro equipo. En macOS comprobar MPS y en Windows comprobar el dispositivo realmente disponible. Mantener CPU como referencia de pruebas. Si falta un archivo, informar de la ruta y de qué bloquea antes de regenerarlo.

**Cierre de sesión.** Proponer a Hugo la actualización de la tabla inicial y de la entrada de continuidad siguiente. Incluirla en el cambio únicamente con aprobación explícita. Mantener las decisiones antiguas como historia, sin convertirlas en tareas pendientes. Los permisos de una sesión no se transfieren a la siguiente.

| Registro para el próximo equipo | Completar con evidencia |
|---|---|
| Revisión y entorno | Rama o versión identificable, revisión comprobada, dispositivo y cambios locales sin sincronizar. |
| Qué se cerró | Capacidad, estado — propuesta, aprobada, implementada, verificada o aceptada por Hugo — y ruta de la prueba o informe. |
| Qué falta | Un único resultado pendiente y el criterio concreto para darlo por bueno. |
| Qué se decidió | Decisión de Hugo, motivo y alternativas descartadas o aplazadas. |
| Qué queda protegido | Artefactos que deben conservarse y operaciones que siguen requiriendo permiso. |

**Regla de parada.** Si falta la evidencia que define el siguiente paso, identifícala y detente. Si se cumple el objetivo autorizado, informa del resultado y detente. Ninguna fila futura concede permiso para pasar automáticamente a la siguiente.
