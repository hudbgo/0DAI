# 0DAI · Auditoría técnica de P0 a P21

**CONTEXTO-0DAI-AUD-021** · 21 de diciembre de 2026 · Informe AUD-01 · Versión 1.0

**Dictamen.** Conservar el núcleo y la referencia P15. Los artefactos locales comprobados están íntegros. Antes de otro entrenamiento grande conviene resolver cuatro hallazgos de prioridad alta que afectan a la validez de la evaluación y a la recuperación del entrenamiento. Los trece hallazgos siguen abiertos a fecha del informe.

## Cómo retomar el trabajo

En una sesión nueva se puede pedir lo siguiente.

> Lee AGENTS.md y docs/0DAI-AUDITORIA-P0-P21.md. Confirma el identificador de contexto, comprueba qué ha cambiado desde la auditoría y empieza por diagnosticar A01 en solo lectura. Presenta el plan antes de editar. Deja Git a Hugo.

Este informe recoge una instantánea del directorio local. Las autorizaciones anteriores no se trasladan a la siguiente sesión. Antes de dar por resuelto un hallazgo, registrar la versión revisada, el caso reproducido, la comprobación posterior y sus límites. Mantener el informe original como referencia histórica.

## Alcance y límites

Se revisaron el código, los documentos, los inventarios, los registros de entrenamiento y la integridad de los artefactos. Se usaron lecturas locales, análisis sintáctico con Python 3.13.18, SQLite en modo de solo lectura y comprobaciones independientes sobre ejemplos sintéticos. Se verificaron los contenedores de checkpoints sin deserializar sus modelos. No se ejecutó código del proyecto durante esta auditoría.

Se identificaron 72 métodos de prueba en 13 módulos y tres scripts adicionales en `tests/`. Las 24 pruebas superadas anteriormente durante P19-R1 cubrieron tokenizador, datos de lenguaje y guardado. Queda pendiente ejecutar la batería completa de forma controlada. También quedan pendientes la reproducción de las métricas por inferencia, la recuperación en otro equipo y la comparación entre dispositivos. No se comprobó el estado del repositorio remoto.

## Arquitectura y avance

No hay un registro completo que asigne cada archivo a un paso concreto entre P0 y P14. Para ese periodo se describe lo observable por componentes.

| Etapa | Estado y evidencia |
|---|---|
| Fundamentos y experimentos | [BaseNetwork](../interfaces/base_network.py) define la interfaz de red. [Trainer](../engine/training/trainer.py) gestiona los experimentos supervisados. La neurona, XOR, la inspección de contribuciones y el [codificador por promedio](../core/text/encoder.py) son referencias experimentales. El [clasificador contextual](../core/language/classifier.py) utiliza el último token válido. |
| Datos y lenguaje | [LocalSource](../engine/data/sources/local.py) recoge textos. El [preparador](../experiments/prepare_corpus.py) verifica procedencia y reparte por huella. [build](../experiments/build_corpus.py) prepara SQLite. [Corpus.iter_texts](../engine/data/corpus.py) comprueba cada partición. El [tokenizador](../experiments/train_tokenizer.py) se ajusta con entrenamiento y admite recuperación de una publicación pendiente. |
| Modelo generativo | [DocumentLanguageDataset](../core/language/dataset.py) conserva los límites de documento. El [Transformer causal](../core/language/model.py) comparte los pesos de entrada y salida. El [motor de lenguaje](../engine/training/language.py) conserva progreso, optimizador y estado aleatorio. [evaluate_run](../experiments/evaluate_language.py) elige por validación. La [terminal](../experiments/complete.py) ofrece continuación y búsqueda independiente sobre entrenamiento. |
| P15–P16 | [Referencia e inventario](0DAI-BASELINE-P15.md) comprobados localmente. El prototipo anterior de 476 tokens y sus pesos son una pareja separada. |
| P17–P18 | [Contratos](0DAI-CONTRACTS-P17.md) y [política de autonomía](0DAI-AUTONOMY-P18.md) en diseño. Coinciden las transiciones de análisis y las cuatro evidencias de ejemplo de P17 con el informe P15. Quedan por implementar los controles de autorización, almacenamiento y supervisión. |
| P19–P21 | [Corpus por familias](0DAI-CODE-CORPUS-P19.md), [evaluación de cinco tareas y abstención](0DAI-EVALUATION-P20.md) y [estructura del código](0DAI-CODE-STRUCTURE-P21.md) especificados. Faltan el preparador, el evaluador y el extractor. Los 12 recuentos propuestos en P21 pierden orden e identidad de los extremos. La proyección neuronal sigue siendo experimental. |

El objetivo es una base neuronal propia y compartida para dos especializaciones futuras de investigación autorizada. Aún no se ha demostrado comprensión de programas, verificación autónoma de conclusiones ni automejora. Los 81 casos de aceptación de P17 a P21 se distribuyen en 11, 14, 27, 12 y 17 respectivamente. Son requisitos para implementaciones futuras.

## Evidencias verificadas

- Los 61 archivos Python examinados se pudieron analizar sintácticamente. Los 43 enlaces locales de las siete fichas técnicas originales resolvían a archivos existentes.
- Coincidieron los 519 archivos del inventario de CPython, incluidos 517 documentos, la licencia y la ficha de procedencia. SQLite devolvió `ok` en `integrity_check`. Se contrastaron contenido, metadatos y reparto de los 517 documentos, con 431 de entrenamiento, 55 de validación y 31 de prueba.
- Las 11 huellas SHA-256 de P15 coincidieron con [el inventario de P16](0DAI-BASELINE-P15.md#inventario-sha-256). El vocabulario tiene 8.192 entradas. Los cinco contenedores de pesos revisados superaron la comprobación CRC. Para cada candidato de P15 los 68 bloques binarios de `best.pt` aparecían también en `last.pt`.
- Los dos historiales contienen 35 registros cada uno, con progreso coherente y 7.934.691 objetivos acumulados en tres épocas. El mejor paso fue 7.908 en ambos casos.

| Modelo | Parámetros | Pérdida de validación | Acierto de validación |
|---|---:|---:|---:|
| base | 1.874.688 | 3,9088 | 30,69 % |
| large | 3.401.856 | 3,6934 | 32,91 % |

El [informe de evaluación](../models/language/cpython-v1/evaluation.json) seleccionó `large` por la menor pérdida. Registra 63.442 aciertos sobre 197.150 objetivos de prueba, un **32,18 % de acierto del siguiente token**. El entrenamiento registrado usó CPU. Una ventana completa de `large` tiene entradas y objetivos de forma `[4, 256]`, estados `[4, 256, 192]` y logits `[4, 256, 8192]`. La pérdida ignora objetivos `-100`. Estas métricas corresponden a documentación de CPython.

## Prioridad alta

### A01 · La entrada puede ocultar los límites necesarios para citar

**Reproducido con texto sintético.** [P19](0DAI-CODE-CORPUS-P19.md#L180) une fragmentos mediante LF. [P20](0DAI-EVALUATION-P20.md#L48) exige citar el fragmento y la línea local. [P21](0DAI-CODE-STRUCTURE-P21.md#L32) numera fragmentos desde 0 y líneas desde 1.

```json
{
  "vista_a": ["x = 1\n\ny = 2\n"],
  "vista_b": ["x = 1\n", "y = 2\n"],
  "prompt": "¿En qué fragmento y línea local se asigna y?"
}
```

Al unir cada lista y añadir un LF y la pregunta se obtienen los mismos 61 bytes, con SHA-256 `abdd5e64df5450b7838d19c300560b96eb1fc453cf567b80ee2c7fe13ddac21a`. La cita correcta cambia de (0, 3) a (1, 1). El evaluador podría penalizar una respuesta indistinguible para el modelo.

**Criterio de cierre.** Usar coordenadas visibles inequívocas o numeración global con correspondencia privada. Verificar que entradas idénticas admiten las mismas citas, que no se filtran etiquetas y que se recalcula el presupuesto de tokens.

### A02 · Un empate puntual puede ocultar incertidumbre decisiva

**Reproducido por simulación.** La [regla de P20](0DAI-EVALUATION-P20.md#L141) pasa al siguiente criterio si la diferencia puntual no supera la tolerancia. Dos sistemas aciertan 24 de 30 familias cada uno. En orden de ID, ambos aciertan las primeras 18, el candidato gana las seis siguientes y pierde las seis restantes. Con el mismo patrón en todas las tareas hay un solo grupo de remuestreo.

Aplicando [los 10.000 remuestreos de P20](0DAI-EVALUATION-P20.md#L120), semilla 20 y posiciones 250 y 9.750, la diferencia media es cero y el intervalo va de −23,33 a +23,33 puntos porcentuales. La regla permitiría llegar a velocidad sin acreditar equivalencia en calidad. Son datos sintéticos.

**Criterio de cierre.** Distinguir equivalencia, superioridad e incertidumbre. Exigir evidencia de equivalencia dentro del margen antes de desempatar por recursos. Este ejemplo debe quedar inconcluso. Probar también igualdad precisa, mejora y regresión.

### A03 · La última validación puede quedar sin repetir tras un corte

**Riesgo identificado por lectura.** En [train](../engine/training/language.py#L209) se incrementa la época antes de validar. Si vence el plazo, se registra `validation_timeout` y se guarda el avance. Al reanudar con el mismo límite, la condición del bucle puede impedir validar los últimos pesos. El mejor modelo anterior puede quedar seleccionado sin esa comparación.

**Criterio de cierre.** Simular el vencimiento durante la última validación y reanudar sin añadir épocas. Completar la validación pendiente exactamente una vez, sin actualizar pesos ni repetir lotes. Comprobar el mejor paso y la coherencia de los tres archivos de ejecución.

### A04 · Entrenamiento y evaluación final pueden solaparse

**Riesgo identificado por lectura.** [RunFiles](../engine/training/language.py#L88) comprueba la existencia de `evaluation.json` al abrir la ejecución. [evaluate_run](../experiments/evaluate_language.py#L72) comprueba y publica por separado. Un entrenador ya iniciado puede seguir escribiendo durante el cierre. La protección por archivo no garantiza una instantánea común. No se observaron discrepancias en P15.

**Criterio de cierre.** Coordinar escritores y cierre por ejecución. Simular dos procesos y un corte. Verificar que la evaluación siempre corresponde a los pesos, historial y paso seleccionados y que el cierre impide escrituras posteriores.

## Prioridad media

Hallazgos por revisión del código y del árbol local. La última columna describe comprobaciones pendientes.

| ID | Evidencia e impacto | Criterio de cierre |
|---|---|---|
| A05 | [test_gpu](../tests/test_gpu.py), [test_network](../tests/test_network.py) y [test_xor](../tests/test_xor.py) entrenan al importarse. El descubrimiento global puede iniciar trabajo inesperado. | Importar los tres sin entrenamiento, escrituras ni cambios de semilla. |
| A06 | Los dos primeros scripts fuerzan MPS. Pueden fallar en CPU o en el PC. | Separar controles portátiles y específicos de MPS. Declarar las omisiones por dispositivo. |
| A07 | [choose_device](../engine/training/language.py#L23) solo admite CPU y MPS. La RTX 5070 queda sin aprovechar. | Verificar selección explícita, memoria disponible, entrenamiento y reanudación en el PC con CUDA cuando se autorice. |
| A08 | [prepare](../experiments/prepare_corpus.py#L90) crea el manifiesto directamente en destino. Un corte puede dejarlo incompleto y bloquear el reintento. | Interrumpir durante la escritura y comprobar publicación completa y exclusiva tras reintentar. |
| A09 | [ingest](../experiments/ingest_documents.py#L11) usa [DocumentStore.add](../engine/data/storage.py#L44), que confirma cada fila. Un fallo deja una importación genérica parcial. La construcción de CPython usa una base temporal independiente. | Simular fallo intermedio y exigir reversión completa o progreso explícito recuperable sin duplicados. |
| A10 | La clave por contenido y `INSERT OR IGNORE` conservan un solo origen en el almacén genérico. Se puede perder trazabilidad de permisos distintos. | Importar dos orígenes del mismo texto, conservar ambos y comprobar que la deduplicación no amplía permisos. |
| A11 | [complete](../experiments/complete.py#L80) conserva únicamente los últimos tokens que caben. La terminal no comunica la pérdida de contexto. | Comprobar el límite exacto y una entrada que lo supere. Informar del recorte o rechazarlo según el perfil. |
| A12 | [train](../engine/training/language.py#L148) reinicia el plazo por invocación. El presupuesto total previsto en [P18](0DAI-AUTONOMY-P18.md#L97) puede superarse al reanudar. | Contabilizar tiempo acumulado, validación, reintentos y guardado. Probar una reanudación sin presupuesto restante. |
| A13 | [README.md](../README.md) y [main.py](../main.py) están vacíos. Los puntos de entrada están dispersos en experimentos. | Documentar instalación, compatibilidad, comandos vigentes y recuperación en otro equipo. Aclarar el papel de `main.py`. |

## Orden recomendado para continuar

1. Resolver A01 y A02 antes de congelar el corpus o los criterios de comparación. Conservar los dos contraejemplos como pruebas de regresión.
2. Reproducir A03 y A04 en directorios temporales con datos sintéticos. Revisar A12 en el mismo recorrido de recuperación.
3. Aislar A05 y A06 antes de cualquier descubrimiento global. Aprobar una batería de pruebas por dispositivo y registrar resultados y omisiones.
4. Revisar A08–A10 con fuentes sintéticas y una base temporal. Resolver A11 antes de interpretar respuestas sobre entradas largas.
5. Validar A07 en el PC y completar A13 con una comprobación independiente de recuperación.
6. Planificar por separado el preparador P19, el evaluador P20 y el extractor P21. Mantener P15 congelado como referencia de lenguaje.

**Punto de parada.** AUD-01 conserva el diagnóstico. No se aplicaron correcciones ni se iniciaron entrenamientos. El siguiente objetivo recomendado es A01.
