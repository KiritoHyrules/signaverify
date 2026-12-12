# Política de cuotas, continuidad y costo incremental cero
Consulta oficial 12-12-2026. No conocemos saldos, renovaciones, modelos habilitados ni rollout de sus cuentas. No extrapolar números de mensajes de blogs.

| Persona | Riesgo real | Política |
|---|---|---|
| I1 ChatGPT Plus + Codex | Codex incluido en planes elegibles; OpenAI anuncia uso compartido ChatGPT/Codex desde diciembre; tareas grandes consumen más, los reset dependen de cuenta | Entrar con cuenta ChatGPT; verificar Usage/reset; usar Codex local para ramas, sin comprar créditos/reset, sin API facturada. Instant chat puede ayudar si disponible según documentación, sin datos privados. |
| I2 Google AI Pro + Antigravity | cuota por trabajo/modelo/capacidad, límites de ventana/semanales variables; Gemini Pro no garantiza API ilimitada ni Colab Pro | Settings > Models, revisar cuota/reset; AI Credit Overages = Never; modelo incluido de menor costo adecuado para documentación y tests, reservar razonamiento fuerte para freeze. No Gemini API ni cloud tasks obligatorias. |
| I3 ChatGPT Plus + OpenCode Go | OpenCode con Sign in with ChatGPT consume el plan OpenAI; cambiar a otro cliente no regenera cuota. Go es un proveedor distinto, sus modelos pagados comparten allowance con ventanas 5h/semanal/mensual según documentación | Verificar `/connect`, `/models`, cuenta correcta, proveedor real. Mantener Use balance desactivado; usar modelos Go incluidos para implementación rutinaria, OpenAI para contratos/depuración difícil, modelos gratuitos solo si disponibles y política aceptable. No compartir credenciales ni usar claves API facturadas. |

## Antes del primer trabajo (P00 y onboarding)
Cada persona confirma localmente: auth, modelo disponible, cuota/reset visibles, overages desactivados, git/gh, acceso y entorno. Reportar solo estado disponible/limitado/agotado y próximo reset si visible; no screenshot de cuenta ni identificadores. No exigir instalar plugins/agentes adicionales. No prometer equivalencia de capacidades ni un número fijo de prompts.

## Estrategia de consumo (reglas de equipo, no límites del proveedor)
1. Una sesión por tarjeta o subentrega; pedir plan de 3–5 pasos y ejecución, no análisis repetitivo de todo el repo. Leer AGENTS, tarjeta, contrato, código y tests relevantes; no enviar PDFs completos ni dataset al contexto en cada turno. P00 lee fuentes una vez; usa sección/página luego.
2. Preferir razonamiento moderado, elevar solo para fallo reproducible, contrato crítico o fuga. No lanzar agentes paralelos, búsquedas masivas ni multi-review automáticamente. Revisión focalizada por diff. Reservar aproximadamente el último cuarto de la cuota visible para integración/bugs, objetivo flexible si la UI no muestra porcentaje.
3. Checkpoint antes de refactor, antes de cambiar modelo y antes de cada ejecución larga: git status/diff, test relevante, commit de código seguro, comentario Issue. Comandos de Python, OpenCV, pytest/unittest, git, render notebook no necesitan inferencia de LLM. Entrenamiento CPU independiente del agente. Ejecutar scripts directamente, no volver a preguntar al LLM por cada log.
4. Si proveedor rechaza por cuota: detener reintentos, guardar diff y commit, reportar bloqueo/reset real, pasar al otro proveedor propio incluido solo si existe (I3), o trabajo humano manual. I1/I2 no dependen de tener otro pago: pueden correr tests, resolver errores conocidos, redactar, abrir PR y revisar. Reasignación explícita a otro miembro solo con handoff y dueño; no iniciar cambio duplicado. Si I2 se agota, no autorizar test sin revisión humana; I1/I3 ayudan con texto/pruebas, custodia sigue documentada.
5. Recuperación de sesión: clonar/sync main, checkout rama registrada, leer último comentario, ejecutar siguiente comando, verificar tests; no necesidad de memoria del agente. Si falta cuota para concluir, entregar subconjunto verificable, no inventar Done.

## Infraestructura gratuita y contingencia
- Colab CPU gratuito, recursos variables y no garantizados; no usar como servidor. Copiar inputs autorizados a runtime local; checkpoints de train/val y artifacts con hash al Drive autorizado después de cada fase, no miles de lecturas. Si se corta, recrear entorno, verificar hashes y continuar desde artefactos; fallback local Jupyter/CLI para cálculo, luego abrir/ejecutar Colab cuando disponible. No afirmar Colab PASS hasta una ejecución real.
- GitHub privado Free: protección de ramas no garantizada; revisión manual y merge autorizado. Actions cuota, configurar stop on budget/evitar gasto y solo job Linux corto, cancelación de duplicados. Si CI falla por cuota, evidencia local equivalente con Python/versiones y comandos. No subir datos ni artifacts masivos.
- Drive: comprobar espacio, cuenta, ruta sincronizada y permisos; no suponer almacenamiento ilimitado. Un solo escritor de capturas. Si sync falla, copia local y subida manual autorizada, declarar diferencia; no borrar evidencia. CEDAR no se redistribuye sin licencia. Sin pago ni créditos promocionales como dependencia.

## Fuentes oficiales (verificadas en consulta; revisar UI real)
- https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan
- https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-usage-limits (transición desde diciembre, Instant no descuenta de ese allowance según artículo).
- https://antigravity.google/docs/plans/ y https://antigravity.google/docs/settings/
- https://opencode.ai/docs/providers (Sign in with ChatGPT) y https://opencode.ai/docs/console/go/ (Go compartido por modelos, Use balance, ventanas; la oferta puede cambiar).
- https://research.google.com/colaboratory/faq.html
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- https://docs.github.com/en/actions/concepts/billing-and-usage

## v2.1: configuración recomendada I2 (12-12-2026)
Google AI Pro de pago: modelo habitual recomendado Gemini 4 Hydrogen Medium para tareas definidas y pruebas; Gemini 4 Carbon High para C01 (diseño/QA), C03 (freeze y análisis crítico) y revisión metodológica final. Alternativa Gemini 4 Neon High para un defecto científico complejo si está habilitado y hay cuota; no usar Extra ni Orchestrator continuamente. No asumir cuotas independientes entre modelos Gemini: Carbon está dentro de cuota compartida Gemini. Revisar View Usage antes de cambiar. Si no aparece Carbon/Neon, usar Hydrogen High para decisiones difíciles si disponible; no comprar créditos ni cambiar de plan. La UI real manda. AI Credit Overages=Never; no API key personal activa. Desactivar ejecuciones paralelas y revisar diff/comandos antes de aprobar acciones sensibles. Fuentes: https://antigravity.google/docs/models/ ; https://antigravity.google/docs/plans/ ; https://support.google.com/googleone/answer/14534406?hl=es . La elección de modelo es recomendación operativa, no benchmark de rendimiento ni garantía de cuota.
