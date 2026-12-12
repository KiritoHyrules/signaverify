# P00 — Informe de bootstrap de SignaVerify

**Estado: P00 en curso.** La evidencia local acredita la semilla, no una aplicación ejecutada ni un modelo entrenado. Se creó el repositorio público [KiritoHyrules/signaverify](https://github.com/KiritoHyrules/signaverify), con `main` como rama principal; GitHub confirmó que está vacío antes del primer push. Aún no hay SHA remoto. No se inició B01 ni trabajo de I1/I2.

## Evidencias y comprobaciones

| Comprobación | Estado | Evidencia |
|---|---|---|
| ZIP V2.2 | PASS | Se verificaron las rutas y 55 SHA-256 del manifiesto original. El manifiesto del ZIP no corresponde al árbol corregido y queda fuera del repositorio. |
| Semilla | PASS | `python ops/check_seed.py --bootstrap`: 19 tarjetas, DAG acíclico, config y notebook válidos; notebook sin outputs. `python ops/build_main.py --check`: generado reproducible. `python main.py --help`: conserva `audit`, `serve` y `--config`. |
| Pruebas | PASS local | `python -m unittest discover -s tests -v`: 11/11 en la semilla, 14/14 tras el primer cambio y 17/17 tras las correcciones de revisión. Importador: RED observado antes del cambio y tres pruebas verdes después con GitHub simulado; no acredita `--apply` real. Las tres pruebas de contrato reprodujeron los hallazgos y quedaron verdes después de corregirlos. |
| Integridad de tarjetas | PASS | Comparación de las 19 filas de `KANBAN.md` con `ops/issues.json`: IDs, responsables, prioridades y dependencias de inicio/cierre coinciden. Se conservan topología y estados iniciales de V2.2. `contracts/config.json` no cambió. |
| Dependencias CPU | PASS local | Primer intento con Python 3.15.2 sin NumPy: el smoke falló. Venv nuevo Windows x86-64, Python 3.12.16 e instalación por wheels: `python -m pip check` sin conflictos; `python ops/smoke_env.py` y `--analytics-only` PASS. SIFT/ORB/BRISK: 17/114/77 puntos del fixture, no de CEDAR. Smoke de regresión logística y Flask sobre fixtures. |
| Versiones | PASS local | NumPy 2.5.5, pandas 2.3.3, OpenCV headless 4.14.0.94 (módulo 4.14.0), scikit-learn 1.10.0, Matplotlib 3.11.2 y Flask 3.1.3. `constraints-windows-py312.txt` refleja la resolución local; no es un lock de Colab. |
| Reinstalación fijada | PASS local | Primer intento: `ResolutionImpossible` por transcripción de versiones transitivas. Tras comparar con los metadatos instalados y corregir tres pins, un venv nuevo con `pip install --only-binary :all: -r requirements.txt -c constraints-windows-py312.txt` pasó `pip check`, el smoke completo y 14/14 pruebas. |
| CEDAR, integridad preliminar | PASS local | 2 640 PNG decodificados: 55 titulares por clase, 1 320 genuinas y 1 320 imitaciones; 24 por clase y titular. 0 nombres fuera del patrón, 0 errores de decodificación, 0 imágenes de RGB constante, 0 duplicados exactos por bytes o matriz RGB. No se exportaron archivos, identificadores ni hashes individuales. A01 conserva la auditoría semántica, calidad y manifest privado. |
| CEDAR, autorización | BLOCKED | La nota local no acredita licencia o redistribución. No hay autorización docente verificada: las 24 genuinas por titular no satisfacen la recolección propia de 30 genuinas exigida por EF. No transferir archivos ni enlaces privados sin autorización. |
| Colab y Drive | NOT RUN | Revisión estática: seis fases e interpretación, development bloquea test; reproducción conserva guard explícito hasta C03 y no recalibra. No se ejecutó Colab CPU, no se montó Drive ni se verificó acceso, sincronización o permiso docente. |
| Importación de Issues | PASS dry-run / NOT RUN remoto | `python ops/import_issues.py --repo KiritoHyrules/signaverify`: 19 entradas, ninguna llamada remota. `--apply`, colaboración y etiquetas remotas no ejecutados. |
| Verificación independiente local | PASS tras corrección | Verificó el guard de importación con destinos inyectados, la resolución de 27 pins y los blobs del índice. Dos hallazgos de integración y seguridad documental se corrigieron y se revalidaron de forma independiente. No acredita acceso remoto. |
| Revisión nativa | BLOCKED, no bloqueante por decisión del usuario | El candidato íntegro excedió el límite (`lens_context_budget_exceeded`), sin crear autoridad. El tramo de contratos, Colab y base Python (32 archivos) quedó congelado con consentimiento. Esta sesión no puede ejecutar los cuatro revisores nativos en el grupo de primer plano requerido. No se lanzó ningún revisor, no hay veredicto ni recibo, y no se reinició ni se desactivó la integración. |
| Identidad y destino | PASS | `gh api user` confirmó `KiritoHyrules`; REST devolvió 404 antes de crear el destino público. Después, REST verificó `full_name`, `visibility=public`, `default_branch=main`, permisos `push=true` y `admin=true`, Issues habilitados y repositorio no archivado. Fecha de creación del destino: `2026-12-12T18:38:22Z`. La consulta de `main` devolvió 409 y `git ls-remote --heads` confirmó cero ramas. Git usa únicamente configuración local con el correo `noreply` basado en el ID de la cuenta, según la regla oficial para su fecha de creación. |
| Publicación de contenido | NOT RUN | No se hizo push ni se verificó un árbol publicado. |

Commits locales en `bootstrap/p00`: `505af68` producto y contratos, `57e2152` semilla Colab y `4c53cf9` base Python y smoke CPU. Aún quedan por confirmar y auditar los commits del Kanban, automatización y traspaso. No usar estos SHA parciales para incorporar colaboradores.

### Contraste académico

- EF, pp. 1–2, 5–7: captura genuina e imitación, Drive, recolección propia, entrega académica y `main.py` único. CEDAR no cubre la procedencia ni el mínimo de genuinas; la demo Canvas no subsana esa desviación. Se conservan el notebook adicional reportado por el usuario y el `main.py` generado.
- Özyurt et al., arXiv:2401.09467v1, pp. 1, 3–8: MobileNetV2 y selección de características pertenecen al antecedente, no al núcleo de similitud asignado al Grupo 4 ni a resultados de SignaVerify.
- Studer et al., arXiv:2003.05155v2, pp. 4–5, 7, 12–13: seis fases y aseguramiento de calidad. El notebook conserva la arquitectura de fases/Q; las celdas preparadas no acreditan ejecución científica.
- Se contrastaron referencias públicas de [OpenCV](https://docs.opencv.org/4.x/dc/dc3/tutorial_py_matcher.html), [scikit-learn](https://scikit-learn.org/stable/common_pitfalls.html), [Colab](https://research.google.com/colaboratory/faq.html), [Drive](https://support.google.com/drive/answer/13401938), [GitHub CLI](https://cli.github.com/manual/gh_repo_view), [Codex](https://developers.openai.com/codex/guides/agents-md), [Antigravity](https://antigravity.google/docs/rules/) y [OpenCode](https://opencode.ai/docs/instructions/). La consulta documental no verifica cuentas, cuotas ni permisos.

## Validación de la visión del producto

| Pantalla | Dependencia funcional | Aceptación prevista, no ejecutada |
|---|---|---|
| `/` Inicio | Navega y explica estados aun sin modelo, datos ni Drive. | UX01 y parte de UX07; B01. |
| `/verify` Verificar | `POST /api/verify` usa exactamente cinco genuinas del origen elegido y consume los seis campos de `verify_claim` C03/C09; no persiste candidata ni recalcula score. El catálogo CEDAR autorizado de train es opcional y no aparece en la API de imitación. | UX02/UX05/UX07; errores de entrada 400/413/422 según caso, referencias insuficientes 422, modelo incompatible/ausente 503; baja evidencia válida: rechazo advertido, no error técnico. B01/A04/B04. |
| `/capture` Registrar | PNG consentido, sidecar y commit local antes de 201; contador de genuinas, no cuota del EF. | UX03; B02/B05. Escribir en carpeta sincronizada no equivale a observar el archivo en Drive. |
| `/imitate` Captura de imitación | Actor distinto, referencia de demo autorizada, persistencia independiente. No hay acceso a catálogos CEDAR ni incorporación al benchmark. | UX04; B02. |
| `/dashboard` Resultados | `metrics.json`, ROC B0/M1 y `run_manifest.json` del mismo run, ligados a modelo/config de Verificar. Seis métricas de clasificación, matriz y ROC/AUC; n, denominadores y null como indefinida. Sin reentrenar, recalcular ni combinar runs. | UX06; B03/B04. UX08 vincula el mismo run con Colab y paridad, no el último archivo que exista; C04/D02/R01. |

**UX09:** R00/R01 deberán comprobar release local limpio con `main.py`, recursos, CLI, artefactos autorizados y sin dependencia de un LLM. P00 solo comprobó semilla, dependencias y CLI help. Accesibilidad, responsive, errores navegador, flujo Drive, paridad y criterios UX01–UX09 quedan como escenarios de aceptación, no como PASS de producto.

### Revisión técnica directa

| Lente | Resultado observado |
|---|---|
| Seguridad | `ops/build_main.py` lee cuatro rutas fijas y usa AST y `compile`, sin importar fragmentos, ejecutar código generado ni invocar un intérprete hijo. No es un sandbox: se revisa código fuente confiable antes de ejecutarlo. El importador invoca `gh` con argumentos separados, no a través de un shell, y valida nombre, visibilidad y rama antes de escribir. |
| Resiliencia | `build_main.py --check` no escribe; validación y compilación anteceden a la generación. El importador detecta prefijos duplicados antes de cualquier mutación; una ejecución serial posterior conserva los números de las tarjetas ya creadas. La reinstalación en venv limpio separa los pins Windows de la resolución pendiente de Colab. |
| Legibilidad | Blueprint, contrato, tarjetas y handoffs distinguen verificación vs. Resultados, modelo congelado vs. fixture, y persistencia local vs. Drive verificado. Mantienen las cinco pantallas, los nueve escenarios y el control de un mismo split/run. |
| Confiabilidad | La semilla recrea `main.py` de forma determinista; los smoke y pruebas locales comprueban dependencias, guards y formatos, no producto completo. No se encontró otro defecto material dentro del alcance P00. |

### Handoffs y decisiones

- **I1 → I2:** A01 entrega inventario privado y evidencia de una copia CEDAR autorizada; C01 genera el split. A03 sirve features de train/validation con las 12 claves C03 en orden canónico. A04 entrega API `verify_claim`, scorer y modelo sin umbrales para calibración de I2; prueba de paridad y muestra de train solo si se puede compartir. I1 no recibe consultas de test para tunear.
- **I2 → I3:** C03 añade `threshold` y `baseline_threshold` precongelados, y entrega `model.json`, `metrics.json`, ambos ROC y `run_manifest.json` con hashes C09, más la config exacta. B04 verifica identidad de run y que el `split_sha256` coincida entre métricas, modelo, manifest y el freeze aprobado, sin recibir el split. La revisión independiente detectó que los hashes por archivo no bastaban: dos ejecuciones podían tener iguales etiquetas `CEDAR`/`test` pero usar splits distintos. C04 reproduce el freeze sin volver a entrenar. B03 puede arrancar con fixture rotulado.
- **I3 → I2:** B04 devuelve evidencia de paridad web/motor y UX; B05 aporta evidencia Drive de una captura concreta. I2 las incorpora en fases 5–6 y explicita el cambio de dominio Canvas → CEDAR. El estado cloud no se deduce de la ruta de guardado. No se agregó endpoint, dependencia de aplicación ni servicio.
- **Operación pública:** importador limitado al destino nominal `PUBLIC`/`main`; detecta duplicados antes de crear etiquetas y no reescribe Issues existentes. Los Issues públicos no reciben capturas, enlaces restringidos, rutas personales, dumps ni credenciales. El repositorio público no equivale a despliegue web ni a permiso para redistribuir datos.
- **Salvaguardas conservadas:** la verificación independiente también detectó omisiones en las instrucciones. Se repuso la prohibición de solicitar credenciales en texto y se conservaron las restricciones de Colab: copia al runtime, sin lectura masiva directa de Drive ni estado heredado, instalación mínima validada y resultados agregados.

## Auditoría de publicación y condiciones de inicio

La copia local se creó desde un inventario permitido de fuentes, documentos, fixtures sintéticos y recursos vacíos; excluyó los tres PDF, el manifiesto original y todo `data/`. Se revisaron los 56 archivos del índice, su correspondencia con el contenido local UTF-8 y patrones de correo, credenciales, rutas personales, enlaces privados y contenido embebido. `git check-ignore -v` confirmó reglas para PDF, imágenes, CEDAR, `.env`, credenciales, modelos, catálogos, resultados y entregables. La bitácora de trabajo local está en exclusiones Git locales y no se publicará. No había historial remoto al crear el repositorio. Falta auditar todos los commits que se enviarán y comparar árbol, rama, visibilidad, SHA, CI, Issues y lectura pública después de publicar.

| Frente | Condición de inicio |
|---|---|
| I1/Codex | A01 Ready o excepción autorizada; acceso a copia CEDAR y condiciones de uso antes de auditar datos reales. Sin eso, solo alcance de fixture autorizado, sin emitir manifest real. A02 conserva sus dependencias. |
| I2/Antigravity | C01 Ready o excepción registrada para fixtures. C01 no cierra sin A01 y aprobación del split. C02 puede preparar estructura bajo excepción y mantiene sus dependencias de cierre; no abrir test antes de freeze aprobado. |
| I3/OpenCode | No iniciar B01 en P00. Tras liberación registrada, B01 puede trabajar con fixtures sin bloquearse por Drive, Colab o CEDAR; B04 científico requiere bundle de C03. |

Antes del handoff real, preparar y auditar commits revisables, publicar sin force push, reconciliar 19 Issues sin duplicarlos y confirmar lectura y permisos de colaboración por separado. Los mensajes [`I1_CODEX.md`](../prompts/I1_CODEX.md) e [`I2_ANTIGRAVITY.md`](../prompts/I2_ANTIGRAVITY.md) están preparados; se completan con URL y SHA de contenido verificados cuando existan. Mantener S/0 adicional y confirmar ajustes de cuotas por titular de cuenta, sin inferirlos de la configuración local.
