# Fuentes contrastadas y fundamento de decisiones

Fecha de consulta 12-12-2026. Documentos del usuario: EF (1).pdf, pp.1–7 (normativo); 2401.09467v1.pdf, pp.1–11 (paper base). Se incluyen sin modificaciones en `.local/references/` para consulta local; no subirlos a Git. Nueva indicación Colab reportada por usuario, no está escrita en EF. Los enlaces siguientes se consultaron; no constituyen prueba de ejecución ni de licencia local.

| Fuente | Sustenta | Límite |
|---|---|---|
| Studer et al., *Towards CRISP-ML(Q): A Machine Learning Process Model with Quality Assurance Methodology*, Machine Learning and Knowledge Extraction 3(2), 2021. https://www.mdpi.com/2504-4990/3/2/20 | seis fases, calidad, riesgos, criterios | adaptación proporcional a prototipo, no MLOps completo |
| Özyurt et al., *Offline Handwriting Signature Verification: A Transfer Learning and Feature Selection Approach*, arXiv:2401.09467 (2024). https://arxiv.org/abs/2401.09467 | antecedente de extracción y selección | genuinas/identidad; no benchmark G/F equivalente; no trasladar recall erróneo |
| Kalera, Srihari, Xu, *Offline Signature Verification and Identification Using Distance Statistics*, IJPRAI 18(7), pp.1339–1360 (2004). https://cedar.buffalo.edu/~srihari/papers/IJPRAI2004.pdf | antecedente de distancias | no se afirma reproducir algoritmo ni exactitud |
| *Off-line signature verification using elementary combinations of directional codes from boundary pixels*. https://link.springer.com/article/10.1007/s00521-021-05854-6 | uso CEDAR, 55 titulares y composición en literatura | cifras esperadas, verificar copia |
| Kaggle CEDAR, https://www.kaggle.com/datasets/shreelakshmigp/cedardataset/data | origen proporcionado por usuario | página sin texto legible en consulta; licencia y archivos no confirmados; I1 audita |
| OpenCV Feature Matching, https://docs.opencv.org/doc/doxygen/html/dc/dc3/tutorial_py_matcher.html | L2 SIFT, Hamming ORB/BRISK, cross-check | cap, normalización y scoring son diseño nuestro, no prescripción de OpenCV |
| scikit-learn Common pitfalls, https://scikit-learn.org/stable/common_pitfalls.html | split antes de fit, evitar leakage | 35/10/10 y 5 refs son diseño del equipo |
| scikit-learn GroupKFold, https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html | principio de grupos disjuntos | no se usa CV obligatoriamente; holdout explícito |
| scikit-learn roc_curve, https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_curve.html | score continuo y ROC | no usar clases como score; umbral elegido en validation |
| scikit-learn Model persistence, https://scikit-learn.org/stable/model_persistence.html | riesgo pickle, compatibilidad de versiones | JSON de coeficientes es decisión propuesta, probar paridad |
| Colab FAQ https://research.google.com/colaboratory/faq.html | sesiones efímeras, Drive, copia archive, restricciones de free runtime | no garantía de CPU/cuota ni versión; no hosting web en Colab |
| Colab I/O https://colab.research.google.com/notebooks/io.ipynb | montar Drive/cargar archivos | autorización humana |
| Drive desktop https://support.google.com/drive/answer/13401938 | sincronía streaming/mirror | verificar cloud, no prueba por escritura local |
| Flask upload https://flask.palletsprojects.com/en/stable/patterns/fileuploads/ | validación y límites de subida | aplicación local, no servidor público |
| GitHub Flow https://docs.github.com/en/get-started/using-github/github-flow | ramas, PR, revisión | plan privado puede limitar protecciones |
| Kanban Guides https://kanbanguides.org/ | flujo y WIP | WIP=3 y políticas son adaptación del equipo |
| Codex https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex | AGENTS.md y flujo trazable | no implica mismo comportamiento que otros agentes |
| Antigravity https://antigravity.google/docs/rules/ | reglas workspace AGENTS.md | verificar carga explícita |
| OpenCode https://opencode.ai/docs/instructions | instrucciones AGENTS.md | verificar entorno y precedencia |

No se afirma investigación exhaustiva de toda la literatura. Estas fuentes respaldan las decisiones críticas; el agente P00 debe contrastar versiones/APIs actuales, permisos de datos, plantilla LACCEI y condiciones locales, registrar resultados y proponer cambios justificados. No añadir citas no consultadas ni copiar resultados ajenos como propios.

## Actualización v2
Tercer PDF aportado: Studer et al., arXiv:2003.05155v2, 24-02-2021, https://arxiv.org/abs/2003.05155v2. Lectura del PDF local; figura 2 p.5 y tabla 2 p.10 contrastadas también con versión web. Ver CRISP_Q_MATRIX.md. Fuentes oficiales de cuotas, autenticación y contingencias comprobadas el 12-12-2026 en CONTINUIDAD_AGENTES.md. No asumir saldos ni disponibilidad individual.

## Consulta v2.1 (12-12-2026)
Google Antigravity, [Choose a model](https://antigravity.google/docs/models/): tabla de disponibilidad actual muestra Gemini 4 Hydrogen, Carbon y Neon en Google AI Pro de pago; Gemini 3.8 Flash/3.1 Pro figuran como Enterprise en la tabla vigente. Carbon comparte cuota Gemini; niveles de esfuerzo y Orchestrator documentados. No asumir disponibilidad en cuenta concreta. [Planes](https://antigravity.google/docs/plans/) y [Google One AI Pro](https://support.google.com/googleone/answer/14534406?hl=es): cuota y control de sobreconsumo Never. [Rules](https://antigravity.google/docs/rules/): AGENTS.md; exigir lectura explícita. Recomendación de modelos específica del proyecto en GUIA_ANTIGRAVITY.md.

## Consulta de diseño de producto v2.2 (12-12-2026)
| Fuente consultada | Aplicación y límite |
|---|---|
| W3C WCAG 2.2 https://www.w3.org/TR/WCAG22/ | Criterios seleccionados: contraste 1.4.3/1.4.11, reflow 1.4.10, teclado 2.1.1, foco 2.4.7/2.4.11, tamaño 2.5.8, labels/errores 3.3.1/3.3.2, status 4.1.3. No certificación; dibujo requiere trayectoria. |
| Nielsen Norman Group https://www.nngroup.com/articles/ten-usability-heuristics/ | visibilidad del estado, control del usuario, consistencia, prevención/recuperación de errores. |
| GOV.UK Design System https://design-system.service.gov.uk/components/error-summary/ y https://design-system.service.gov.uk/components/error-message/ | errores junto a campos y resumen; preservar entradas. |
| OWASP https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html | tamaño, tipo real, nombres seguros, almacenamiento no público; controles proporcionados. |
| NIST SP 800-63B-4 https://pages.nist.gov/800-63-4/sp800-63b.html | contexto de errores de comparación biométrica/umbral y privacidad; no se aplican sus umbrales de certificación a este prototipo de firmas. |
No se afirma conformidad normativa, certificación de identidad ni estudio de usabilidad. El blueprint es una decisión de producto contextualizada en EF, C01–C08 y fuentes consultadas; debe probarse durante B01–R01.
