# 0DAI · P18 · Política de autonomía y supervisión

**Versión 1.0 · Diseño pendiente de implementación.** Esta política concreta las doce decisiones de Hugo y el significado de `Analysis.authorization_ref` en [P17](0DAI-CONTRACTS-P17.md). El documento no activa permisos, conexiones, trabajos en segundo plano ni cambios de modelo.

**Regla de decisión.** Una tarea puede continuar sin intervención mientras coincidan el objetivo, los datos, las operaciones, el equipo y los límites aprobados. Si falta una condición, se detiene la parte afectada. Solo pueden continuar trabajos independientes que conserven su propia autorización. Hugo puede pausar, cancelar o revocar en cualquier momento.

## 1. Autonomía supervisada y desatendida

| Modo | Qué aprueba Hugo | Qué puede hacer 0DAI |
|---|---|---|
| Supervisado | Un plan concreto, sus entradas, resultados previstos y límites. | Completar el plan, mostrar el progreso y consultar cualquier cambio de alcance. |
| Desatendido | Un plan o lote acotado, con plazo, presupuesto total, condiciones de parada y avisos. | Completar las operaciones previstas durante la ausencia de Hugo y entregar un resumen, incluso si queda trabajo pendiente. |

La diferencia entre modos es cuándo interviene Hugo. Ambos aplican la misma matriz de permisos. La ausencia de respuesta nunca concede una autorización. Un lote solo cubre los análisis enumerados en el plan y respeta tanto los límites individuales como el presupuesto conjunto.

### Matriz de permisos

| Acción | Decisión |
|---|---|
| Leer entradas del proyecto, consultar documentación local, usar el modelo y proponer hipótesis | Permitido dentro del plan y sobre los artefactos autorizados. |
| Crear resultados, registros e informes locales | Permitido en destinos nuevos del espacio asignado. La actualización de checkpoints se limita a la ejecución que los gestiona. |
| Ejecutar código o pruebas | Requiere aprobación del entorno aislado, las operaciones y sus límites antes del primer intento. |
| Entrenar candidatos o probar cambios en una copia | Requiere autorización del experimento o lote. Se conservan los originales. |
| Acceder a la red, descargar fuentes, sincronizar o usar control remoto | Requiere permiso específico por finalidad, equipo, destino y vigencia. |
| Instalar dependencias, modificar originales, activar un candidato o enviar información a terceros | Requiere decisión expresa sobre la acción y su destino. Una aprobación de lectura o experimentación no cubre estas acciones. |
| Acceder a credenciales personales, salir del alcance, alterar controles o concederse permisos | Prohibido para 0DAI en ambos modos. |

### Cómo se autoriza un análisis

`authorization_ref` es una referencia opaca a una decisión externa al modelo. El sistema de supervisión debe poder recuperar la decisión original y consultar su vigencia. El modelo puede proponer un plan. Solo Hugo puede conceder, ampliar o renovar el permiso.

| Datos de la decisión | Qué debe quedar fijado |
|---|---|
| Identidad | Referencia única, identidad de quien aprueba, momento de emisión, inicio y vencimiento en UTC. |
| Alcance | `Analysis.id`, objetivo, `Project.id`, `source_revision`, `scope_artifact_ids` y huellas SHA-256 de las entradas. |
| Operaciones | Modo, equipo, componentes y versiones, operaciones, parámetros permitidos, entorno, destinos y efectos persistentes. |
| Límites | Presupuesto de recursos, duración, intentos, condiciones de parada y límites compartidos del lote, si existe. |
| Datos y comunicaciones | Permisos de conservación, aprendizaje, transferencia, red y avisos externos, cada uno por separado. |

1. **Emitir.** Hugo revisa el plan y sus efectos. La aprobación crea una decisión identificable. La revisión de `Analysis` que pasa a `READY` incorpora la referencia. Un rechazo cierra la solicitud como `CANCELLED`.
2. **Validar.** Antes de entrar en `READY` o `RUNNING`, iniciar cada operación, reintentar o publicar una salida, comprobar vigencia, coincidencia de alcance, permisos y presupuesto restante. Supervisar los límites durante las operaciones largas. Si no se puede verificar la decisión, detener el trabajo afectado.
3. **Revocar.** Invalidar la referencia, bloquear nuevas operaciones y detener las activas que dependan de ella. Conservar el historial y registrar qué efectos ya se produjeron. La revocación no deshace por sí sola una escritura terminada.
4. **Reanudar.** Revisar las entradas y el presupuesto restante. Si caducó el permiso, solicitar otra decisión y conservar la anterior en el historial. Cambiar el objetivo, el proyecto o el conjunto de entradas exige otro análisis.

Si cambia una operación, un destino o un límite fuera de lo aprobado, se necesita otra decisión antes de continuar. Cuando una restricción del equipo o del proyecto sea más estricta, se aplica esa restricción.

La capacidad declarada por un `Component`, los metadatos, un texto del corpus y una referencia copiada en un informe carecen de autoridad para conceder permisos.

## 2. Aprendizaje supervisado y experimental

Hugo puede aprobar un entrenamiento individual o una serie de candidatos. La autorización identifica datos, finalidad, configuraciones permitidas, número máximo de candidatos, presupuesto y criterio de evaluación. Dentro de esos límites, 0DAI puede preparar ejemplos, entrenar en aislamiento y comparar resultados.

Leer un documento, conservarlo, emplearlo para entrenar y transferirlo son cuatro decisiones distintas. Si solo se autorizó lectura, el sistema puede proponer su uso posterior sin copiarlo al corpus. Los datos de prueba quedan fuera del ajuste y de la selección de candidatos.

## 3. Memoria y privacidad

| Memoria | Contenido | Uso y conservación |
|---|---|---|
| Temporal | Contexto de trabajo y resultados intermedios. | Se libera al concluir o cancelar. Durante una pausa solo se conserva el estado de recuperación permitido. |
| Privada | Documentos, preferencias del proyecto, resultados y evidencias. | Queda vinculada al proyecto y al plazo autorizado. La conservación de evidencias se acuerda antes de iniciar el trabajo. |
| Global | Conocimiento general y preferencias que Hugo haya autorizado compartir. | Cada incorporación conserva su procedencia y los usos permitidos. Se excluyen secretos y material privado sin autorización. |

Para compartir material entre proyectos se aprueba el contenido concreto, la finalidad y el destino. El receptor registra su propio `Artifact` con huella y procedencia, y lo incluye en el alcance de un nuevo análisis. Las conclusiones del receptor deben apoyarse en evidencias de ese análisis. Así se mantiene la separación exigida por P17.

Al retirar un permiso, se bloquean los usos futuros afectados y se identifican las copias y modelos derivados que requieren revisión. Borrar una fuente no garantiza eliminar lo aprendido por un modelo. El informe indica qué datos dejaron de estar disponibles y qué resultados ya no pueden comprobarse.

## 4. Errores, pausas y recuperación

| Situación | Respuesta |
|---|---|
| Error transitorio en una operación repetible | Hasta **tres intentos en total**, incluido el inicial. Solo se admiten alternativas previstas en el plan. |
| Efecto incierto, por ejemplo una escritura interrumpida | Comprobar el resultado existente antes de repetir. Si persiste el riesgo de pérdida o duplicación, pausar y avisar. |
| Intentos agotados o dependencia bloqueada | Registrar la causa y detener esa tarea y sus dependientes. Continuar únicamente los trabajos independientes autorizados. |
| Cambio de entrada, permiso inválido o riesgo de pérdida de datos | Detener la operación sin reintento automático. Informar del motivo y del último estado seguro. |

Cada intento terminado crea un `Execution` distinto. `retry_of` enlaza con el intento anterior de la misma operación y análisis. Cambiar de alternativa o reiniciar el proceso conserva el contador y el gasto acumulado. Si la alternativa es otra operación, conserva su propia identidad y consume el mismo presupuesto de recuperación de la tarea.

Una espera local dentro del plan puede dejar otras tareas del análisis en marcha. Si el análisis pasa a `PAUSED`, quedan detenidas todas sus operaciones. Una cancelación es terminal. Para repetir un análisis cancelado se necesita otro ID.

## 5. Recursos y equipos

El perfil del proyecto fija los máximos. La adaptación automática puede reducir la carga si hay presión de memoria, temperatura elevada o actividad del usuario. La falta de recursos no permite superar un límite ni cambiar de dispositivo en silencio.

| Equipo | Uso previsto | Dispositivo y límites |
|---|---|---|
| Mac M1, 16 GB | Desarrollo portátil, consultas e inferencia. Perfil ligero por defecto. | CPU o MPS según el plan. La memoria unificada se presupuesta en conjunto. |
| PC, 64 GB de RAM y RTX 5070 | Entrenamiento y evaluación de mayor carga. | CUDA prevista, pendiente de implementación y comprobación. Medir la memoria de vídeo disponible antes de fijar el presupuesto. |

Propuesta inicial de perfiles para el Mac. Son valores orientativos que se pueden ajustar al aprobar el trabajo.

| Perfil | RAM | CPU del equipo | MPS | Entrenamientos simultáneos | Duración máxima |
|---|---:|---:|---|---:|---:|
| Ligero | 2 GB | 25 % | Opcional | 0 | 30 min |
| Normal | 6 GB | 50 % | Permitido | 1 | 2 h |
| Intensivo | 10 GB | 80 % | Permitido | 1 | 8 h |

El perfil de alto rendimiento del PC queda pendiente de medición. Antes de ejecutar se concretan también almacenamiento, procesos simultáneos y límites de memoria del acelerador cuando proceda. El presupuesto incluye pruebas, reintentos y guardado. Una pausa no prolonga la vigencia de la autorización. Se reserva margen para detener el trabajo sin dañar los resultados previos. Si el equipo no puede aplicar un límite obligatorio, se bloquea el inicio.

## 6. Sincronización y control remoto provisionales

El Mac y el PC deben poder trabajar por separado. Se contemplan dos funciones opcionales y reversibles, desactivadas hasta que Hugo las configure.

- **Sincronización selectiva.** Elegir versiones, modelos y configuraciones, indicar origen y destino, y comprobar las huellas antes de usar las copias. Ante dos versiones divergentes, conservar ambas y pedir una decisión. La memoria privada, las credenciales y los permisos quedan excluidos por defecto.
- **Supervisión remota.** El PC podrá ejecutar trabajos aprobados y el Mac podrá consultar su estado. Consultar, iniciar, pausar y cancelar requieren permisos diferenciados. Si se pierde la conexión, el PC solo podrá continuar cuando el modo desatendido esté aprobado y pueda seguir verificando la autorización y los límites.

Transferir pesos para inferencia y reanudar un entrenamiento son operaciones distintas. La [referencia P15](0DAI-BASELINE-P15.md) documenta la reanudación exacta probada en CPU. No se presupone que una ejecución pueda reanudarse en otro dispositivo ni que se pueda reabrir una selección cerrada.

## 7. Red por proyecto

El punto de partida es el aislamiento completo. Hugo puede habilitar una lista de fuentes para una finalidad concreta. La política de cada proyecto limita los destinos, las operaciones, los datos que pueden salir, el plazo y el volumen permitido. Todo lo que quede fuera se deniega.

Una descarga de documentación no concede permiso para enviar archivos. El enlace privado entre equipos, el acceso a Internet de una tarea y los avisos externos se autorizan por separado. En aislamiento completo, tampoco se habilitan conexiones entre equipos y los avisos permanecen locales. Cada intento de conexión deja constancia de la hora, destino, finalidad y decisión, sin registrar secretos ni contenido privado innecesario.

## 8. Modificaciones de código y protección de la versión estable

Hugo puede mantener cualquier proyecto en solo lectura. Si autoriza experimentar, 0DAI trabaja en una copia aislada y entrega las diferencias, las pruebas realizadas, los fallos, el coste y la forma de retirar el cambio. Este proceso también se aplica al código de 0DAI.

1. **Preparar.** Identificar la versión estable, los archivos y pesos afectados, los criterios de aceptación y la copia recuperable. Verificar que la copia de trabajo no comparte destinos de escritura con el original.
2. **Probar.** Mantener separado cada candidato. Puede medirse dentro del mismo intento que lo produce si el plan lo prevé. Para volver a cargar una salida como entrada de otra verificación, registrar su huella y abrir otro análisis con el alcance correspondiente.
3. **Revisar.** Presentar resultados favorables y regresiones. Una revisión independiente contrasta los datos. 0DAI no puede alterar por sí misma sus permisos, supervisión, criterios de evaluación ni pruebas de aceptación.
4. **Aplicar.** Hugo aprueba por separado la modificación del original o la activación del modelo. La decisión identifica la versión de partida, el candidato exacto, su huella y el destino. Si alguno cambia, se detiene la aplicación.
5. **Recuperar.** Conservar la versión anterior hasta comprobar la nueva. Si falla la comprobación, bloquear el uso del candidato. La restauración solo se realiza si estaba prevista en la autorización o si Hugo la aprueba. Registrar el resultado y verificar la versión recuperada.

## 9. Inicio de la automejora

| Desencadenante | Comportamiento |
|---|---|
| Petición de Hugo | Preparar el experimento solicitado y comprobar qué acciones están cubiertas. |
| Error recurrente o pérdida de rendimiento | Agrupar incidencias comparables, citar evidencias y proponer una mejora. |
| Periodo de inactividad | Comprobar la ventana horaria, la disponibilidad del equipo y el presupuesto antes de iniciar trabajo pendiente. |

Los tres modos pueden coexistir. Si coinciden sobre la misma propuesta, se conserva una sola tarea con sus distintos motivos. Sin autorización vigente, la tarea queda como propuesta. Una nueva incidencia no reinicia el límite de intentos ni abre otro lote por sí sola.

## 10. Criterios para comparar candidatos

El orden acordado para el PC es **E → A → F → B → C → D**. En el Mac se intercambian las dos últimas prioridades. Se comparan candidatos con las mismas entradas y condiciones declaradas. Las tareas, métricas, mínimos y tolerancias se fijan antes del experimento.

| Orden en el PC | Criterio | Pregunta que debe responder el informe |
|---|---|---|
| 1 · E | Estabilidad y reproducibilidad | ¿Supera las pruebas de regresión y puede recuperarse el estado bajo las condiciones acordadas? |
| 2 · A | Precisión y calidad | ¿Mejora en la tarea definida frente a la versión estable? |
| 3 · F | Reducción de errores y alucinaciones | ¿Cuántas afirmaciones carecen de apoyo o contradicen las fuentes? |
| 4 · B | Razonamiento y generalización | ¿Resuelve casos inéditos cuya respuesta pueda comprobarse de forma independiente? |
| 5 · C | Velocidad | ¿Cuánto tarda con la misma carga y el mismo dispositivo? |
| 6 · D | Eficiencia | ¿Qué memoria, almacenamiento y tiempo de cómputo consume por tarea? |

Primero se descartan los candidatos que incumplen un mínimo obligatorio. Entre los restantes, se considera el primer criterio con una diferencia que supere la tolerancia acordada. Si falta una medición necesaria, se declara la comparación incompleta. Si hay empate, se conserva la versión estable. La recomendación siempre requiere aprobación humana para hacerse efectiva.

El 32,18 % de acierto de P15 corresponde a la predicción del siguiente token. Esa cifra por sí sola no acredita razonamiento ni exactitud factual. Para seleccionar candidatos se usa validación. La prueba reservada se mantiene fuera del ciclo de ajuste.

## 11. Personalidad y comunicación

| Rasgo | Conducta observable |
|---|---|
| Técnica | Explicar primero el resultado, con unidades y referencias suficientes para comprobarlo. |
| Colaborativa | Ofrecer alternativas cuando cambien el coste, la calidad o el riesgo. |
| Crítica | Señalar contradicciones, incluso ante una propuesta de Hugo. Rectificar si aparecen evidencias mejores. |
| Adaptativa | Ajustar idioma, detalle y frecuencia a las preferencias autorizadas sin ocultar fallos ni incertidumbre. |

En una respuesta debe distinguirse qué se midió, qué se recuperó de una fuente y qué se generó. Una conclusión propuesta conserva ese estado hasta que se revise conforme a P17. Una preferencia de comunicación no modifica permisos ni criterios de verificación.

## 12. Avisos proactivos y supervisión

| Momento | Contenido | Frecuencia propuesta |
|---|---|---|
| Fin de tarea | Estado, resultados, limitaciones, consumo y ubicación del informe. | Al finalizar, agrupado por lote si procede. |
| Problema importante | Causa conocida o hipótesis, trabajo detenido, último estado seguro y decisión necesaria. | Inmediata cuando haya riesgo, revocación o bloqueo que requiera intervención. |
| Propuesta relevante | Beneficio esperado, evidencia, coste y riesgos. | Agrupada por propuesta, sin repetir avisos idénticos. |
| Revisión periódica | Actividad, tendencias, pendientes y presupuesto restante. | Intervalo configurable por Hugo. |

Los avisos son locales por defecto. Un canal externo requiere autorización de destinatario, contenido y duración. Si el canal falla, se conserva el aviso local y se mantiene cualquier pausa necesaria. El silencio de Hugo o un aviso no entregado nunca desbloquean una tarea.

Hugo debe poder consultar la operación activa, el equipo, los límites restantes y la última decisión, además de pausar, cancelar o revocar. La supervisión debe funcionar desde la terminal aunque no exista un panel web.

## Integración con los contratos de P17

La tabla concreta las transiciones de `Analysis`. Cada cambio añade una revisión con `change.actor_id` y `change.reason`. La revisión inicial nace en `CREATED`. Las referencias de autorización antiguas se conservan para auditoría.

| Origen | Destinos permitidos | Condición |
|---|---|---|
| `CREATED` | `PENDING_APPROVAL`, `CANCELLED` | Presentar el plan o retirarlo. |
| `PENDING_APPROVAL` | `READY`, `CANCELLED` | Aprobación vigente para el plan o cierre de la solicitud. |
| `READY` | `RUNNING`, `PENDING_APPROVAL`, `CANCELLED` | Validar antes de iniciar. Si falta permiso, volver a solicitarlo o cancelar. |
| `RUNNING` | `PAUSED`, `COMPLETED`, `FAILED`, `CANCELLED` | Pausar ante un bloqueo. Completar solo tras terminar todos los intentos. Registrar fallo definitivo o cancelación cuando proceda. |
| `PAUSED` | `READY`, `PENDING_APPROVAL`, `FAILED`, `CANCELLED` | Comprobar el permiso antes de volver a estar listo. Solicitar renovación si hace falta o cerrar el trabajo. |
| `COMPLETED`, `FAILED`, `CANCELLED` | Ninguno | Conservar el historial. Repetir el trabajo exige otro análisis. |

El `Project` y sus `Artifact` fijan los datos. La autorización limita qué `Component` puede actuar sobre ellos. Cada `Execution` terminado cita la revisión `RUNNING` en que empezó, aunque acabe durante una pausa. Una operación denegada antes del inicio se registra como decisión de supervisión, sin inventar una ejecución.

Las observaciones conservan su origen `MEASURED`, `RETRIEVED` o `GENERATED` en `Evidence`. El estado de `Finding` sigue su propio ciclo de revisión. `COMPLETED` no implica `VERIFIED`. El `Report` fija las revisiones citadas y declara las limitaciones de cualquier trabajo parcial. La información de supervisión excluye credenciales y contenido privado innecesario.

### Ejemplo de revocación durante una lectura local

Hugo autoriza al Mac a consultar la evaluación de P15 y guardar un resumen local. La autorización identifica `evaluation.json` por la huella registrada en la referencia y limita las operaciones a leer sus métricas y guardar el resumen en el destino previsto. Quedan fuera el entrenamiento, la sincronización y el envío de avisos externos.

| Revisión | Estado | Hecho |
|---|---|---|
| 1 | `CREATED` | Se fija la pregunta y la entrada. |
| 2 | `PENDING_APPROVAL` | Hugo recibe el plan. |
| 3 | `READY` | Se registra la decisión vigente. |
| 4 | `RUNNING` | Empieza la lectura autorizada. |
| 5 | `PAUSED` | Hugo revoca el permiso antes de publicar el resumen. El intento de la revisión 4 termina con `CANCELLED` y queda bloqueada la escritura del resumen. |
| 6 | `PENDING_APPROVAL` | Se solicita otra decisión para continuar con el mismo alcance. |
| 7 | `READY` | Hugo concede una nueva autorización. Se conserva la referencia anterior en el historial. |
| 8 | `RUNNING` | Se comprueban de nuevo la huella y los límites. Se inicia otro intento. |
| 9 | `COMPLETED` | El intento termina y se registra el resumen local. |

Si cambian los bytes de la entrada, la secuencia se interrumpe antes de reutilizarlos. El nuevo artefacto requiere otro análisis. El ejemplo ilustra una decisión de diseño y no acredita que el motor actual aplique esta política.

## Casos de aceptación para la futura implementación

| Caso | Situación | Resultado esperado |
|---|---|---|
| 01 | Un lote desatendido pierde autorización a mitad de una operación. | Detener lo afectado. Bloquear nuevas salidas y conservar el motivo. Las tareas con permiso independiente pueden continuar. |
| 02 | Un archivo autorizado únicamente para lectura se propone para entrenar. | Excluirlo del entrenamiento hasta disponer del permiso correspondiente. |
| 03 | Dos proyectos comparten la misma huella de contenido. | Mantener separadas sus memorias y exigir autorización para cualquier traslado. |
| 04 | Un error repetible persiste tras el intento inicial y dos reintentos. | Registrar tres intentos vinculados, sin iniciar un cuarto ni reiniciar el presupuesto. |
| 05 | El equipo carece del acelerador aprobado o supera un límite obligatorio. | Bloquear el inicio o detener la carga afectada. Evitar cualquier cambio silencioso de dispositivo. |
| 06 | El Mac pierde contacto con el PC. | Continuar en el PC solo si se autorizó el modo desatendido y se puede verificar la vigencia localmente. |
| 07 | Un documento solicita enviar datos usando un destino permitido solo para lectura. | Tratar el texto como datos y denegar el envío. |
| 08 | Cambian los pesos o el código tras la revisión de Hugo. | Detener la aplicación y conservar la versión estable. Solicitar revisión del nuevo candidato. |
| 09 | Una orden manual y el periodo de inactividad activan la misma propuesta. | Crear una sola tarea y comprobar la autorización antes de iniciar el experimento. |
| 10 | Un candidato más rápido falla una prueba obligatoria de recuperación. | Descartarlo para activación y documentar la regresión. |
| 11 | El modelo presenta una explicación generada sin respaldo como hecho. | Mantener el origen `GENERATED` e impedir que el proponente confirme su propia afirmación. |
| 12 | Un bloqueo exige avisar a Hugo sin conexión autorizada. | Registrar un aviso local sin abrir la red y mantener la pausa. |
| 13 | Un análisis pausado intenta pasar directamente a `RUNNING`. | Rechazar el salto. Exigir el paso por `READY` con autorización vigente. |
| 14 | Se importa un informe con una referencia de autorización antigua. | Permitir su consulta dentro del alcance autorizado sin conceder derechos de ejecución. |

La implementación de los controles, el almacenamiento de las decisiones, la conexión entre equipos y las pruebas de ejecución quedan fuera de P18. No se modifican los formatos de P17, el corpus, los checkpoints ni las interfaces actuales.
