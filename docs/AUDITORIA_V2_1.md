# Auditoría de revisión v2.1 — 12-12-2026
Origen: ZIP V2 exacto extraído, 48 entradas, 47 hashes verificados, 7 pruebas de semilla PASS. Lectura de AGENTS, contratos, notebook, scripts, Kanban, 19 tarjetas, guías, dependencias y release. No se inspeccionó CEDAR local ni cuentas reales.

| Hallazgo | Corrección | Verificación pendiente |
|---|---|---|
| Notebook semilla llamaba fit y choose_threshold siempre, incluso modo final; contradecía guía | ramas explícitas de desarrollo/reproducción y guard C03 antes de evaluación; C08 define artefactos | C03/C04 implementación real y Run All |
| PDF excluidos Git y acceso CEDAR de I2 implícito | onboarding y handoff explican entrega autorizada y hashes | acceso efectivo de cada integrante |
| Guía I2 demasiado breve | guía detallada y prompt independiente, configuración de modelos consultada en documentación oficial | menú/cuota real Google AI Pro |
| WIP y revisión podían causar espera; G0 remoto vs permisos externos ambiguos | ejemplos de excepción WIP y liberación parcial, estado explícito | acceso/PR real |
| main.py generado y Flask import en Colab pueden provocar conflicto/entorno innecesario | regeneración tras resolver fragmentos y imports web locales | integración real |
| delivery/ no ignorado | exclusión por defecto | inspección de stage antes de release |
| Handoff freeze incompleto como contrato de artefactos | C08 con archivos, hashes, modo de reproducción, responsabilidades | validación real en C03 |

No se cambia ninguna asignación, dependencia de tarjeta, algoritmo, dataset o política científica central. No se ha implementado producto ni se ha aprobado sustitución de dataset propio. Fuentes Google: https://antigravity.google/docs/models/ , https://antigravity.google/docs/plans/ , https://support.google.com/googleone/answer/14534406?hl=es .
