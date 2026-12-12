# Kanban — semilla de 19 tarjetas

GitHub Issues es la única autoridad de estado; `ops/issues.json` contiene estados iniciales, no un tablero vivo. Inicio y cierre son dependencias distintas. WIP objetivo: 1 por humano, revisión primero; excepción registrada en el Issue. Después de G0, verificar las dependencias explícitas y priorizar A01/C01/B01. Una liberación parcial no da permiso para usar datos reales ni cerrar C01 sin A01; C02 puede preparar estructura con fixtures bajo excepción y conserva C01/A04 para cerrar. P1 no desplaza P0.

| ID | Frente | Prioridad | Inicio | Cierre adicional | Tarea |
|---|---|---|---|---|---|
| P00 | I3 | P0 | — | — | Bootstrap y revisión técnica |
| A01 | I1 | P0 | P00 | — | Auditoría CEDAR y manifest |
| A02 | I1 | P0 | P00 | — | Preprocesamiento y descriptores |
| A03 | I1 | P0 | A02, P00 | A01, C01 | Motor de similitud y tabla de consultas |
| A04 | I1 | P0 | A03 | — | Modelo y scoring exportable |
| B01 | I3 | P0 | P00 | — | Vertical slice web y contrato de captura |
| B02 | I3 | P0 | B01 | — | Captura genuina/imitación y persistencia |
| B03 | I3 | P0 | B01 | — | Dashboard analítico conectado al contrato |
| B04 | I3 | P0 | B02, A04 | B03, C03 | Integración web con modelo congelado |
| B05 | I3 | P0 | B02 | — | Evidencia Drive y demo |
| C01 | I2 | P0 | P00 | A01 | Split, métricas y custodia |
| C02 | I2 | P0 | P00 | C01, A04 | Notebook Colab fases 1–3 y gate freeze |
| C03 | I2 | P0 | A04, C02 | — | Freeze, holdout y evaluación final |
| C04 | I2 | P0 | C03 | B04, B05 | Colab completo y QA CRISP-ML(Q) |
| D01 | I2 | P0 | P00 | — | Borradores académicos paralelos |
| D02 | I2 | P0 | D01, C03 | B04 | Paper y presentación final |
| R00 | I3 | P0 | B04, B05 | C04, D02 | Ensamblado y paquete candidato |
| R01 | I1 | P0 | R00 | — | Auditoría release independiente |
| X01 | I1 | P1 | C03 | — | Análisis complementario de incertidumbre |

## P00 — Bootstrap y revisión técnica
**Responsable:** I3 · P0

**Inicio:** ninguno. **Cierre adicional:** ninguno.

**Alcance:** Auditar EF/papers, semilla, stack, contratos, fixtures, CEDAR, permisos y presupuesto. Verificar el repositorio público KiritoHyrules/signaverify, main e Issues sin duplicados. Excluir material privado y distribuir referencias solo por canales autorizados. No ejecutar trabajo de los frentes.

**Archivos:** ops/, contracts/, docs/, seed, CI

**Aceptación:** Semilla tests; SHA remoto y acceso real; informe G0 con bloqueos. No implementar frentes ajenos. Verificar cuántas tarjetas pueden liberarse; Ready no implica gate remoto PASS si acceso no comprobado. G0 técnico y permisos/datos externos separados; prueba de auth/uso sin tokens; plan de recuperación. G0 técnico y permisos por persona separados; verificar procedimiento C08 y no repetir investigación general. Leer PRODUCT_BLUEPRINT y C09; validar UX01–UX09 y handoffs, registrar visión en reporte, sin implementar UI.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## A01 — Auditoría CEDAR y manifest
**Responsable:** I1 · P0

**Inicio:** P00. **Cierre adicional:** ninguno.

**Alcance:** Verificar origen/licencia, ZIP/carpeta, conteos, titular y etiquetas, dimensiones, hashes, calidad y duplicados. Sustituir test_seed_stubs_fail por test real de rechazo de ruta inválida.

**Archivos:** src/engine.py, tests/test_engine*, docs/contrib/I1.md

**Aceptación:** audit_dataset retorna contrato C01; conteos reales vs esperados; incidencias aprobadas antes del split; no subir datos. Entregar manifest privado a I2 y estado de licencia. No exigir una fecha de captura inexistente; validar los datos de origen.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## A02 — Preprocesamiento y descriptores
**Responsable:** I1 · P0

**Inicio:** P00. **Cierre adicional:** ninguno.

**Alcance:** Implementar grises, mediana, Otsu, bbox, aspect/padding, SIFT ORB BRISK; casos sin keypoints.

**Archivos:** src/engine.py, tests/test_engine*

**Aceptación:** Fixture blanco/color/gris, dimensions, dtype y caps; visualización autorizada de etapas; tests; no holdout.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## A03 — Motor de similitud y tabla de consultas
**Responsable:** I1 · P0

**Inicio:** A02, P00. **Cierre adicional:** A01, C01.

**Alcance:** Implementar L2/Hamming crossCheck, fórmulas, cinco refs, cache, tabla de 12 features por consulta, SIFT vector descriptivo. Primer flujo con dos imágenes abstractas y cinco referencias de fixture antes del procesamiento completo. Puede iniciar matching con fixtures antes del split; no generar features reales hasta split aprobado.

**Archivos:** src/engine.py, tests/test_engine*

**Aceptación:** Pruebas simetría/ausencia/idéntico, finitud, cardinalidad y split; benchmark train; G1 fixture, G2 features train/val.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## A04 — Modelo y scoring exportable
**Responsable:** I1 · P0

**Inicio:** A03. **Cierre adicional:** ninguno.

**Alcance:** Baseline y LR con scaler train; exportar coef/escala JSON; paridad y scoring; función verify_claim; contribución notebook.

**Archivos:** src/engine.py, tests/test_engine*, docs/contrib/I1.md

**Aceptación:** Convergencia, paridad 1e-8, no evidencia score 0, model_dict sin threshold; entregar train/val scores a I2; no test. C09: decision entero 0/1, 12 features y warning; paridad, ejemplo train autorizado para demo (si permiso), nunca holdout.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## B01 — Vertical slice web y contrato de captura
**Responsable:** I3 · P0

**Inicio:** P00. **Cierre adicional:** ninguno.

**Alcance:** Flask localhost, Canvas, registro, interfaz inicial; mock de resultados solo rotulado fixture; smoke con Drive Desktop. Puede iniciar con fixture de métricas y stub explícito; no declara inferencia real.

**Archivos:** src/web_app.py, web/, tests/test_web* , src/cli.py (serve)

**Aceptación:** Navegador real; API fixture, validación bytes/campos; prueba sync o bloqueo explícito; sin datos sensibles. CLI sirve fixture local sin modelo real, sin ocultar estado pendiente. UX01/UX02/UX07: navegación, estados pendientes, carga/canvas, error y foco, responsive; no decisión ficticia.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## B02 — Captura genuina/imitación y persistencia
**Responsable:** I3 · P0

**Inicio:** B01. **Cierre adicional:** ninguno.

**Alcance:** Ambas vistas; consentimiento; titular/actor/ref; PNG+sidecar+metadata; lock, recuperación, paths seguros.

**Archivos:** src/web_app.py, web/, tests/test_web*

**Aceptación:** Pruebas rechazo actor=owner en imitación, ref ajena, corrupto, traversal, no consentimiento, crash/rebuild; prueba local. UX03/UX04: contador genuinas n/5, persistencia y consentimiento; separar orígenes y confirmar solo estado local real.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## B03 — Dashboard analítico conectado al contrato
**Responsable:** I3 · P0

**Inicio:** B01. **Cierre adicional:** ninguno.

**Alcance:** Render metrics/ROC/figuras desde results dir; fixture rotulado; estado pendiente/inválido.

**Archivos:** web/, src/web_app.py, tests/test_web*

**Aceptación:** Valores exactos del fixture, sin métricas inventadas; no recomputar; errores claros y layout responsive. UX06: matriz/ROC/B0-M1, denominadores y null, un run, estado pendiente/inválido; fixture marcado.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## B04 — Integración web con modelo congelado
**Responsable:** I3 · P0

**Inicio:** B02, A04. **Cierre adicional:** B03, C03.

**Alcance:** Integrar verify_claim con 5 referencias, validación modelo y configuración, mostrar score/umbral/decisión y advertencia experimental; dashboard run real. Iniciar con modelo validation/fixture rotulado y luego sustituir por freeze aprobado; no esperar notebook terminado. Si espera C03, ejecutar B05 con excepción registrada; recibir bundle C08 y referencias demo autorizadas.

**Archivos:** src/web_app.py, web/, tests/test_web*, docs/contrib/I3.md, src/cli.py (opción --reference-catalog)

**Aceptación:** Prueba paridad notebook/web, 422/503, demo autorizada; métricas iguales a run; no simular autenticidad. Validar coincidencia config/model/run y no usar fixtures como resultado real. UX05/UX07: C09 catálogo privado opcional, decision y scores exactos, threshold>1, baja evidencia, 422/503, misma ejecución C08; no exponer CEDAR en imitación.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## B05 — Evidencia Drive y demo
**Responsable:** I3 · P0

**Inicio:** B02. **Cierre adicional:** ninguno.

**Alcance:** Comprobar subida/sync real y acceso docente, hash remoto; separar CEDAR (si permiso) de demo.

**Archivos:** docs/contrib/I3.md, docs/DECISIONES.md vía PR

**Aceptación:** Prueba desde web/segunda cuenta autorizada, metadata y estructura; estado real; contingencia manual declarada; sin datos en Git. UX03: verificación de Drive independiente de escritura; demo preparada sin afirmar recolección académica.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## C01 — Split, métricas y custodia
**Responsable:** I2 · P0

**Inicio:** P00. **Cierre adicional:** A01.

**Alcance:** Implementar split y assertions, métricas, calibración; usar fixture hasta manifest A01. Congelar split tras A01. I2 recibe manifest y acceso autorizado a la misma copia CEDAR; mientras tanto tests fixture. Leer guía I2.

**Archivos:** src/evaluation.py, tests/test_eval*, docs/contrib/I2.md (cambios contracts/ solo por acuerdo)

**Aceptación:** Unit tests matriz conocida, cero divisor, ROC continuo, threshold ties y disjunción; split real aprobado G2; no mirar test. Iniciar con fixtures; cierre real requiere A01. Validar hashes y disjunción; usar IDs con tipos consistentes al leer CSV.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## C02 — Notebook Colab fases 1–3 y gate freeze
**Responsable:** I2 · P0

**Inicio:** P00. **Cierre adicional:** C01, A04.

**Alcance:** Preparar celdas, entorno, rutas, EDA y visuales, interpretación; integrar funciones I1 conforme disponibles; validación y freeze. Puede preparar el notebook sin que C01 esté cerrado; no mantener dos WIP salvo bloqueo externo explícito. Aplicar matriz Q y seis propiedades del paper. Seguir docs/GUIA_ANTIGRAVITY.md; preparar C02/D01 con excepción WIP si C01 espera A01.

**Archivos:** notebooks/, docs/COLAB_CRISP_MLQ.md

**Aceptación:** Notebook runnable train/validation con A04, todos los textos con evidencia; test bloqueado hasta hash y aprobación. Iniciar esqueleto sin A04; cerrar tras train/validation real con A04. Ejecutar hasta fase 3, no Run All pre-freeze. Evidencia e interpretación por fase; no usar resultados de fixture como resultados reales.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## C03 — Freeze, holdout y evaluación final
**Responsable:** I2 · P0

**Inicio:** A04, C02. **Cierre adicional:** ninguno.

**Alcance:** Verificar model/config/split/source hashes, calibrar validation, aprobar freeze y ejecutar test; exportar métricas y resultados. Congelar fuente analítica y modelo desde validación; registrar test en ruta privada y exportar bundle de inferencia/metrics. Revisor I1 o I3 confirma freeze sin inspeccionar test. Aplicar C08: validar bundle completo y modo reproducción antes de test, sin reentrenar en Run All.

**Archivos:** src/evaluation.py, notebooks/, .local/

**Aceptación:** 430 consultas esperadas si íntegro; números reales; ocho métricas, ROC, matriz, errores y limitaciones; no retuning. Pruebas negativas de hash alterado y freeze no aprobado; aprobación real y snapshot exacto. Entregar bundle C08 para U02/U05; validar catálogo demo de train si autorizado, no exponer test.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## C04 — Colab completo y QA CRISP-ML(Q)
**Responsable:** I2 · P0

**Inicio:** C03. **Cierre adicional:** B04, B05.

**Alcance:** Completar fases 4–6, Run All CPU limpio en modo reproducción del freeze (no nueva optimización), interpretación y matriz Q. Integrar evidencias B04/B05 sin esperar para redactar. Run All con split y modelo congelados, OUT nuevo; si espera B04/B05, avanzar D02 con excepción WIP.

**Archivos:** notebooks/, docs/COLAB_CRISP_MLQ.md, docs/contrib/I2.md

**Aceptación:** Notebook real con outputs autorizados y enlace docente; trazabilidad §3.1–3.6, criterios de negocio/ML/económicos, seis medidas de calidad, evidencia despliegue/monitoreo y limitaciones; pruebas no ejecutadas explícitas. C08: notebook revisado sin información privada; entregar archivo ejecutado fuera de Git. UX08: incorporar evidencia de paridad, run, despliegue/monitoreo y límites de Canvas.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## D01 — Borradores académicos paralelos
**Responsable:** I2 · P0

**Inicio:** P00. **Cierre adicional:** ninguno.

**Alcance:** I1 métodos y estado arte; I3 plataforma; I2 protocolo y plantilla LACCEI. Cada uno entrega su propio fragmento al cerrar su tarjeta, I2 consolida. I1 e I3 redactan sus contribuciones en archivos propios; I2 consolida sin editar archivos de otros durante sus tareas.

**Archivos:** docs/contrib/, docs/ACADEMICO.md

**Aceptación:** Citas verificadas, plantilla real o bloqueo, sin resultados inventados; ocho apartados previstos; cada contribución independiente. No esperar resultados para bosquejo, no inventar citas.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## D02 — Paper y presentación final
**Responsable:** I2 · P0

**Inicio:** D01, C03. **Cierre adicional:** B04.

**Alcance:** I2 ensambla paper y presentación; I1 e I3 entregan contribuciones y revisan/ensayan. No esperar B04 para redactar; cerrar con evidencia real de B04.

**Archivos:** docs/contrib/, delivery/ (local)

**Aceptación:** Cifras coinciden con run, límites y desviación docente; presentación 8 apartados; archivos finales reales. UX08: guion y cifras coherentes con el producto y notebook, sin inventar cumplimiento.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## R00 — Ensamblado y paquete candidato
**Responsable:** I3 · P0

**Inicio:** B04, B05. **Cierre adicional:** C04, D02.

**Alcance:** Preparar empaquetado desde SHA y run aprobados, CLI audit/serve y main generado; incluir recursos web, config, notebook, paper/slides y artefactos autorizados. Iniciar sin esperar textos finales; cierre tras C04/D02. No reentrenar. delivery/ privado, no en stage; build desde fragmentos sincronizados.

**Archivos:** ops/, src/cli.py, README.md, requirements.txt, delivery/ (privado)

**Aceptación:** Prueba instalación limpia y main sin src, hash artefactos, README pasos reales, paquete sin secretos ni firmas, discrepancias académicas declaradas; entregar a R01. Verificar entrega sin src y sin depender del checkout; no subir archivos finales sin revisión. UX09: CLI y recursos, catálogo privado opcional por ruta externa; probar paquete limpio sin LLM.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## R01 — Auditoría release independiente
**Responsable:** I1 · P0

**Inicio:** R00. **Cierre adicional:** ninguno.

**Alcance:** I1 coordina revisión independiente de release de I3 e I2; los tres validan sus entregables; auditar paquete desde extracción limpia y acceso, sin publicar datos.

**Archivos:** ops/, docs/QA_RELEASE.md, delivery/ (local)

**Aceptación:** Otro miembro reproduce; sin secretos/datos; reporte PASS/FAIL/BLOCKED/NOT RUN; release final solo con aprobación. Si I1 sin cuota, I1 humano ejecuta checklist manual; revisor alterno que no sea autor de cambio. Repetir UX01–UX09 y guion de demo, reportar estados reales y evidencia.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.

## X01 — Análisis complementario de incertidumbre
**Responsable:** I1 · P1

**Inicio:** C03. **Cierre adicional:** ninguno.

**Alcance:** Si sobra tiempo, bootstrap por titular de métricas congeladas, descriptivo sin retuning.

**Archivos:** docs/contrib/I1.md

**Aceptación:** Semilla, método y limitaciones; no afecta umbrales ni prioridad P0.

**DoD:** pruebas, revisión no autor, merge, evidencia y handoff.


## v2.2
UX01–UX09 están incorporados en aceptación de tarjetas existentes. Leer docs/PRODUCT_BLUEPRINT.md y C09. No se cambian propietarios ni dependencias.
