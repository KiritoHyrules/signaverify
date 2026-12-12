# CRISP-ML(Q) — aplicación fiel a Studer et al., arXiv:2003.05155v2 (24-02-2021)
Fuente exacta: `.local/references/2003.05155v2.pdf`. Tabla 1 p.4 distingue Business & Data Understanding, Data Preparation, Modeling, Evaluation, Deployment y Monitoring & Maintenance. Fig.2 p.5 establece ciclo requisitos/restricciones → tareas → riesgos → elegir QA/mitigar → reexaminar → avanzar si fase completa. No es waterfall rígido ni lista de gráficos. Tabla 2 p.10 exige considerar seis dimensiones de calidad; no solo accuracy. La aplicación siguiente es una adaptación académica del artículo, no requisitos textuales de la UNI ni certificación industrial.

## Criterios de éxito acordados antes de observar test (§3.1.2)
- Negocio/académico: ejecutar verificación 1:1, mostrar decisión y advertencia, ambas capturas, dashboard fiel, reproducibilidad y trazabilidad EF. Probar recorrido local y acceso a Drive; registrar desviación recolección. No se afirma identidad legal.
- ML: reportar error balanceado (BER=(FAR+FRR)/2), métricas EF y cobertura; objetivo candidato BER validation < 0.5 (mejor que decisión constante), comparar M1 con B0; si no supera, no afirmar mejora; umbral elegido en validation, no meta fabricada de 97.7%. I2 + I1 ratifican este criterio antes del entrenamiento, documentan fracaso si aplica; resultado negativo no invalida automáticamente el informe, sí la afirmación de utilidad. No usar test para aprobar hiperparámetros.
- Económico: costo incremental real S/0, CPU, registrar tiempo de entrenamiento/consulta y tamaño modelo, sin cuota de IA requerida en ejecución. No inventar ahorro monetario. Los tres objetivos deben ser compatibles. Si licencia/uso de datos no confirmado, viabilidad pendiente y solo fixtures.

## Matriz de tareas, riesgos, métodos y evidencias
Cada fila se registra en notebook con estado PASS/FAIL/BLOCKED/NOT RUN/N/A justificado y evidencia real (celdas/artefacto). Si riesgo no aceptable, volver a fase correspondiente, cambiar config antes de freeze, documentar iteración. Q no significa completar checks de manera mecánica.

| Referencia | Tarea y riesgo | Método de QA / salida exigida | Responsable |
|---|---|---|---|
| §3.1.1–3.1.3 pp.5–6 | Alcance errado, objetivos incompatibles, datos no autorizados | alcance 1:1, criterios negocio/ML/económico, PoC CPU, licencias/viabilidad, límites dominio | I2 con I1/I3 |
| §3.1.4–3.1.6 pp.6–7 | datos incompletos, etiquetas/conflictos, calidad | manifest, conteos, hashes, schema, duplicados, EDA agregada, revisión de viabilidad y decisión | I1 evidencia, I2 revisa |
| §3.2.1 pp.7–8 | selección sesgada, clases desbalanceadas | criterios objetivos de exclusión previos al split; 12 features motivadas, no IDs; balance por consulta, no oversampling por defecto | I1/I2 |
| §3.2.2 pp.8 | ruido, imputación engañosa | antes/después autorizado o fixture, ausencia descriptor explícita, mediana/Otsu y prueba de trazos, no eliminar consultas difíciles | I1 |
| §3.2.3–3.2.4 pp.8–9 | features inválidas, escala y fuga | fórmulas, baseline, match tests, schema, normalización, train-only scaler; no augmentation (justificar) | I1/I2 |
| §3.3 pp.9–11 | complejidad, spurious correlation, overfit | B0 vs LR, regularización, validación disjunta, coeficientes, comparación seis dimensiones; CV agrupada P1 si tiempo, no tuning por test | I1/I2 |
| §3.3.1 p.11 | irreproducibilidad | seed, entorno/CPU, config/split/source hash, repeticiones train/validation controladas si viable, no cherry-picking | I2 |
| §3.4 pp.11–12 | leakage, error por segmentos, perturbaciones, mala explicación | holdout por titular, evaluación por consulta, análisis por titular, caso sin descriptores, pruebas de ruido leve/resize predefinidas en train/val o fixtures, coeficientes cautelosos y criterios de éxito | I2 |
| §3.5 pp.12–13 | domain shift, mala UX, fallos | CPU localhost, paridad JSON/web, prueba humana de Canvas, guardar Drive y comprobar, fallback de modelo ausente y rollback a versión previa, disclaimer; no extrapolar rendimiento a Canvas | I3 evidencia, I2 integra |
| §3.6 pp.13–14 | degradación y actualización errónea | controles de inputs/esquema, no evidencia, aceptación sin confundir con FAR, latencia, lote retrospectivo, condición de revisión y nuevo holdout, rollback; sin auto retraining ni fingir producción | I3/I2 |

## Seis medidas de calidad (§3.3, tabla 2 p.10)
| Dimensión | Operacionalización proporcional | Interpretación |
|---|---|---|
| Performance | BER, ocho métricas EF, ROC/AUC, error por titular | indicar denominadores, no comparar 97.7% del paper de identificación |
| Robustness | casos blanco/corrupto/sin descriptor, simetría, perturbación leve predefinida en fixture/validation | cuantificar cambio de scores si medido; distinguir test funcional de generalización |
| Scalability | medir tiempo lote pequeño y mayor en train/validation, número comparaciones 5 por consulta, cache por hash/config | no prometer throughput sin medición; extrapolación solo estimada |
| Explainability | desglosar cobertura/distancia/similitud, coeficientes estandarizados de LR y error | asociación no causalidad, no porcentaje de autenticidad |
| Model complexity | 12 features, parámetros LR, B0, memoria/tamaño modelo | justificar modelo simple y costo |
| Resource demand | CPU, versiones, wall time, tamaño artefactos, memoria si medida | costo incremental registrado, no GPU ni servicio pago |

## Formato de interpretación por salida
Pregunta → método y justificación → cifra con unidad/denominador → comparación con referencia/criterio → explicación plausible (no causalidad inventada) → riesgo/limitación → decisión (avanzar/repetir/bloquear) y evidencia. Mostrar tablas y figuras con título/ejes/unidades. No repetir texto genérico ni generar cifras ficticias. Si no se logra una prueba, declarar no ejecutada y su impacto. I2 consolida y otro humano revisa contra artefactos.
