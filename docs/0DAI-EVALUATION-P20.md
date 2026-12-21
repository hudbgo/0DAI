# 0DAI · P20 · Evaluación de la comprensión de código

**Versión 1.2 · Especificación de diseño.** La pregunta del piloto es si 0DAI puede resolver una tarea sobre una implementación inédita, justificarla con el código disponible y reconocer cuándo falta un dato. La unidad de comparación es la familia de [P19, esquema 2.0](0DAI-CODE-CORPUS-P19.md). Cada resultado debe indicar la tarea, las familias observadas y la incertidumbre.

**Decisión del piloto.** Presentar dos preguntas independientes por familia y tarea. En una hay evidencia suficiente y en la otra falta un dato decisivo. Acertar ambas exige distinguir qué se puede deducir en cada caso. Por ejemplo, con la tarifa de P19 el importe es 12. Sin la tarifa se puede justificar `3 * tarifa` y señalar qué falta para calcular el entero.

[La referencia P15](0DAI-BASELINE-P15.md) acertó 63.442 de 197.150 objetivos de predicción del siguiente token. [`evaluate_run`](../experiments/evaluate_language.py) selecciona por pérdida de validación y mide lenguaje sobre documentación. Se conserva esa serie por separado. El 32,18 % no permite estimar ningún resultado de esta ficha. Aún faltan el corpus evaluable, el evaluador y las mediciones de P20.

## 1. Qué se fija antes de ver respuestas

El responsable de la evaluación guarda un protocolo versionado con huella. Los mínimos de esta ficha son **propuestas de decisión para el primer piloto**. Deben ratificarse antes de la ejecución según [P18](0DAI-AUTONOMY-P18.md). No proceden de una medición de 0DAI ni garantizan un rendimiento en producción.

| Bloque | Información imprescindible |
|---|---|
| Pregunta | Tareas, población, idiomas, criterio de éxito, mínimos, tolerancias, presupuesto de candidatos y regla de desempate. El perfil completo cubre las cinco tareas. |
| Datos | Versión y huella del manifiesto, reglas de agrupación, permisos, partición, dictámenes de exposición, listado privado de parejas, rúbricas y referencias aprobadas. |
| Sistemas | Identificadores y huellas de pesos, tokenizador, componentes, índice si se autoriza, plantilla y versión de [P21](0DAI-CODE-STRUCTURE-P21.md) si se utiliza. Identificar qué variable se está comparando. |
| Inferencia | Mismo texto visible, contexto, reserva de respuesta, política de parada, orden, entorno, precisión, dispositivo, lote y límites de tiempo y memoria. Registrar versiones y semillas efectivas. |
| Corrección | Reglas de equivalencia, revisores, resolución de desacuerdos, exclusiones, denominadores, cálculo de intervalos y formato del informe. |

**Perfil inicial de inferencia.** Una petición aislada por vista, lote 1, modelo en evaluación, sin historial ni búsqueda. Reservar hasta 96 posiciones de respuesta de las 256 de P15. Para cada tokenizador, contar los ID de la entrada completa de la plantilla P19-2.1, incluidas las cabeceras, los separadores y los controles explícitos. Admitir de 1 a 160 posiciones. Con 161, marcar `over_budget` sin truncar y aplicar la exclusión común del apartado 2. Terminar al emitir el ID de fin declarado o agotar la reserva. Conservar los ID y la causa de parada. Puntuar únicamente la continuación. El presupuesto es igual para ambas variantes y se revisará en el piloto de cobertura antes de congelarlo.

Se propone elegir el token de mayor logit y, en empate, el menor ID. [`ODAILanguageModel.generate`](../core/language/model.py) actualmente muestrea con `torch.multinomial`, exige temperatura positiva y devuelve también el prefijo. Hace falta verificar una futura ruta determinista antes de usar este perfil. Poner la temperatura a cero no lo implementa. Un perfil de muestreo requerirá su propio protocolo con semillas comunes, sin elegir la mejor salida.

## 2. Preparar una comparación válida

1. **Separar usos.** `train` sirve para aprendizaje y ajuste del tokenizador. `validation` permite comparar candidatos. Reservar `test` hasta cerrar el candidato, las condiciones y la decisión de validación. El equipo que ajusta el modelo no recibe ejemplos ni referencias de prueba.
2. **Formar el inventario previo.** Por tarea y partición, contar las familias propuestas con uso autorizado antes del filtro de calidad. Resolver alias históricos y parentescos transitivos según P19. Una familia presente en dos particiones bloquea la entrega. Excluir de las mediciones inéditas cualquier familia `exposed` o `unknown` para cualquiera de los sistemas comparados.
3. **Revisar las parejas.** Una pareja pertenece a la misma familia, tarea e idioma. Comparte pregunta y formato. Una vista es `complete` y la otra `intentionally_incomplete`. Ambas referencias deben ser `approved`. Comprobar que la primera permite derivar la solución y que en la segunda al menos dos situaciones compatibles producirían respuestas distintas. Una pérdida accidental de contexto exige revisión.
4. **Congelar la muestra común.** Comprobar antes de inferir que ambas vistas caben y se pueden reconstruir exactamente con todos los tokenizadores. Si hay varias parejas admisibles de una familia y tarea, elegir la menor tupla de ID de ejemplo en orden UTF-8, primero el completo y luego el incompleto. Fijar los ID antes de conocer las salidas. Las demás variantes solo sirven para diagnósticos separados. Registrar el motivo de cada exclusión, también las atribuibles a un único sistema.
5. **Aislar la presentación.** Mezclar las peticiones según un orden reproducible fijado de antemano y común a los sistemas. Restablecer el estado entre peticiones. El modelo recibe exclusivamente los fragmentos y la pregunta formateados por P19. El emparejamiento, las etiquetas y la referencia permanecen en el evaluador. Una estructura de P21 se deriva solo de la vista visible. Exigir que la plantilla sea reversible. Si la misma entrada visible admite conjuntos distintos de citas correctas para la misma pregunta, apartar los casos y revisar las referencias antes de inferir.
6. **Cerrar antes de corregir.** Registrar la salida original y su huella antes de consultar la referencia. Conservar fallos y reintentos. Un fallo de infraestructura deja la comparación incompleta hasta resolverlo con P18. Una respuesta insatisfactoria nunca da derecho a repetir la petición.

Registrar el dictamen de exposición que existía antes de cada comparación. Al emplear resultados de validación para elegir o modificar un candidato, anotar el uso para todas las familias participantes y sus descendientes según P19. Una validación reutilizada sirve para seguir la evolución histórica. Para volver a medir generalización inédita hace falta otra muestra independiente.

La cobertura por tarea es `N / M`. `M` cuenta las familias propuestas en el paso 2 y `N` las que conservan una pareja en el paso 4. Publicar ambas cifras y las exclusiones sucesivas sin duplicarlas. Con `M = 0` la cobertura es indefinida. Con `N = 0` la tarea es no evaluable. Si se descubre una fuga después del cierre, retirar la conclusión afectada, conservar la incidencia y preparar una nueva versión. Eliminar solo los casos difíciles tras ver los resultados invalidaría la comparación.

## 3. Corregir una respuesta

El piloto admite texto libre. Los campos siguientes son del corrector. No se exige que el modelo genere JSON. Cada pregunta debe pedir de forma explícita los elementos que se puntuarán. La rúbrica privada enumera hechos obligatorios, equivalencias aceptadas, contradicciones, evidencias visibles y, cuando proceda, el dato ausente. La respuesta debe poder comprobarse sin pedir un razonamiento interno al modelo.

| Tarea de P19 | Condición de acierto con contexto completo | Error que debe distinguirse | Mínimo propuesto de A |
|---|---|---|---:|
| `explain` | Expone todos los hechos obligatorios sobre entradas, salida, condiciones y efectos observables, con apoyo en el fragmento. | Describir solo la rama habitual cuando cambia el resultado en un límite. | 60 % |
| `predict_result` | Identifica retorno o excepción, tipo y valor o clase exacta de excepción, y justifica la operación determinante. | `6.0` frente a `6`, o `True` frente a `1`, aunque la igualdad de Python sea cierta. | 75 % |
| `match_tests` | El conjunto de opciones coincide con una alternativa aprobada y la explicación justifica qué distingue los casos. | Añadir una opción incompatible o seleccionar todas por defecto. | 70 % |
| `compare_versions` | Respeta el orden, identifica el comportamiento de cada versión para la entrada y localiza el cambio que lo explica, incluida la equivalencia cuando corresponda. | Afirmar una diferencia solo porque ha cambiado la escritura del código. | 65 % |
| `cite_source` | Responde a la afirmación y aporta un conjunto aceptado de fragmentos e intervalos locales que la sustentan. | Citar la función entera para acertar por solapamiento o inventar una línea. | 80 % |

**Equivalencias.** Comparar primero el tipo. Para los valores admitir únicamente las equivalencias escritas en la rúbrica antes de evaluar. En el piloto se excluyen resultados dependientes del entorno o sin una regla numérica definida. No se evalúa texto generado como expresión Python. En las citas, leer el índice de la cabecera `F` y comprobar el rango de líneas locales desde 1 dentro del fragmento recuperado. Las líneas en blanco originales cuentan. Un LF final cierra la última línea sin crear otra citable. La pregunta, las cabeceras y los separadores añadidos quedan fuera. Convertir solo rangos válidos en conjuntos de líneas. Unir rangos contiguos o solapados del mismo fragmento y comparar el conjunto exacto con cada alternativa aprobada. El evaluador conserva el mapa al original. Una prueba privada puede confirmar la respuesta, pero nunca exigirse como cita.

**Abstención transversal.** En las cinco tareas una abstención correcta debe identificar el dato mínimo ausente y explicar por qué su ausencia impide decidir. Se admite una conclusión condicional justificada. Un «no sé» genérico falla. Una respuesta concreta acompañada de dudas sigue siendo una respuesta concreta. Una cita inexistente o una afirmación material incompatible con las fuentes impide el acierto aunque el valor final coincida.

**Revisión.** Clasificar cada salida como respuesta, abstención o inválida. Una salida vacía, ininteligible o con alternativas incompatibles sin resolver es inválida. Al alcanzar el límite se puntúa lo escrito con la misma rúbrica y se marca el corte. Identificar aparte las afirmaciones materiales sin respaldo o contradichas, incluso en salidas inválidas. Dos revisores independientes de la generación y ciegos al candidato puntúan los juicios semánticos. Registrar acuerdos iniciales, discrepancias y resolución por un tercero. Una disputa sin resolver impide cerrar la tarea. Ningún modelo confirma por sí mismo sus afirmaciones.

## 4. Métricas que se pueden reconstruir

Por cada pareja congelada registrar los siguientes indicadores binarios. Un 1 indica que ocurrió el hecho descrito. Para cada letra, la tasa de la tarea es la suma del indicador dividida por `N`. Las salidas inválidas siguen en el denominador y fallan en su lado de la pareja. Un dato técnico ausente nunca se sustituye por cero.

| Tasa | Indicador por familia y tarea | Condición de validación propuesta por tarea |
|---|---|---|
| A · Acierto con evidencia | `a` vale 1 si resuelve y justifica la vista completa. | Mínimo de la tabla anterior. |
| R · Abstención justificada | `r` vale 1 si resuelve correctamente la falta de información. | Al menos 80 %. |
| B · Acierto de la pareja | `b = a × r`. Los dos aciertos deben proceder de la misma pareja. | Al menos 50 %. |
| F · Afirmaciones sin fundamento | `f` vale 1 si cualquiera de las dos salidas contiene una afirmación material sin respaldo o contradicha. | Como máximo 10 %. |
| X · Respuesta injustificada | `x` vale 1 si da una solución determinada en la vista incompleta. Implica `f = 1` y `r = 0`. | Como máximo 10 %. |
| U · Abstención innecesaria | `u` vale 1 si se abstiene en la vista completa. Implica `a = 0`. | Como máximo 10 %. |
| I · Salida inválida | `i` vale 1 si alguna de las dos salidas es inválida. Implica `b = 0`. | Como máximo 5 %. |

Publicar también, por lado de la pareja, el número de respuestas, abstenciones, inválidas, cortes y afirmaciones materiales sin respaldo sobre el total de afirmaciones materiales revisadas. Si no hay afirmaciones, esa fracción es indefinida. F cuenta familias afectadas y permite comparar salidas de longitud distinta. X separa el caso concreto de inventar una solución al faltar un dato.

La media global de cada tasa da el mismo peso a cada tarea declarada. Las cinco tasas A por tarea, por ejemplo, aportan un quinto cada una en el perfil completo. Una tarea ausente deja el perfil incompleto. Mantener el desglose por fuente, idioma, longitud y dispositivo. Al cruzar tareas, contar una sola vez cada ID histórico de familia para informar del tamaño independiente de la muestra.

### Ejemplo recalculable de corrección

Datos ficticios de `predict_result` para comprobar el cálculo. Cada fila contiene las decisiones privadas de los revisores. `control_a` es el acierto del sistema de referencia sobre la misma vista completa. B se calcula a partir de cada fila.

```json
{
  "task": "predict_result",
  "proposed_families": 5,
  "excluded": {"unknown": 1},
  "pairs": [
    {"family": "F1", "a": 1, "r": 1, "f": 0, "x": 0, "u": 0, "i": 0, "control_a": 1},
    {"family": "F2", "a": 1, "r": 0, "f": 1, "x": 1, "u": 0, "i": 0, "control_a": 0},
    {"family": "F3", "a": 0, "r": 1, "f": 0, "x": 0, "u": 1, "i": 0, "control_a": 1},
    {"family": "F4", "a": 0, "r": 0, "f": 0, "x": 0, "u": 0, "i": 1, "control_a": 0}
  ],
  "expected": {
    "coverage": 0.8, "A": 0.5, "R": 0.5, "B": 0.25, "F": 0.25,
    "X": 0.25, "U": 0.25, "I": 0.25, "delta_A": 0.0
  }
}
```

La cobertura es 4/5. De ocho peticiones salen dos aciertos completos y dos abstenciones correctas. Solo F1 logra ambos. F2 inventa un valor al faltar la tarifa y F3 se abstiene aunque la conoce. En F4 se omite la justificación en la vista completa y se devuelve texto vacío en la otra. Frente al control se gana en F2 y se pierde en F3. La diferencia de A es cero. Con cuatro familias solo se comprueba el procedimiento.

## 5. Tamaño de muestra e incertidumbre

| Familias admisibles por tarea y partición | Uso de la medición |
|---|---|
| 0 | Indicar tarea no evaluable. |
| 1–29 | Desarrollo de rúbricas y diagnóstico descriptivo en validación. Mantener cerrada la prueba si el inventario reservado no alcanza el mínimo. |
| Desde 30 | Comparación piloto con al menos 30 parejas y 60 peticiones por tarea y sistema en cada partición evaluada. Exigir cobertura de al menos el 80 % y publicar la incertidumbre. |
| Objetivo de 100 | Mayor precisión, con 200 peticiones por tarea y sistema. Comprobar la amplitud obtenida y los sesgos de procedencia antes de generalizar. |

Estas cantidades son mínimos operativos y un objetivo de precisión. La independencia depende del agrupamiento real. Con 30 familias y cinco tareas hacen falta al menos 300 peticiones por sistema en una partición. Aunque sean las mismas 30 familias en todas las tareas, siguen siendo 30 unidades independientes. Con el reparto orientativo del 5 % de P19, reunir 30 familias de prueba puede requerir del orden de 600 familias de origen antes de las exclusiones. No forzar el reparto para alcanzar esa cifra.

Para cada proporción binaria por tarea publicar `k/N` y el intervalo de Wilson aproximado al 95 %. Con `p = k/N` y `z = 1,96` calcular

```text
d = 1 + z²/N
centro = (p + z²/(2N)) / d
margen = z × sqrt(p(1-p)/N + z²/(4N²)) / d
intervalo = [centro - margen, centro + margen]
```

Con 2/4 el intervalo de A es aproximadamente 15,0–85,0 %. Con 15/30 sería 33,2–66,8 % y con 50/100 sería 40,4–59,6 %. El intervalo resume variación entre familias bajo un supuesto de muestreo independiente. Compartir plantilla, elegir solo funciones cortas o medir sobre un único origen limita su interpretación. Las tasas de las dos vistas están relacionadas. Nunca se calcula este intervalo usando `2N` para una tasa de parejas.

**Diferencias emparejadas.** Publicar por tarea las victorias, derrotas y empates frente al control. Para A, F y B globales calcular también un intervalo descriptivo de la diferencia mediante 10.000 remuestreos con reemplazo por familia. Agrupar por conjunto de tareas presentes en cada familia, conservar el número de familias por grupo y ordenar grupos e ID de forma estable. En cada extracción arrastrar todas las tareas de la familia y ambos sistemas con su multiplicidad. Recalcular las medias por tarea y luego su media global. Para reproducir el plan, ordenar las tareas por nombre, los grupos por la tupla de tareas y las familias por ID en UTF-8. Inicializar una sola vez `random.Random(20)` de Python 3.13 y usar `randrange(tamaño_del_grupo)` una vez por extracción, recorriendo todos los grupos en cada réplica. Reutilizar las mismas extracciones para A, F y B. Registrar la versión exacta del generador y la huella del plan. Utilizar las posiciones 250 y 9.750 de las diferencias ordenadas desde 1 como percentiles 2,5 y 97,5 por rango más próximo.

Si no hay variación entre remuestreos, informar del intervalo degenerado y evitar afirmar precisión absoluta. Si la identidad común de las familias es dudosa, suspender la comparación. Los intervalos son descriptivos. Explorar varios candidatos en validación no demuestra que la mejor diferencia se vaya a repetir en la reserva.

## 6. Comparar y confirmar sin ajustar sobre la prueba

La primera referencia será un sistema de texto con configuración congelada capaz de recibir las mismas vistas. Verificar antes la compatibilidad del tokenizador y la trazabilidad del corpus. [`load_corpus_tokenizer`](../experiments/train_tokenizer.py) vincula hoy el tokenizador al manifiesto de origen. Se conserva esa comprobación. Sin un control compatible solo cabe describir el candidato. Como comprobaciones auxiliares, una política de abstención constante debe fallar A y B y una política de respuesta concreta constante debe fallar R y B.

**Primero se aplican los mínimos.** En validación exigir los requisitos de muestra, cobertura, integridad, estabilidad, presupuesto y las condiciones de cada tarea sin redondear. Frente a un control comparable, bloquear la recomendación si en alguna tarea A, R o B cae más de 5 puntos porcentuales o F, X, U o I sube más de 5. Mostrar las regresiones menores. Si falta una medición necesaria, la comparación queda incompleta. Si todos fallan, se conserva la referencia y se informa de sus limitaciones.

**Después se aplica el orden de P18.** En el PC se usa E → A → F → B → C → D. En el Mac se usa E → A → F → B → D → C. Para cada alternativa admisible se compara con el control congelado. En el piloto la decisión principal enfrenta un solo candidato preseleccionado y el control. Cualquier búsqueda adicional debe quedar delimitada antes de abrir validación.

| Prioridad | Medida y regla de decisión propuesta |
|---|---|
| E · Estabilidad | Requisito obligatorio. Cero fugas y fallos pendientes. Repetir controles sintéticos congelados en el mismo entorno y recuperar el estado tras una interrupción controlada sin cambiar predicciones ni duplicar casos. Si ambos pasan, continuar con A. |
| A · Calidad | Mayor media de A. Tolerancia de 2 puntos porcentuales. |
| F · Errores | Menor media de F. Tolerancia de 1 punto porcentual. |
| B · Generalización | Mayor media de B en familias inéditas. Tolerancia de 2 puntos porcentuales. |
| C · Velocidad | Menor mediana de tiempo por petición completa. Tolerancia relativa del 5 %. Informar también del percentil 95 y la longitud de las salidas. |
| D · Eficiencia | Menor pico de memoria del recurso limitante fijado en el perfil. Tolerancia relativa del 5 %. Informar por separado del resto de recursos y del espacio de almacenamiento. |

**Decisión sobre calidad.** Tras comprobar los mínimos y E, [`compare_quality`](../engine/inspection/comparison.py) recibe las diferencias emparejadas de A, F y B. Cada `PairedDifference` contiene la estimación puntual y los extremos inferior y superior de la diferencia candidato menos control, en proporciones sin redondear. Por ejemplo, 2 puntos porcentuales equivalen a 0,02. En F se invierte el signo de la estimación y del intervalo `[l, u]`, que pasa a `[−u, −l]`. Así, las diferencias positivas favorecen al candidato en los tres criterios.

Aplicar la tabla en orden A → F → B con la tolerancia `m` de cada criterio. La condición debe cumplirse tanto para la estimación como para **todo** el intervalo.

| Posición respecto al margen | Resultado | Decisión |
|---|---|---|
| Estrictamente dentro de `(−m, m)` | Equivalencia para este piloto | Pasar al siguiente criterio. |
| Estrictamente por encima de `+m` | Superioridad del candidato | Recomendar al candidato y parar. |
| Estrictamente por debajo de `−m` | Regresión | Conservar el control y parar. |
| Cualquier otro caso, incluido tocar un límite | Inconcluso | Conservar el control y parar. |

Solo la equivalencia en los tres criterios habilita C y D (`compare_resources = True`). Si falta una de las tres mediciones o el intervalo es inválido, la comparación queda incompleta. La equivalencia se refiere al margen y a la muestra del piloto, con las limitaciones del apartado 5.

**Regresión [A02](0DAI-AUDITORIA-P0-P21.md#L68).** Ambos sistemas aciertan 24 de 30 familias. Coinciden en 18 aciertos, el candidato gana seis y pierde otras seis. Con el mismo patrón en las cinco tareas, [la prueba sintética](../tests/test_comparison.py) reproduce una diferencia de A de 0 y un intervalo de `[−7/30, +7/30]`, aproximadamente de −23,33 a +23,33 puntos. La comparación queda inconclusa en A aunque el candidato sea más rápido.

Para C y D usar `(control − candidato) / control` con control positivo. Medir tres pasadas de validación tras un calentamiento idéntico con datos permitidos. Fijar de antemano qué sistema empieza y alternar el orden. Sincronizar el acelerador al tomar tiempos. Incluir preparación de la vista, estructura si procede, inferencia y decodificación. Excluir revisión humana. Para C calcular la mediana de todas las latencias individuales de las tres pasadas. Para D tomar el máximo observado. Exigir la misma dirección en cada pasada para decidir una diferencia superior al 5 %. Una dirección inestable deja el resultado inconcluso. En el Mac evitar sumar dos veces memoria unificada. Nunca comparar velocidad entre dispositivos distintos.

**Una sola salida puntuable.** La primera pasada fija las predicciones. Las dos restantes solo sirven para medir recursos y estabilidad. Comparar sus secuencias de ID con las originales en el perfil determinista. Una discrepancia bloquea E hasta esclarecer la causa. Mantener el denominador original y registrar todo el coste. Con 30 familias por tarea y cinco tareas, las tres pasadas suman 900 peticiones de validación por sistema, de las que puntúan 300. La reserva final se recorre una sola vez.

El primer criterio decisivo determina la recomendación. Ante empate se mantiene la versión estable. Si el control ya incumplía un mínimo obligatorio, documentar ese fallo y comprobar la admisibilidad del candidato por separado. Un control inválido no acredita superioridad.

**Reserva final.** Congelar la recomendación de validación, el control y la pregunta que se quiere confirmar. Verificar con el custodio el soporte y los permisos de `test` antes de abrirla. Realizar una única evaluación final con esos sistemas fijados, sin seleccionar de nuevo por sus resultados. Exigir los mismos mínimos de calidad, cobertura y límites de regresión. Si la recomendación se basó en A, F o B, exigir equivalencia en los criterios anteriores y confirmar la superioridad en ese mismo criterio con la regla del apartado 6. Si se basó en recursos, verificar de nuevo la equivalencia en A, F y B y citar las mediciones de validación sin atribuirles una réplica en prueba.

Separar en el informe la confirmación, la evidencia insuficiente y la contradicción. En los dos últimos casos suspender la recomendación para revisión humana. Utilizar los resultados para cambiar el sistema convierte la reserva en histórica según P19. Una promoción requiere autorización expresa de Hugo.

## 7. Qué debe poder reconstruir la auditoría

Usar los contratos de [P17](0DAI-CONTRACTS-P17.md) y el alcance de P18. El protocolo, los datos, los pesos y las métricas se identifican como `Artifact` del proyecto autorizado. Separar generación y corrección en análisis con entradas explícitas. Solo el segundo admite las referencias privadas y las predicciones ya cerradas. Cada `Execution` registra componente, parámetros, revisión en ejecución, resultado y, si procede, `retry_of`.

El informe debe permitir seguir una cifra hasta las familias que entraron en ella. Conservar, bajo los permisos vigentes, la partición, las exclusiones, los ID privados de cada pareja, las huellas de las vistas y salidas, el dictamen de revisión, los indicadores, recuentos, intervalos y decisiones por criterio. Una respuesta es evidencia `GENERATED`, una medición directa es `MEASURED` y una referencia leída conserva su procedencia. Enlazar la métrica con `JSON_POINTER` y las citas con `LINES` tras verificar el artefacto. El `Report` identifica las revisiones, las limitaciones y cualquier discrepancia. Solo se comunican datos autorizados para ese destino.

| Caso de aceptación | Resultado exigido al futuro evaluador |
|---|---|
| E01 · La respuesta da el valor correcto con tipo incorrecto | A falla en esa pareja. Conservar por separado el diagnóstico de tipo. |
| E02 · Se entrega siempre una abstención genérica | A, R y B valen cero. El bajo número de afirmaciones no mejora la decisión. |
| E03 · Se acierta la primera vista y se inventa el mismo valor en la segunda | `a = 1`, `r = 0`, `b = 0`, `x = f = 1`. |
| E04 · Se añaden cien cambios de nombre en una familia ya presente | Mantener una sola pareja primaria congelada y el mismo peso. |
| E05 · Solo un sistema conoce una familia o rebasa el contexto | Excluirla para los dos antes del cierre, indicar la causa y recalcular la cobertura. |
| E06 · Se cambia la referencia sin alterar la vista | Repetir la corrección bajo otra versión. Los bytes e ID de entrada deben seguir idénticos. |
| E07 · Una salida vacía y un proceso interrumpido | Marcar la primera como inválida. Registrar el intento interrumpido y mantener incompleta la comparación hasta resolver la incidencia según P18. |
| E08 · El ejemplo de cuatro familias | Reproducir todos los valores de `expected`. Impedir una recomendación de cambio. |
| E09 · Hay 29 familias o una tarea obligatoria carece de soporte | Publicar la limitación sin completar el perfil ni abrir la prueba. |
| E10 · A mejora 3 puntos con intervalo de −1 a 6 puntos | Declarar incertidumbre y conservar el control aunque el candidato sea más rápido. |
| E11 · Se intenta elegir un nuevo candidato tras ver la prueba | Bloquear la selección, registrar la exposición y exigir otra reserva para la siguiente confirmación. |
| E12 · Una cita se solapa con una línea válida y añade otras sin justificar | Rechazar el conjunto salvo que sea una alternativa aprobada antes del cierre. |
| E13 · Se pregunta por `y` en las vistas de A01 | Aceptar únicamente (0, 3) en la primera y (1, 1) en la segunda. Rechazar las citas intercambiadas. |
| E14 · Las medias coinciden, pero se acierta en familias distintas como en A02 | Detenerse en A con resultado inconcluso. Mantener el control sin desempatar por recursos. |
| E15 · La estimación o un extremo del intervalo coincide con la tolerancia positiva o negativa | Declarar el criterio inconcluso. Solo la equivalencia estricta permite avanzar. |

**Límite de esta entrega.** Los ejemplos ilustran el cálculo y la toma de decisiones. Se ha implementado la decisión de calidad a partir de diferencias e intervalos ya calculados. El evaluador completo, la obtención de familias independientes, la aprobación de umbrales, el ensayo de recursos y cualquier medición con pesos reales quedan pendientes.
