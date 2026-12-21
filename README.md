# 0DAI

0DAI entrena desde cero un Transformer causal en PyTorch. La [referencia P15](docs/0DAI-BASELINE-P15.md) predice el siguiente token de la documentación de CPython. El codificador experimental de `core/text/` tiene otra tarea. El diseño de comprensión de código sigue en [P19](docs/0DAI-CODE-CORPUS-P19.md), [P20](docs/0DAI-EVALUATION-P20.md) y [P21](docs/0DAI-CODE-STRUCTURE-P21.md).

## Recuperar una copia

Ejecuta los comandos desde la raíz. Copia el código, `requirements.txt`, la ficha P15 de una fuente de confianza y los directorios completos `datasets/cpython-3.13-split-v1/` y `models/language/cpython-v1/`. Conserva también `datasets/cpython-3.13/` si necesitas reconstruir el corpus. Comprueba los artefactos en destino aunque hayas clonado el repositorio. Los entornos virtuales se recrean en cada equipo.

`main.py` muestra ayuda sin argumentos. Con `--verify-p15` comprueba las once huellas de la ficha solo con la biblioteca estándar. Si falla, recupera los archivos indicados de la copia de confianza antes de cargar pesos. Las huellas detectan diferencias respecto a esa ficha. Verifica por separado la procedencia de la ficha.

### Windows x64 y CPU

En este PC ya están instalados Python 3.13.17, PyTorch 2.8.0 CPU y tokenizers 0.21.4. Usa PowerShell sin activar el entorno.

```powershell
$python = ".\.venv313\Scripts\python.exe"
& $python -B main.py --verify-p15
& $python -B -m experiments.complete --corpus datasets/cpython-3.13-split-v1 --run models/language/cpython-v1 --device cpu --info
```

Deben aparecer 11/11 huellas, `large`, paso 7908, 3.401.856 parámetros y pérdida de validación 3,6934. En este PC la base de Python está en `.venv/psf/package/tools/`. Conservarla mientras se utilicen estos entornos. El ejecutable de uv está en `.venv/tools/bin/uv.exe`.

En otro PC con Python 3.13 x64 de Python Software Foundation y uv disponibles, crea un entorno en un destino libre.

```powershell
py -3.13 -B main.py --verify-p15
uv venv --no-python-downloads --python 3.13 .venv313
$python = ".\.venv313\Scripts\python.exe"
uv pip install --python $python --torch-backend cpu --only-binary :all: -r requirements.txt
uv pip check --python $python
```

### Mac con Apple Silicon

Usa un intérprete nativo arm64 y un entorno vacío. La referencia original se entrenó en CPU con Python 3.13.18. Estos comandos requieren Python 3.13 y uv.

```bash
python3.13 -B main.py --verify-p15
uv venv --no-python-downloads --python 3.13 .venv313
uv pip install --python .venv313/bin/python -r requirements.txt
uv pip check --python .venv313/bin/python
.venv313/bin/python -B -m unittest tests.test_gpu tests.test_network tests.test_language_model -v
.venv313/bin/python -B -m experiments.complete --corpus datasets/cpython-3.13-split-v1 --run models/language/cpython-v1 --device mps --info
```

Comprueba que se ejecutan los dos casos `test_mps` y que la terminal identifica `large · mps`. En cualquier equipo, `auto` conserva la preferencia por MPS y en su ausencia usa CPU. Solicitar un dispositivo no disponible produce un error.

### NVIDIA en Windows

CUDA requiere un entorno con la distribución adecuada de PyTorch y un controlador compatible. Para CUDA 12.8 se utiliza un entorno separado. En un equipo nuevo con uv, los dos primeros comandos lo crean. Omítelos si ese entorno ya existe.

```powershell
uv venv --no-python-downloads --python 3.13 .venv/cuda
uv pip install --python .venv/cuda/Scripts/python.exe --torch-backend cu128 --only-binary :all: -r requirements.txt
$gpu = ".\.venv\cuda\Scripts\python.exe"
& $gpu -B -c "import torch; print(torch.__version__, torch.cuda.get_device_name(), torch.cuda.mem_get_info())"
& $gpu -B -m unittest tests.test_language_training.LanguageTrainingTest.test_cuda_resumes_same_training -v
```

Usa `--device cuda` explícitamente para entrenar con corpus, evaluar o generar. El entrenamiento informa de memoria libre y guarda el estado aleatorio de CUDA. Reanuda siempre en el dispositivo y con la configuración del entrenamiento original. Para inferencia puedes cargar los pesos en otro dispositivo.

## Comprobar el motor y usar la terminal

En Windows, con la variable `$python` definida arriba, estas pruebas usan datos de ejemplo y destinos temporales. En el Mac sustituye `& $python` por `.venv313/bin/python`. Revisa las omisiones por dispositivo y por permisos para crear enlaces simbólicos.

```powershell
& $python -B -m unittest discover -s tests -t . -v
& $python -B -m experiments.train_language --corpus datasets/cpython-3.13-split-v1 --check-only
& $python -B -m experiments.complete --corpus datasets/cpython-3.13-split-v1 --run models/language/cpython-v1 --device cpu
```

`--check-only` comprueba un lote de entrenamiento y otro de validación en CPU. En la terminal puedes escribir un prefijo, `/info`, `/buscar palabras` o `/salir`. La búsqueda se limita al entrenamiento. La generación puede inventar información. Si el prefijo supera el contexto, verás cuántos tokens del final se conservaron.

## Nueva ejecución y recuperación

Los módulos de `experiments/` son los puntos de entrada operativos. Usa `--help` para consultar sus argumentos. Los comandos siguientes ejemplifican una ejecución nueva con destino libre y presupuesto acordado. El primero entrena y escribe pesos. El segundo solo mide entrenamiento y validación. El tercero abre la partición de prueba y cierra la selección una sola vez. No los ejecutes en la carpeta de P15.

```powershell
& $python -B -m experiments.train_language --corpus datasets/cpython-3.13-split-v1 --out models/language/piloto/base --device cpu --epochs 3 --time-limit 2700
& $python -B -m experiments.evaluate_language --corpus datasets/cpython-3.13-split-v1 --run models/language/piloto --device cpu --validation
& $python -B -m experiments.evaluate_language --corpus datasets/cpython-3.13-split-v1 --run models/language/piloto --device cpu --final
```

- Para continuar un entrenamiento interrumpido, repite el primer comando con `--resume`. Conserva `last.pt`, `best.pt` si existe, `metrics.jsonl` y `budget.jsonl` juntos. Se usa `last.pt` como referencia para reparar una publicación interrumpida. Las ejecuciones antiguas sin registro de presupuesto parten de `elapsed_s`.
- El límite de tiempo es el total acumulado de cada candidato. Incluye la validación y la publicación. Un intento cortado sin registro de fin se cobra conservadoramente hasta la reanudación. Si se agota, autoriza un total superior antes de reintentar. El motor puede terminar un lote o una escritura en curso. No descartes el registro para reiniciar el contador.
- Con tiempo disponible, una validación pendiente se repite antes de otro lote, incluso al completar la última época. No hace falta aumentar las épocas. La versión actual conserva el formato de P15 y añade datos de recuperación solo cuando hacen falta.
- El bloqueo local `.0dai.lock` coordina entrenamiento y evaluación por carpeta de ejecución. El sistema lo libera al salir el proceso. No borres el archivo ni mezcles versiones del motor que ignoren el bloqueo. `evaluation.json` impide seguir entrenando en la misma ejecución.
- Para reproducir la preparación desde las fuentes, consulta en orden `experiments.prepare_corpus`, `experiments.build_corpus` y `experiments.train_tokenizer`. Usa un destino nuevo. El manifiesto se publica entero o queda sin publicar.
- El importador genérico `experiments.ingest_documents` usa otra base SQLite. Cada importación es una transacción. El alta se cuenta por contenido. Si aparece una procedencia distinta del mismo texto, se conserva en la tabla adicional `document_origins`. `DocumentStore.iter_origins(hash, use="train")` solo devuelve orígenes que declaran ese uso en `metadata.allowed_uses`. Una licencia o una coincidencia de contenido por sí sola no concede permiso.

Consulta la [auditoría original](docs/0DAI-AUDITORIA-P0-P21.md) y el [registro de correcciones](docs/0DAI-CIERRE-AUD-01.md).
