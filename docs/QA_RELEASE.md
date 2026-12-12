# Calidad, evidencia y release

## Pruebas obligatorias por nivel
| Nivel | Casos mínimos | Evidencia |
|---|---|---|
| Seed G0 | estructura, grafo DAG, config, build reproducible, métricas de fixture | `check_seed`, `build_main --check`, unittest |
| Datos | manifest 55/24/24 esperado vs observado, hashes, duplicados, etiquetas, rutas, corruptos, dimensiones, split disjunto | audit.json, split hash, reporte sin imágenes |
| Visión | array RGB/gris, blanco/negro, aspect ratio/padding, ausencia puntos, dtype, cap, match idéntico y simétrico, scores finitos, imagen inválida | tests con fixtures artificiales, ejemplos autorizados |
| Modelo | 12 features ordenadas, no IDs, train-only fit, convergencia, score JSON equivalente, no evidencia rechazo, umbrales deterministicos | pruebas de paridad, freeze |
| Evaluación | matriz conocida, FAR/FRR correctos, denominator cero, ROC continuo, score threshold borde, 1 fila por consulta | unit tests, recomputar métricas de CSV |
| Web | captura/imitación válida, referencia incorrecta, mismo actor/titular en imitación, sin consent, PNG corrupto, tamaño, traversal, CSV recuperación, modelo ausente, 5 refs, dashboard sin resultados | Flask test client + navegador real, captura demo no identificable |
| Drive | guardar local, esperar sincronía, acceder desde interfaz web/segunda cuenta autorizada, descargar y comparar hash, confirmar docente | log sin correo privado ni imagen; evidencia manual |
| Colab | runtime CPU limpio, fuente/zip hashes, Run All sin error, outputs, texto interpretado, export | notebook final y manifiesto de versiones; no afirmar si no se ejecutó |
| Entrega | extraer ZIP entrega sin src, instalar requirements, main --help, audit (ruta autorizada), serve, ver notebook, coherencia paper/slide | prueba independiente de otro miembro |

## Riesgos y contingencias
- Licencia/redistribución CEDAR no confirmada: revisar términos Kaggle y origen, registrar captura textual/licencia/fecha; no asumir licencia por disponibilidad. Si uso no autorizado, bloquear publicación y solicitar autorización/alternativa docente; no usar copias ilícitas.
- Docente no autoriza sustitución: mantener app funcional, reportar desviación, hacer demo consentida si posible; no contabilizar externas como propias. No recolectar datos ajenos sin permiso.
- ZIP incompleto o etiquetas dudosas: auditar primero y detener modelado si no resuelto; no normalizar discrepancias silenciosamente.
- Colab runtime cambia/dependencias: P00 smoke en CPU; usar rangos semilla, generar lock exacto tras resolver y comprobar ambos entornos; si difieren, documentar lock local/Colab y paridad del modelo. No presentar entorno verificado donde no lo está. No instalar múltiples variantes OpenCV juntas; si Colab trae otra compatible, verificar antes de reemplazar y reiniciar cuando necesario.
- Drive sync falla: no afirmar cloud; una sola cuenta autorizada y carpeta, subida explícita con hash como contingencia, registrar si no automática. No almacenar tokens en repo.
- Matching lento: cache por imagen, limitar descriptores, benchmark train; reducir cap solo antes freeze. No consumir tiempo en red neuronal ni experimentos secundarios.
- Modelo bajo rendimiento: publicar honestamente, discutir causas, no retocar test. No porcentaje de éxito prometido.
- Agente agotado/revisor ausente: handoff y tarjetas pequeñas, revisión flexible, priorizar P0; revisión humana nunca omitida para datos/contrato/holdout.
- `main.py` conflicto: regenerar desde fragmentos en rama actualizada; evitar imports propios, AST y tests. Notebook solo I2 edita. Si recurso web ausente, falla con mensaje claro.

## Freeze y custodia
I2 registra `freeze.json` con SHA config/split/model/code y aprobación real; valores no inventados. Dataset hash de manifest canonical (orden y encoding estable). Model JSON incluye threshold calibrado, no se modifica tras freeze. Antes del test verificar hashes. Si test fue visto, documentar; no reclamar holdout intacto. Notebook final registra rerun reproducible. Guardar predicciones y audit privados fuera Git. Métricas agregadas permitidas en repo solo revisadas. Registrar run_id, commit real, versiones, CPU, duración, timestamp UTC, semilla, incidencias y hash de archivos.

## Checklist release
- [ ] EF trazado: todas las obligaciones marcadas PASS/FAIL/BLOCKED/NOT RUN y desviación CEDAR explícita.
- [ ] `main.py` generado, comentado, ejecución sin src; README, requirements exactos, config y web recursos.
- [ ] Notebook Colab real completo, seis fases + QA, interpretaciones de cifras reales, enlace docente restringido, archivo .ipynb.
- [ ] Modelo JSON verificado, outputs y métricas concordantes con run_manifest, test congelado.
- [ ] Drive accesible docente (si licencia), metadata y demo separados, evidencia de sync; permiso docente de sustitución documentado o no cumplido.
- [ ] Paper 9–10 pp. plantilla LACCEI 2025 obtenida y validada, IEEE; presentación 8 apartados; no inventar plantilla ni resultados.
- [ ] Prueba de entorno limpio independiente, demo sin Internet público, sin secretos ni datos en Git/ZIP.
- [ ] Release candidato con SHA, listado de archivos, hashes y pendientes; tag solo tras aprobación de equipo. No etiquetar final si faltan P0, usar candidato parcial y reportar.

## v2: condiciones adicionales
- Verificar matriz CRISP_Q_MATRIX: tres criterios de éxito y seis propiedades; cada riesgo con método, evidencia, estado y acción, sin inventar PASS.
- Verificar `CONTINUIDAD_AGENTES.md`: cuentas propias, sobreconsumos off, handoff probado y CI local equivalente.
- P00 no exige que estén disponibles las tres cuentas al mismo tiempo; verificar acceso por miembro conforme llegue. No bloquear fixtures por falta de permiso de uso de datos, pero no entrenar con CEDAR hasta verificarlo.

## v2.1 pruebas específicas pendientes de C03/C04
- Run All en modo reproducción no llama fit_model ni choose_threshold; test de mock/spy o equivalente y comparación hashes antes/después. Bundle incorrecto, split desalineado, hash alterado o freeze no aprobado bloquea test. No usar SHA de main actualizado por cambios web para validar snapshot científico: usar snapshot congelado; comprobar paridad separada.
- I2 confirma acceso a CEDAR y PDF por fuente permitida, no asumir que clone los incluye. Revisión de notebook ejecutado antes de compartir, sin outputs privados. `delivery/` excluido por defecto.
- Revisar que se resuelven conflictos de main por regeneración y no por fusión textual. Python analítico importa main sin Flask instalado. Verificar dependencias reales, no solo rangos.

## Aceptación integral de producto v2.2
Ejecutar UX01–UX09 de `docs/PRODUCT_BLUEPRINT.md` y C09 en las tarjetas correspondientes; en R01 repetir guion final desde extracción limpia con artefactos autorizados. Probar navegador 360/1280 px, teclado, contraste y errores; estado sin modelo/referencias/run, caso real y paridad, baja evidencia, threshold>1, null, fixture marcado, persistencia local y confirmación cloud independiente. Documentar PASS/FAIL/BLOCKED/NOT RUN, entorno y evidencia anonimizada. No declarar conformidad WCAG formal. Mantener demo train/capturas fuera de métricas test; no filtrar referencias CEDAR vía imitación.
