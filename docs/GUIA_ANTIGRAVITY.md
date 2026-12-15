# I2 · Guía práctica Antigravity + Google AI Pro

Tu trabajo es investigación, evaluación y Colab; no desarrollar el motor ni la web. I1 implementa funciones de visión/ML; I3 producto/Drive. Tú aseguras que el experimento es válido y explicable. No necesitas saber todas las librerías de antemano, pero debes poder explicar lo que el agente implementa.

## 0. Configuración y arranque (una vez)
1. Acepta invitación GitHub. Instala Git y Python si faltan; abre Antigravity con tu propia cuenta Google AI Pro de pago. No compres créditos. Abre Settings > Models / View Usage y comprueba disponibilidad y cuota. AI Credit Overages = Never; no activar API key personal.
2. Modelo de rutina **Gemini 4 Hydrogen · Medium**. Para primera C01 y revisión de C03 usa **Gemini 4 Carbon · High** si aparece habilitado; vuelve a Hydrogen Medium para implementar/tests/celdas. Para defecto metodológico difícil, Gemini 4 Neon High solo con cuota disponible. Si Carbon no aparece, Hydrogen High si disponible. No usar Extra u Orchestrator continuo; no lanzar agentes paralelos. Cambiar modelos Gemini no garantiza otra cuota. La tabla vigente de Google AI Pro de pago incluye Hydrogen, Carbon y Neon; no asumir 3.8 Flash o 3.1 Pro en cuentas personales (figuran Enterprise en la tabla actual). Fuente oficial: https://antigravity.google/docs/models/ ; https://antigravity.google/docs/plans/ ; https://support.google.com/googleone/answer/14534406?hl=es .
3. Cuando I3 confirme la publicación, clona la URL verificada de `KiritoHyrules/signaverify`; ejecuta `cd signaverify`, `git status` y `git rev-parse HEAD`. Abre la raíz en Antigravity. Verifica el SHA contra el handoff de I3, la lectura de AGENTS.md y del Issue C01 y, por separado, los permisos necesarios para contribuir. Nunca pegues tokens en chat.
4. Crea entorno local: `python -m venv .venv`. Windows PowerShell: `& .\.venv\Scripts\python.exe -m pip install -r requirements.txt`; Unix: `.venv/bin/python -m pip install -r requirements.txt`. Usar ese ejecutable para `-m pip check`, `ops/check_seed.py`, `ops/build_main.py --check`, `-m unittest discover -s tests -v` y `ops/smoke_env.py --analytics-only`. Si falla una instalación, conservar log y no instalar globalmente. Colab es un entorno separado.
5. Obtén los tres PDF autorizados de I3 en `.local/references/` (no llegan por Git). Verifica copia CEDAR autorizada y manifest con I1; si no puedes acceder aún, usa fixtures y no declares experimento real. No adjuntar firmas a Antigravity.
6. Copia el prompt `prompts/I2_ANTIGRAVITY.md`. Revisa plan breve, archivos propuestos y comandos. Autoriza acciones locales pertinentes; no autoaprobar permisos, credenciales, compras, force push o comandos destructivos.

## 1. Orden de trabajo y qué significa terminar
| Tarjeta | Tarea concreta | No hacer | Evidencia |
|---|---|---|---|
| C01 | Split por titular, roles de referencia/consulta, métricas y threshold, pruebas artificiales; manifest real después de A01 | No mirar test, no cambiar algoritmo | Tests, split/hash y conteos aprobados |
| C02 | Notebook fases 1–3, resultados train/val, visualizaciones, interpretación y criterios de éxito | No Run All antes de freeze, no copiar motor | Colab parcial real, QA y contribuciones I1 |
| C03 | Freeze: validar bundle C08 y revisión humana; puntuar test con ambos modelos una vez | No volver a entrenar tras ver test, no ajustar umbral | freeze, métricas, ROC, manifest, export para I3 |
| C04 | Completar evaluación, despliegue y mantenimiento, Run All en modo reproducción con bundle | No convertir Colab en servidor web; no inventar monitoreo | Notebook ejecutado y evidencia de I3 |
| D01/D02 | Borradores, paper 9–10 pp. LACCEI 2025, IEEE, presentación 8 apartados, revisar coherencia | No inventar referencias/plantilla ni números | Entregables privados y revisión humana |

Si C01 espera A01, puedes preparar C02 o D01 con excepción WIP visible y checkpoint. Si C04 espera web/Drive, prepara D02. No pedir a I1 que termine toda su parte antes de comenzar. Solo tú editas el notebook. Solicita a I1 métodos/diagnósticos de etapas 1–3 y a I3 evidencia real de 5–6; cada uno aporta texto en su archivo docs/contrib/I*.md.

## 2. Lo que debes entender para defenderlo
- Verificación 1:1: ¿se parece la consulta a las cinco firmas genuinas del titular declarado? No identifica a una persona entre 55. Las 5 comparaciones se agregan; unidad estadística = consulta.
- CEDAR esperado: 55 titulares × 48 imágenes; 35/10/10 titulares en train/validation/test. Cinco genuinas por titular son referencias; las demás 19 G y 24 F son consultas. Test íntegro esperado 190 G + 240 F = 430, no 2150 muestras independientes. Verifica conteos reales.
- Positivo = genuina. FAR = falsas aceptadas / falsas totales; FRR = genuinas rechazadas / genuinas totales. Recall = TP/(TP+FN). ROC usa score continuo, no decisión binaria. Umbral se decide en validation, error balanceado (FAR+FRR)/2. Un score alto no garantiza autenticidad legal.
- SIFT L2; ORB/BRISK Hamming; cobertura de matches y distancia normalizada; regresión logística combina 12 features. No comparar bruto Hamming con L2. No afirmar que la fórmula heurística es estándar. No evidencia = rechazo explícito.
- El paper base usa genuinas por identidad; no comparar accuracy 97.7% directamente. CEDAR se cita como dataset externo, no como recolección propia.
- CRISP-ML(Q) no es CRISP-DM. Tabla 1 p.4, figura 2 p.5, criterios §3.1.2, seis propiedades tabla 2 p.10; consulta docs/CRISP_Q_MATRIX.md.

## 3. Colab: pasos reales
Abre https://colab.research.google.com/ con tu cuenta; File > Upload notebook, elige notebooks/G4_CRISP_MLQ.ipynb. CPU basta; no usar GPU. Autoriza Drive si necesario. Copia fuente aprobada (sin secretos) y CEDAR autorizado al runtime `/content`, extrae en carpeta nueva con script seguro del repo o copia local verificada. Edita REPO, CEDAR, OUT y FROZEN según rutas reales. Instala solo paquetes faltantes compatibles según DEPENDENCIAS; reinicia runtime si cambian. Verifica versiones, hashes y `main.py` de snapshot. Ejecuta celdas por fase, no Run All de semilla. Si hay error, guarda mensaje y revisa la función/contrato; no pedir al agente rehacer todo.
- Desarrollo: `NOTEBOOK_MODE = 'DEVELOPMENT'` (`RUN_FINAL = False`), ejecutar 0–3; guardar artifacts privados con hash y QA. C03 completa guard, aprueba freeze y test único.
- Reproducción segura ordinaria (`READ_ONLY`, por defecto): cargar únicamente el bundle C09 aprobado (`run_manifest.json` `90adf890…913a` y los 6 archivos vinculados) en `BUNDLE_DIR`, con `NOTEBOOK_MODE = 'READ_ONLY'` y `OUT` nuevo; verifica hashes, consistencia matemática y genera las 12 figuras sin reevaluar `test` ni requerir CEDAR crudo. Reservar `NOTEBOOK_MODE = 'FINAL_RERUN'` + `CONFIRM_TEST_RERUN = True` exclusivamente para auditorías experimentales autorizadas que requieran recalcular `test` (no equivalente a `READ_ONLY` sin aceptación académica). Guardar notebook ejecutado en Drive autorizado, copia sanitizada para docente, nunca publicar firmas/predicciones/credenciales en outputs. Si no hay Colab, cálculo local temporal y declarar Colab pendiente hasta ejecución real.

## 4. Interpretación por fase (ejemplos sin cifras inventadas)
1. EDA: cuántas imágenes observadas, incidencias y efecto en viabilidad; criterios de éxito negocio/ML/economía.
2. Data Preparation: explicar por qué binarizar, mantener aspecto y separar titulares; mostrar antes/después solo con muestras autorizadas o fixtures rotulados; tabla de ausencia de descriptores, distribución train y controles de fuga.
3. Modeling: comparar B0/M1 con números validation, explicar escalado, threshold, balance FAR/FRR, complejidad, robustez, escalabilidad, explicabilidad y recursos.
4. Evaluation: denominadores, métricas, matriz, ROC/AUC, diferencias, análisis por titular sin divulgar identidad; explicar errores y límites, no elegir ganador tras test.
5. Deployment: mostrar evidencia de I3, paridad JSON, web/Drive local y limitación de dominio escaneado/Canvas.
6. Monitoring: calidad de entradas, latencia medida y faltantes, condiciones de revisión/recalibración, fallback; distinguir demostración real y propuesta futura.
Cada tabla/gráfico debe responder qué mide, qué valor ocurrió, qué significa para el problema, qué decisión justifica y qué no demuestra. Evita textos genéricos. Cada Q gate: requisito, riesgo, mitigación, prueba, evidencia, riesgo residual, estado y siguiente acción.

## 5. Git sin complicaciones
Antes de cada tarjeta: `git switch main`, `git pull --ff-only`, `git switch -c feat/C01-evaluation` (nombre según tarjeta; si existe, `git switch` a ella). Reclama Issue, lee aceptación. Cambia solo tus archivos. Antes del PR: `git status`, `git diff`, regenera `main.py`, ejecuta pruebas, revisa stage, commit explícito de archivos permitidos, push rama (`git push -u origin HEAD`), PR hacia main. No `git add .` sin revisar, no force push, no autoaprobar. Si conflicto en main.py integra fragmentos y regenera. Deja SHA, comandos, pruebas, bloqueo y siguiente acción en Issue.

## 6. Si agotas cuota
No pagar ni reintentar en bucle. Guardar commit y checkpoint. Ejecutar Python/Colab/tests manualmente, redactar interpretación con resultados reales y consultar docs. Pide ayuda puntual a otro humano; reasignación solo por Issue y no duplicar trabajo. No autorizar test sin revisión. Tu criterio humano importa más que el texto de un modelo.

## Visión de producto compartida (v2.2)
Lee docs/PRODUCT_BLUEPRINT.md. En U05 el operador ve exactamente tus resultados C04/C08, por eso comprueba denominadores, n, null, matriz, curvas y umbrales; en U02 se usa el modelo calibrado que entregas. No construyas otra interfaz ni exportes filas privadas. En C03 valida procedencia de catálogo demo train si autorizado; en C04 documenta paridad de web e inferencia y domain shift. Si no hay evidencia de despliegue, indica pendiente, no inventes resultados.
