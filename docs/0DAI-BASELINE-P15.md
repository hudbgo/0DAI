# 0DAI · Referencia P15 · CPython v1

El modelo seleccionado es `large` en el paso 7.908. El criterio fue la menor pérdida sobre los 55 documentos de validación. Solo después se evaluó al ganador sobre los 31 documentos de prueba. El [informe original](../models/language/cpython-v1/evaluation.json) conserva las métricas sin redondear y las continuaciones generadas.

Esta ficha identifica el estado local del 20 de diciembre de 2026. **El commit `3d705eb3a60e6273fe9037577906e14999898869` por sí solo no permite recuperar P15.** Los hashes permiten comprobar una copia, pero hace falta conservar los archivos.

## Qué se ha demostrado

0DAI genera continuaciones que reproducen el estilo de la documentación de CPython en inglés. En prueba acertó 63.442 de 197.150 predicciones del siguiente token. Puede repetir palabras, inventar APIs y mezclar conceptos. Esta evaluación no mide exactitud de respuestas, razonamiento ni capacidad de análisis de seguridad.

En la terminal, `/buscar` realiza una búsqueda por palabras en documentos de entrenamiento y muestra archivo, línea, revisión y origen. Las referencias corresponden al texto recuperado. El generador funciona por separado.

## Modelos y entrenamiento

Transformer causal de cuatro bloques con normalización previa, conexiones residuales, atención multícabeza con máscara triangular y red de dos capas con GELU. Usa embeddings posicionales aprendidos, dropout de 0,1 y pesos compartidos entre el embedding de tokens y la proyección de salida.

| Configuración | base | large |
|---|---:|---:|
| Parámetros | 1.874.688 | 3.401.856 |
| Dimensión del modelo | 128 | 192 |
| Cabezas de 32 dimensiones | 4 | 6 |
| Dimensión intermedia | 512 | 768 |
| Tiempo registrado en CPU | 600 s | 860 s |
| Pico de memoria residente | 595 MiB | 659 MiB |

Ambos se entrenaron desde cero en CPU con Python 3.13.18 y PyTorch 2.8.0. Hugo comprobó la inferencia de `large` con MPS en el Mac. La prueba de reanudación exacta se hizo en CPU con un modelo pequeño y comparó 100 pasos continuos con 50 + 50.

- El corpus `datasets/cpython-3.13-split-v1/` contiene 431 documentos de entrenamiento con 2.645.328 tokens, 55 de validación y 31 de prueba.
- El tokenizador BPE de bytes se ajustó en entrenamiento. Sus 8.192 entradas incluyen `<pad>` (0), `<unk>` (1), `<bos>` (2) y `<eos>` (3).
- Cada ventana cubre un solo documento. El lote completo tiene entradas y objetivos de forma `[4, 256]` y logits de forma `[4, 256, 8192]`. La entropía cruzada ignora el relleno con objetivo `-100`.
- Cada época recorre 10.544 ventanas sin reemplazo, con semilla 42 más el índice de época desde cero. Son 2.644.897 predicciones por época y 7.934.691 en tres épocas. Se usó AdamW con tasa 0,0003 y límite de norma de gradiente 1,0.
- El límite fue de 2.700 segundos por modelo. Ambos completaron las tres épocas. Los registros de [base](../models/language/cpython-v1/base/metrics.jsonl) y [large](../models/language/cpython-v1/large/metrics.jsonl) recogen el progreso y las validaciones.

## Resultados y comparaciones futuras

| Partición | Modelo | Pérdida por token | Perplejidad | Acierto |
|---|---|---:|---:|---:|
| Entrenamiento, muestra fija | base | 3,7017 | 40,52 | 31,90 % |
| Entrenamiento, muestra fija | large | 3,4114 | 30,31 | 34,91 % |
| Validación | Unigrama | 6,8939 | 986,20 | 3,57 % |
| Validación | base | 3,9088 | 49,84 | 30,69 % |
| Validación | large | 3,6934 | 40,18 | 32,91 % |
| Prueba | Unigrama | 6,8989 | 991,18 | 3,48 % |
| Prueba | large | 3,6859 | 39,88 | 32,18 % |

El unigrama usa frecuencias de objetivos de entrenamiento con una observación añadida por token. La muestra de entrenamiento usa semilla 101, 256 lotes de cuatro ventanas y 254.835 objetivos. La validación completa suma 270.689 objetivos. La diferencia de pérdida entre validación y muestra de entrenamiento de `large` fue de 0,2820.

Para comparar una variante, conservar corpus, particiones, tokenizador, contexto, presupuesto de entrenamiento y evaluación por objetivo real. Registrar dispositivo, tiempo y memoria. Comparar primero la pérdida de validación con 3,6934 y revisar acierto, repeticiones y errores factuales en los mismos ejemplos. Si cambia la tokenización, establecer otra referencia antes de comparar perplejidades por token. Mantener la prueba fuera del ajuste de modelos y reservar datos inéditos si sus resultados ya han guiado decisiones.

## Recuperación en otro equipo

1. Recuperar en un directorio aparte el código local de P15, el corpus y los artefactos indicados abajo. Comprobar los SHA-256 desde la raíz antes de cargar pesos. Si alguno difiere, conservar ambas copias y revisar su procedencia.
2. Con el entorno compatible, consultar la selección con el comando siguiente. Deben aparecer `large`, paso 7908, 3.401.856 parámetros y pérdida de validación 3,6934.
3. Para inferencia se usa `large/best.pt` junto con `evaluation.json` y el corpus. Cada `last.pt` conserva también optimizador, progreso, historial y estado aleatorio. El motor bloquea la reanudación en una ejecución cerrada con `evaluation.json`. Conservar P15 intacto y usar otro directorio para futuros entrenamientos.

```bash
.venv313/bin/python -B -m experiments.complete --corpus datasets/cpython-3.13-split-v1 --run models/language/cpython-v1 --device cpu --info
```

### Inventario SHA-256

Desde la raíz se puede consultar cada huella mediante `shasum -a 256 RUTA`.

```text
f6d360bf86ab61f878865f5097b7eda4861428774d39dac8f891cdefa5cb03f8  models/language/cpython-v1/base/best.pt
48b4f9806bb6dc5e7d6d9abdf8312a28059dda5ee026826b25b71de6816355fe  models/language/cpython-v1/base/last.pt
bb64b5619aea88326d9fe375f45955a05f9ab807e3c7658e859e833f2afa8a93  models/language/cpython-v1/base/metrics.jsonl
e4b60e2b405d4c583ce092cd895bcc155f6cfdcd4aa4a4da233f97c059bd0773  models/language/cpython-v1/large/best.pt
34c61f7613c7eb618fd6153f8b3241ec1e78dce9099a02cfa7920f860d115e8d  models/language/cpython-v1/large/last.pt
3c5cd63c2e27c7f59908b7194d99833220f60668cc64f0d734065fd1b646548b  models/language/cpython-v1/large/metrics.jsonl
93f9f434f71fc35396c51c9e080faff029c340e36a21788ec9532f65ebe9b3ef  models/language/cpython-v1/evaluation.json
575c2c9ec6d6f47b5e8242ec72b41826895615dfd37b1efd6a1bbdc0a203d154  datasets/cpython-3.13-split-v1/corpus.db
a4a900408a167ca45c6030c3ff642bcb65e16f69c75f26de699443e901f12e80  datasets/cpython-3.13-split-v1/manifest.jsonl
3e25633d7da8701baea05ed1bfcbdfec1be4faa755d95b6a68270c5990583bd6  datasets/cpython-3.13-split-v1/tokenizer.json
7c352404daf7631e3fa97e9716a2ef66ec647ef127075a51a75856462647c3b3  datasets/cpython-3.13-split-v1/tokenizer_meta.json
```

### Estado de Git al documentar P15

Los cuatro archivos del corpus ya estaban versionados. Quedaban pendientes los siguientes cambios locales de P15 y de protección del guardado.

- Modificados en el núcleo y el motor — `core/language/dataset.py`, `core/language/tokenizer.py`, `engine/training/trainer.py` e `interfaces/base_network.py`.
- Experimentos modificados — `experiments/train_language.py` y `experiments/train_tokenizer.py`.
- Módulos nuevos — `engine/safe_save.py`, `engine/training/language.py`, `experiments/complete.py` y `experiments/evaluate_language.py`.
- Pruebas nuevas — `tests/test_safe_save.py`, `tests/test_language_training.py`, `tests/test_language_metrics.py` y `tests/test_complete.py`.
- Artefactos sin seguimiento — los siete archivos de `models/language/cpython-v1/` del inventario.

Esta ficha se añade en P16. Los cambios previos de `.DS_Store`, `AGENTS.md` y `AGENTS(1).md` quedan fuera de la referencia técnica.
