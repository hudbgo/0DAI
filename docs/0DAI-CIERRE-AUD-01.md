# 0DAI · Revisión de cierre de AUD-01

**21 de diciembre de 2026 · CONTEXTO-0DAI-AUD-021 · Windows x64**

Los trece hallazgos de la [auditoría original](0DAI-AUDITORIA-P0-P21.md) tienen corrección y pruebas locales. Las siete fases se han revisado hasta A13. P22 sigue pendiente de decisión. Esta copia carece de `.git`, por lo que la revisión se refiere al árbol local.

## Cambios y comprobaciones

| Fase | Hallazgo | Evidencia |
|---|---|---|
| 1 | A01 · Límites de cita | [Formato reversible](../engine/data/code_view.py) y [pruebas](../tests/test_code_view.py). Las dos vistas de 61 bytes daban 30 tokens cada una. Con el BPE de P15 dan 37 y 41 antes de controles adicionales. Se recuperaron los campos originales y las citas (0, 3) y (1, 1). |
| 1 | A02 · Equivalencia | [Decisión](../engine/inspection/comparison.py) y [regresión](../tests/test_comparison.py). Con 10.000 remuestreos y semilla 20, el empate 24/30 produjo un intervalo de −23,33 a +23,33 puntos. Resultado inconcluso en A, sin desempate por recursos. |
| 2 | A03 · Validación pendiente | [Motor](../engine/training/language.py) y [pruebas de reanudación](../tests/test_language_training.py). Antes quedaba `best_step=None`. Ahora se valida una vez en el paso 1 sin repetir entrenamiento. Pasaron también el reintento tras dos vencimientos, la actualización de un mejor paso anterior y el corte durante la publicación. |
| 2 | A04 · Cierre exclusivo | [Bloqueo local](../engine/training/run_lock.py) y [evaluador](../experiments/evaluate_language.py). Un segundo proceso quedó excluido tanto del entrenamiento como de la evaluación. Tras interrumpir al titular se pudo publicar el informe. Se comprobaron las huellas, la exclusión de escrituras posteriores y el rechazo de un historial alterado. |
| 2 | A12 · Presupuesto | [Registro de tiempo](../engine/training/run_lock.py). Antes se podía avanzar sin tiempo restante. Ahora se rechaza el intento sin modificar los archivos del candidato. Pruebas con guardado lento, registro de intento cortado y checkpoint anterior sin registro. |
| 3 | A05 · Importación | [Control de importación](../tests/test_imports.py). Importar los tres ejemplos conserva el estado aleatorio, sin crear capas, guardar pesos ni imprimir resultados. XOR se puede ejecutar explícitamente. |
| 3 | A06 · Portabilidad | [Neurona](../tests/test_gpu.py) y [red](../tests/test_network.py) comprobadas en CPU. Sus pruebas MPS tienen una condición de disponibilidad explícita. |
| 4 | A08 · Manifiesto | [Publicación](../experiments/prepare_corpus.py) y [prueba de corte](../tests/test_prepare_corpus.py). Antes quedaba una fila parcial. Ahora se puede reintentar y se rechaza sobrescribir el resultado. |
| 4 | A09 · Importación | [Importador](../experiments/ingest_documents.py) y [pruebas](../tests/test_ingest_documents.py). Un fallo tras la primera fila deja cero altas. El reintento incorpora dos y la repetición reconoce ambos duplicados. |
| 4 | A10 · Procedencia | [DocumentStore](../engine/data/storage.py) mantiene un contenido y dos procedencias con licencias y usos separados. Una importación fallida conserva el origen previo. Se usaron exclusivamente bases temporales para las escrituras. |
| 5 | A11 · Contexto | [Terminal](../experiments/complete.py) y [pruebas](../tests/test_complete.py). En el límite se conserva el silencio. Con cinco tokens y cuatro posiciones se avisa por la salida de error y se conservan los últimos cuatro, sin mostrar el texto descartado. |
| 6 | A07 · CUDA | [Prueba de entrenamiento](../tests/test_language_training.py) en RTX 5070. Cuatro pasos continuos y dos más dos con reanudación dieron exactamente los mismos pesos, optimizador, progreso y estados aleatorios de CPU y CUDA. Selección explícita con `--device cuda`. |
| 7 | A13 · Recuperación | [Guía](../README.md), [verificador](../main.py) y [prueba del inventario](../tests/test_main.py). Se cargó P15 en Windows y se comprobó otra copia temporal de código, corpus y ejecución sintéticos desde procesos independientes con `--check-only`, evaluación final, información y generación. |

A01 y A02 cubren el formato de entrada y la regla de decisión. El preparador completo por familias, el evaluador de cinco tareas y el extractor estructural de P19–P21 siguen siendo desarrollos futuros.

## Resultados en este PC

Python 3.13.17 de Python Software Foundation, tokenizers 0.21.4 y dos instalaciones separadas de PyTorch 2.8.0. En ambas, `uv pip check` confirmó la compatibilidad de los 29 paquetes instalados. No se modificaron el controlador NVIDIA ni la política de integridad de Windows.

| Entorno | Casos | Superados | Omitidos | Fallos |
|---|---:|---:|---:|---:|
| `.venv313` · PyTorch CPU | 111 | 105 | 6 | 0 |
| `.venv/cuda` · PyTorch cu128 | 111 | 106 | 5 | 0 |

La batería es la misma. La segunda ejecución añade la prueba real de reanudación CUDA. Las pruebas que fijan CPU siguen en CPU. En ambos entornos se omitieron dos casos MPS y tres que necesitan crear enlaces simbólicos en Windows (error 1314). El control simulado de una entrada simbólica se ejecutó. No se habilitaron privilegios adicionales. Las instrucciones para contrastar MPS en el Mac están en el [README](../README.md).

```powershell
.\.venv313\Scripts\python.exe -B main.py --verify-p15
.\.venv313\Scripts\python.exe -B -m unittest discover -s tests -t . -v
.\.venv\cuda\Scripts\python.exe -B -m unittest discover -s tests -t . -v
```

## Verificación de P15 en lectura

Coinciden las 11 huellas del [inventario de P15](0DAI-BASELINE-P15.md) y las 519 entradas de origen de CPython. El manifiesto reconstruido en memoria coincide con el existente. SQLite devolvió `ok` en la comprobación de integridad. Se contrastaron 431 documentos de entrenamiento, 55 de validación y 31 de prueba. La base de P15 conserva su esquema original.

Se utilizó el modelo ya seleccionado, `large`, paso 7908 y 3.401.856 parámetros. El informe original y los pesos permanecen intactos. Se comprobó el resultado histórico sin generar una nueva selección.

| Dispositivo | Partición | Aciertos | Pérdida por token | Diferencia de pérdida frente al informe |
|---|---|---:|---:|---:|
| CPU | Validación | 89.092 / 270.689 | 3,69343587 | +0,00000119 |
| RTX 5070 | Validación | 89.092 / 270.689 | 3,69343693 | +0,00000224 |
| CPU | Prueba | 63.442 / 197.150 | 3,68592863 | +0,00000110 |

Los totales de aciertos coinciden. Las pérdidas difieren ligeramente entre entornos. No se comprobó igualdad de cada logit. La medida sobre prueba es una reproducción histórica. No se usó para ajustar el modelo.

## Compatibilidad y vuelta atrás

- Las ejecuciones nuevas guardan `budget.jsonl` junto a los checkpoints. Tras una interrupción abrupta el cómputo conservador puede incluir el tiempo que el equipo estuvo parado. El bloqueo requiere un sistema de archivos local y que los procesos usen el motor actualizado.
- Los checkpoints conservan el identificador de formato. En reintentos puede aparecer `previous_timeout` para recuperar el registro anterior y en CUDA se guarda `cuda_rng`. Usa la misma versión del motor y el mismo dispositivo para continuar una ejecución. Guarda una copia íntegra antes de cambiar de versión.
- El almacén genérico añade `document_origins` solo al detectar otra procedencia. El código anterior desconoce los orígenes adicionales. Para volver a él conserva primero la base ampliada y usa una copia anterior de la base. No se migró ninguna base real.
- La copia local `.venv/audit-before/` conserva los 19 archivos previos a esta intervención, con A01 y A02 ya aplicados. Para retirar los cambios compara cada archivo con su copia y revierte solo las diferencias de esta revisión. Las rutas nuevas son `engine/training/run_lock.py`, `tests/test_imports.py`, `tests/test_main.py` y este informe. Conserva cualquier cambio posterior. La copia previa se perderá si se elimina `.venv`.
