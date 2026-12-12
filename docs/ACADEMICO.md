# Entrega académica y defensa

## Paper (EF 9–10 páginas, LACCEI 2025, IEEE)
Obtener plantilla oficial que el docente indicó; no recrearla ni asumir formato si no está disponible. Confirmar si referencias/anexos computan en límite. Título propuesto: Verificación de firmas manuscritas offline mediante métricas de similitud y aprendizaje automático: estudio sobre CEDAR. Autores/afiliaciones reales proporcionados por humanos. Resumen solo después de resultados (problema, objetivo, método, n real, hallazgo real, límite). Palabras clave pertinentes. Introducción: contexto, problema, RQ1–3 y contribución acotada. Estado del arte: paper base, Kalera et al., OpenCV como referencia técnica y literatura pertinente verificada. Metodología: CRISP-ML(Q), dataset y procedencia, auditoría, split por titular, enrolamiento, fórmulas, modelo/threshold, software/ética. Resultados: tabla descriptiva, métricas B0/M1, ROC y confusiones, errores; valores de run congelado. Discusión: trade-off, no comparar directamente con identificación 420 clases, limitaciones de CEDAR/Canvas y recolección, mejoras futuras no implementadas. Conclusiones: responder cada RQ con evidencia, sin promesas. Referencias IEEE numeradas en orden de aparición; confirmar DOI/autores/año; anexos según plantilla.

Responsabilidades: I1 materiales/métodos y contribución resultados de desarrollo; I3 arquitectura, captura, despliegue y dashboard; I2 protocolo, evaluación, discusión y ensamblado. Entregar fragmentos separados en `docs/contrib/` para evitar conflictos. No escribir resultados ficticios mientras se desarrolla; marcar pendiente. I2 coteja todos los valores con `metrics.json` y `run_manifest.json`. I2 coordina visuales académicos, cada integrante verifica su parte.

## Presentación (8 apartados EF p6)
1 Introducción; 2 Definición del problema; 3 Objetivos; 4 Marco teórico; 5 Metodología; 6 Materiales y métodos; 7 Resultados; 8 Conclusiones y recomendaciones. Sugerencia: 10–12 slides compactas, ajustadas a tiempo real que indique docente. Diagramas de arquitectura y protocolo de split; una idea por slide, curvas y matrices legibles, no saturar. No agregar slides de resultados ficticios. Demo web y notebook: tener notebook ejecutado y copia offline de agregados autorizados si internet falla. Tres personas explican sus contribuciones; no asignar duración exacta sin conocer tiempo de exposición.

## Preguntas de defensa
- ¿Por qué similitud 1:1 y no identificación? ¿Por qué CEDAR y por qué no cumple procedencia propia?
- ¿Qué representa cada descriptor y por qué L2/Hamming? ¿Cómo manejan números variables de keypoints y ausencia de evidencia?
- ¿Cómo separaron titulares y por qué referencias test no son datos de entrenamiento? ¿Cuántas consultas reales y pares? ¿Qué es data leakage?
- ¿Qué es FAR/FRR y qué significa cada error? ¿Cómo fijaron el umbral sin mirar test? ¿Qué limita la interpretación de un score sigmoid?
- ¿Cómo se reproduce el notebook y coincide con main.py? ¿Qué evidencia prueba Drive? ¿Qué diferencia hay entre demo Canvas y dataset escaneado?
- ¿Qué fases CRISP-ML(Q) ejecutaron, qué aseguramiento de calidad aplicaron y qué monitoreo realmente se probó? ¿Qué no está desplegado en producción?
