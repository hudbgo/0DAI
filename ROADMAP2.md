# 0DAI · Roadmap

**Prioridad actual · C6-OPT.** Seguir el [plan de ampliación de C6](ROADMAP.md#ampliación-de-c6) antes de retomar P21. Esta lista conserva la numeración original. Aprovechar los resultados de C6 en los puntos 9 a 13 y 19 y comprobar solo lo que quede pendiente.

- [ ] Cerrar C6-OPT en la RTX 5070. Quedan la comprobación de las unidades nuevas, el perfil D con longitudes reales y el informe. C6-OPT-R1 está pendiente de autorización.
- [ ] Separar los datos y reservar la evaluación. Preparar el corpus bilingüe y de código con fuentes autorizadas. El objetivo es de 500 a 1.000 millones de tokens.
- [ ] Antes del entrenamiento largo, comparar 16.384 y 32.768 entradas. Ampliar el vocabulario solo si mejora la representación y compensa el coste. Preservar los ID y pesos compatibles.
- [ ] Continuar desde los pesos ampliados de C6. Aumentar el contexto de 2.048 a 4.096 y 8.192 tokens en la misma continuación. Evaluar 16.384 si resulta útil y viable.
- [ ] Integrar memoria externa persistente y recuperación de fuentes por ámbito. La preparación puede empezar tras separar los datos.
- [ ] Ajustar con supervisión la comprensión bilingüe, el razonamiento, la resolución de problemas y la generación de código funcional.
- [ ] Incorporar aprendizaje mediante verificación automática de soluciones de entrenamiento en aislamiento.
- [ ] Demostrar 20/20 ejercicios con casos límite, resolver problemas inéditos equivalentes y cumplir los demás [criterios de cierre](ROADMAP.md#condiciones-para-retomar-p21). Documentar la referencia oficial del núcleo común.

## Hitos del proyecto

1. [x] Crear la base neuronal, el motor de entrenamiento y el inspector.
2. [x] Construir el tokenizador y el Transformer propios.
3. [x] Preparar el corpus de CPython y separar entrenamiento, validación y prueba.
4. [x] Entrenar y evaluar los primeros modelos. Seleccionar la referencia CPython v1.
5. [x] Incorporar la búsqueda documental y la generación de texto en terminal.
6. [ ] **P21 en pausa hasta cerrar y validar C6.** Después, revisar el contrato y validar los 13 casos sintéticos pendientes de S01–S11 y S16–S17.
7. [ ] Crear el dashboard de entrenamiento, métricas y comparación de modelos.
8. [ ] Montar el primer laboratorio aislado y comprobar su aislamiento.
9. [ ] Ampliar el corpus técnico en español e inglés.
10. [ ] Conectar la búsqueda documental con las respuestas del modelo.
11. [ ] Entrenar y evaluar el seguimiento de instrucciones y la comprensión de código.
12. [ ] Incorporar memoria persistente y separar la información de cada caso.
13. [ ] Integrar razonamiento, contraste de evidencias y revisión de conclusiones.
14. [ ] Probar el núcleo compartido completo en el laboratorio.
15. [ ] Desarrollar y probar la especialización de bug bounty para revisar evidencias y preparar informes.
16. [ ] Desarrollar y probar la especialización de investigación de fallos inéditos para analizar resultados de laboratorio.
17. [ ] Integrar ambas especializaciones y comprobar que sus datos permanecen separados.
18. [ ] Ampliar el dashboard con casos, laboratorios, evidencias e informes.
19. [ ] Incorporar el aprendizaje a partir de correcciones aprobadas.
20. [ ] Evaluar el sistema completo, optimizar el rendimiento y comprobar la recuperación de versiones.
21. [ ] Preparar la primera versión estable de 0DAI y verificarla en un segundo equipo.
