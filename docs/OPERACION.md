# Operación asíncrona y continuidad — v2
CRISP-ML(Q) controla calidad científica; Kanban controla flujo; contratos y fixtures habilitan paralelismo; GitHub Flow integra incrementos pequeños. Sin orquestador ni ceremonias obligatorias. Reglas de cuota: CONTINUIDAD_AGENTES.md.

## Propietarios
| Persona | Fuente exclusiva | Contribución y entrega |
|---|---|---|
| I1 Codex / ChatGPT Plus | src/engine.py, tests/test_engine*, docs/contrib/I1.md | CEDAR, preprocessing, descriptores, similitud, ML y scoring; entrega funciones y diagnósticos para Colab; R01 revisión candidata |
| I2 Antigravity / Google AI Pro | src/evaluation.py, tests/test_eval*, notebooks/, docs/contrib/I2.md | split, calibración, freeze, holdout, Colab completo, paper/slides; custodia científica |
| I3 OpenCode / ChatGPT Plus + Go | src/web_app.py, src/cli.py, web/, tests/test_web*, ops/, docs/contrib/I3.md | P00, contratos coordinados, web, Drive, dashboard, entrega R00 |

Contratos y config no se modifican unilateralmente. I1 no edita notebook, I3 no modifica motor, I2 no modifica web. main.py generado por cada rama tras sincronizar; si conflicto, integrar fragmentos y regenerar (no elegir una versión vieja del main). I2 integra contribuciones académicas. Entregar evidencias por Issue y artefactos privados autorizados; texto/JSON/CSV portable, no sesión de agente. No pasar datos privados a asistentes.

## Kanban y merge
GitHub Issues es estado único tras importación. Labels status:backlog/ready/in-progress/review/done, blocked adicional, P0/P1/P2, I1/I2/I3. Claim: verificar Issue, asignarse, comentar SHA y archivos. Inicio requiere depends_on Done; cierre requiere además completion_requires Done. Se permiten fixtures anticipados explícitos. Actualizar dependencias el responsable de la tarjeta, no esperar al coordinador. P00 es excepción de arranque, no implementación completa. WIP objetivo 3 total (1 por persona, incluye review/bloqueadas); si no hay forma de desbloquear, excepción de 1 tarjeta adicional por persona, registrada y temporal. Priorizar revisión y desbloqueo. Revisor disponible distinto del autor; ciencia: I2 y otro humano para freeze; contrato: afectados; integración rutinaria: cualquiera no autor. No autoaprobar. Si nadie conectado, PR listo + checkpoint y continuar solo tarea independiente permitida. GitHub Free privado puede no permitir protección: política humana, no prometer enforcement.

Handoff mínimo por comentario: ID | estado | rama/PR/SHA | archivos | hecho | pruebas (comando, resultado) | bloqueo y propietario | siguiente comando | artefacto privado y hash (sin secretos). Antes de cortar sesión, commit seguro y push de rama si auth, sin publicar datos. Si red cae, commit local y registrar; sincronizar cuando vuelva. Si GitHub cae, I3 único registro temporal; no doble tablero. Si agente se agota, el humano usa terminal/IDE y el mismo contrato. Handoff por rama/Issue, no cuenta compartida.

## Gates
G0: repositorio público `KiritoHyrules/signaverify`, árbol y SHA de `main` verificados, Issues reconciliados, contratos, pruebas de semilla y entorno. Los accesos individuales, CEDAR, Colab, Drive y permiso docente se registran por separado. G1: vertical slice fixture: captura local + motor mínimo + respuesta/dashboard rotulado, no ML real. G2: auditoría CEDAR, split y features train/validation, QA fases 1–2. G3: modelo/umbral/config/fuente analítica congelados, autorización humana I2 + revisor, test único, export; no esperar web. G4: web/Drive, notebook reproducible, paper y slides, paquete limpio, auditoría R01. Cada gate PASS/PARTIAL/FAIL/BLOCKED; no inferir aprobación externa.

| Ventana Lima (objetivo, no garantía) | I1 | I2 | I3 |
|---|---|---|---|
| Sáb 12 primera sesión | A01 auditoría, A02 | C01 split/metrics con fixture | P00, B01 web fixture |
| Sáb tarde/noche | A03/A04 motor train/val | C02 notebook, revisión y freeze cuando listo | B02/B03 captura/dashboard/Drive |
| Dom 13 mañana | entrega modelo y apoyo pre-freeze | C03 test, C04 notebook, D02 | B04/B05 integración y evidencia |
| Dom tarde | R01 QA independiente | paper/slides, resultados | R00 paquete candidato |

Fecha interna sugerida domingo 13 18:00; EF 15-12. Priorizar P0; quitar X01/P1, no controles críticos. Si plazo imposible reportar faltantes. No prometer que las horas o cuotas alcanzarán. P00 no espera a una reunión de tres; cada uno verifica acceso cuando se conecta.

## Aclaración v2.1: liberación parcial y continuidad
Publicar P00 técnico cuando repositorio/contratos/pruebas de semilla y acceso de I3 estén comprobados; registrar accesos I1/I2 como pendientes hasta que ellos se conecten. No marcar G0 global PASS sin confirmar cada requisito. I3 puede liberar por Issue actividades de fixture o auditoría sin esperar cuentas externas, indicando qué dependencia se exceptúa y por qué; para cerrar tareas de datos reales exigir sus evidencias. No tratar Ready como aprobación de permisos. Revisor flexible; si nadie está disponible, dejar PR y continuar una tarea independiente con excepción WIP explícita (no autoaprobar). Si C01 espera A01, I2 prepara C02 o D01; si C04 espera B04/B05, I2 prepara D02; si B04 espera C03, I3 ejecuta B05. Antes de iniciar otra rama, guardar cambios seguros; no abrir dos ramas que modifiquen simultáneamente el mismo archivo. I3 comparte los tres PDF por canal privado autorizado y comunica instrucciones de acceso a CEDAR a I1 e I2. Verificar hashes de copias. No publicar datos en Git ni adjuntar firmas a asistentes.
