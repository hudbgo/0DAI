# 0DAI · B → A → C

Ampliación para el proyecto existente. Requiere PyTorch y las clases de la sesión en
`interfaces/base_network.py` y `experiments/xor_network.py`, con sus paquetes
`interfaces`, `experiments` y `tests` ya creados. Desde la raíz de 0DAI, ejecuta
`unzip -n ~/Downloads/0DAI-BAC.zip` para añadir solo archivos nuevos.
Si el navegador ya lo ha descomprimido, copia los archivos fusionando las carpetas sin reemplazar las existentes.

## B · Qué ocurre en una época

Ejecuta `python -m experiments.train_xor` y abre `engine/training/trainer.py`.
Lee primero `step`. Borra los gradientes anteriores, calcula la predicción y la pérdida,
obtiene los gradientes con `backward()` y actualiza los parámetros con `optimizer.step()`.
La pérdida registrada corresponde al instante anterior a la actualización.
En esta versión una época utiliza todo el conjunto en un lote. Por tanto, en XOR,
1.000 épocas equivalen a 1.000 actualizaciones, cada una calculada con los cuatro ejemplos.

`fit` repite ese paso y devuelve la lista de pérdidas. `predict` devuelve valores
sin aplicar sigmoide ni umbrales, así puede servir para otras tareas. El experimento
elige el dispositivo y mueve el modelo antes de crear Adam. Los datos deben usar el mismo dispositivo.

En la época 500 se guardan los pesos y demás estado del modelo, el estado de Adam y el contador.
Adam usa información de gradientes pasados para ajustar su próximo paso. Restaurar solo
los pesos recupera la predicción actual pero puede cambiar la siguiente actualización.
El archivo temporal se elimina tras cargarlo. Para conservarlo, usa en tu propio código
`trainer.save("checkpoints/xor.pt")` y después `trainer.load("checkpoints/xor.pt")` en una instancia
compatible. Utiliza archivos propios y añade `checkpoints/` al .gitignore.
El formato no guarda el código del modelo, los datos, el vocabulario ni el estado de los generadores
aleatorios. La equivalencia de reanudación se prueba aquí con la XOR determinista.

## A · Inspección

Ejecuta `python -m experiments.inspect_xor`. Reentrena XOR con la misma semilla.
El inspector calcula la aportación de cada activación a una salida lineal binaria.
Al sumar las contribuciones y el sesgo se recupera el logit original. La salida es 1
cuando el logit es mayor o igual a cero. La búsqueda conserva el sesgo y explora 2^n
subconjuntos en CPU, con un límite práctico de 12 neuronas para este ejercicio.
No cambia los pesos. Los números de neurona empiezan en 1.
Con la sesión de referencia se obtuvieron 120 subconjuntos correctos de 256 y 5 parejas.
Los pesos y las parejas pueden variar con otra semilla. Prueba a cambiar 42 por 7 en
`experiments/train_xor.py`, compara el resultado y restaura la semilla para las pruebas.

## C · Primer codificador de texto experimental

Ejecuta `python -m experiments.text_topics`. La tarea de ejemplo clasifica mensajes de
almacenamiento, conectividad y memoria. Las 15 frases de entrenamiento y las 6 de prueba son
sintéticas. El vocabulario procede solo del entrenamiento. Cada palabra conocida se representa
con 12 números aprendidos. El codificador promedia los vectores, ignorando el relleno, y
una capa lineal convierte el promedio en tres puntuaciones. La pérdida de entropía cruzada
opera sobre esas puntuaciones. El motor es el mismo que usa XOR.

El promedio pierde el orden. Prueba a invertir las palabras de una frase y compara
las puntuaciones. Las palabras desconocidas se omiten y se rechazan mensajes sin
palabras conocidas. Es una primera prueba de representación, sin validación con datos reales.

## Verificación

Ejecuta `python -m unittest tests.test_engine_0dai -v`. Las seis pruebas usan CPU.
Las demostraciones eligen MPS cuando está disponible y CPU en caso contrario.
