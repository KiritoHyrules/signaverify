# G4 · Paquete de arranque v2.1 | 12-12-2026

**Estado: especificación y semilla de repositorio, no producto terminado.** Este ZIP no contiene CEDAR, firmas de personas, modelos entrenados, resultados ni credenciales. No se debe afirmar que se ejecutó Colab o que Drive está configurado.

## Arranque humano (I3)
1. Extraer el ZIP en una carpeta de trabajo (no encima de un repositorio ajeno). Abrir esa carpeta con OpenCode. Los tres PDF originales aportados por el usuario están incluidos en `.local/references/` exclusivamente para consulta local. Esta carpeta está excluida de Git; no publicar los PDF.
2. Entregar `PROMPT_BOOTSTRAP.md` al agente. No entregar archivos de firmas a herramientas de IA; el agente puede ejecutar código local sobre rutas autorizadas y reportar conteos, hashes y errores sin exponer imágenes.
3. El agente debe auditar entorno, repositorio, contratos, disponibilidad de CEDAR y condiciones de uso; registrar decisiones y bloqueos. No iniciar las tareas de los compañeros antes de publicar G0 y comprobar acceso.
4. Publicar solo en el repositorio público `KiritoHyrules/signaverify`, con `main` como rama principal y GitHub Issues como única fuente de estado. Auditar árbol e historial antes de publicar. El acceso público de lectura no concede permisos de colaboración. Si no hay acceso remoto autorizado, preparar localmente y declarar `REMOTE BLOCKED`.
5. Ejecutar `python ops/check_seed.py`, `python ops/build_main.py --check`, `python -m unittest discover -s tests -v`. Revisar el informe de G0. Las pruebas de semilla no certifican el motor ni el producto.
6. Cuando G0 esté listo, enviar `docs/ONBOARDING.md` a los compañeros; cada uno abre su clon y usa su agente. Dataset CEDAR por descarga autorizada o copia local permitida, nunca por Git.

## Mapa de lectura
| Archivo | Autoridad |
|---|---|
| `AGENTS.md` | Reglas comunes |
| `PROJECT_SPEC.md` | Alcance, arquitectura, decisiones y requisitos |
| `contracts/COMMON.md`, `contracts/config.json` | Interfaces vinculantes y parámetros propuestos |
| `docs/EXPERIMENTO.md` | Protocolo y controles de fuga |
| `docs/COLAB_CRISP_MLQ.md` | Requisitos del notebook, interpretación, calidad |
| `notebooks/G4_CRISP_MLQ.ipynb` | Semilla didáctica con llamadas previstas; sin resultados |
| `KANBAN.md`, `ops/issues.json` | Semilla de tarjetas; tras importar, estado solo en Issues |
| `docs/OPERACION.md`, `docs/QA_RELEASE.md`, `docs/CONTINUIDAD_AGENTES.md` | Trabajo asíncrono, gates, riesgos y entrega |
| `docs/FUENTES.md`, `docs/TRAZABILIDAD.md` | Evidencia y mapeo al EF |
| `src/`, `ops/build_main.py`, `main.py` | Esqueleto de ensamblado reproducible |
| `docs/ACADEMICO.md` | Paper, slides y defensa |

**Fecha:** inicio sábado 12 de diciembre de 2026; objetivo interno domingo 13 (hora propuesta 18:00 Lima); EF fechado martes 15. No confundir con una hora de entrega oficial. Si el objetivo interno es inviable, escalar al equipo y recortar P2, no inventar cumplimiento.

## Cambio v2
I3 (tú/OpenCode) toma P00 y luego web/Drive/dashboard (B01–B05) y R00. I2 (Antigravity) toma evaluación/Colab y documentos académicos (C/D), I1 Codex conserva motor. Lee docs/CRISP_Q_MATRIX.md y docs/CONTINUIDAD_AGENTES.md. Usar esta versión en lugar de v1; si v1 ya fue publicada, migrar con PR y actualizar Issues existentes, no sobrescribir ni duplicar.

## Revisión v2.1
Usar esta semilla si P00 aún no empezó. Si ya existe el repositorio de destino, aplicar cambios por PR y reconciliar Issues sin duplicarlos. Leer `docs/AUDITORIA_V2_1.md` y `docs/GUIA_ANTIGRAVITY.md`; entregar prompts individuales bajo `prompts/`. No cambian roles ni protocolo estadístico.

## Revisión v2.2 — visión del producto
Usar solo esta versión. Antes de P00 leer `docs/PRODUCT_BLUEPRINT.md` y C09; las cinco pantallas, sus estados, handoffs y aceptación quedan definidos. No se agrega trabajo de desarrollo a P00. Conserva los 19 Issues, roles, CEDAR y protocolo científico de V2.1. No es mock funcional ni producto terminado.
