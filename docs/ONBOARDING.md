# Onboarding después de G0
Cada integrante usa su cuenta y su agente; consulta `CONTINUIDAD_AGENTES.md`. Clona `KiritoHyrules/signaverify` cuando I3 comunique URL y SHA verificados. La lectura pública no equivale a permiso de escritura. Abre la raíz y verifica `git status`, `git rev-parse HEAD` y tu Issue. Lee AGENTS, PROJECT_SPEC, PRODUCT_BLUEPRINT y COMMON (C09 incluido). Crea venv aislado, instala requirements, ejecuta `pip check`, `check_seed`, `build_main --check` y unittest. I1 entrega inventario privado a I2; I2 genera el split y custodia test. I3 recibe fixtures y el bundle C09; no recibe test crudo. No compartas firmas con asistentes.

## I1 — Codex, primera A01
> Lee AGENTS.md, PROJECT_SPEC.md, contracts/COMMON.md, docs/EXPERIMENTO.md y docs/CONTINUIDAD_AGENTES.md; toma A01 en Issues si Ready. Audita CEDAR, evidencia/licencia, no entrenes hasta split aprobado I2. Implementa A02–A04 por tarjetas, fixtures y pruebas; entrega funciones, manifest privado y resultados train/val. No edites notebook ni test holdout. Usa cuenta Plus, no API de pago, conserva checkpoint y handoff. Reporta SHA, PR, pruebas, bloqueos y siguiente comando. No declares Done sin merge.

## I2 — Antigravity, primera C01
> Lee AGENTS.md, PROJECT_SPEC.md, contracts/COMMON.md, docs/EXPERIMENTO.md, docs/COLAB_CRISP_MLQ.md, docs/CRISP_Q_MATRIX.md y docs/CONTINUIDAD_AGENTES.md. Toma C01; implementa split, calibración y métricas con fixtures hasta recibir manifest de I1. Eres dueño de notebook, QA científico y paper/slides. Completa C02/C03/C04 sin editar motor/web; usa fuente de I1 y evidencias de I3. No uses test antes de freeze revisado. Google AI Pro: comprueba cuota y desactiva AI Credit Overages. No usar API pagada. Handoff y pruebas por Issue; sin resultados inventados.

## I3 — OpenCode, P00 y luego B01
> Ejecuta PROMPT_BOOTSTRAP.md solo para P00. Después B01: Flask, Canvas, CLI serve, fixture de resultados, Drive smoke. Eres dueño de web/Drive/dashboard y paquete R00. No edites notebook/motor. Comprueba OpenAI/Go y desactiva Use balance; conserva contexto por Issue. Integra model JSON y resultado real de I2 tras freeze; entregar evidencia y texto de fases 5/6 a I2. No exponer servidor local. PR pequeño, tests y revisión no autor.

## v2.1 — instrucciones ampliadas
I2 debe leer `docs/GUIA_ANTIGRAVITY.md` y comenzar con `prompts/I2_ANTIGRAVITY.md`, no con el prompt de P00. I1 comienza con `prompts/I1_CODEX.md`. I3 comparte enlace real de repo e invitación, PDF originales por medio permitido y ruta/instrucciones autorizadas de CEDAR. Ninguno descarga ZIP de bootstrap completo como sustituto de clonar el main publicado. Ver C08 para artefactos y reproducción. Si el agente no detecta AGENTS.md, abrirlo y pedir lectura explícita.
