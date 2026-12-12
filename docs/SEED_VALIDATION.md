# Validación real v2 — 12-12-2026
Semilla de desarrollo, no aplicación terminada. Pruebas realizadas en contenedor, no cuentas/equipos de los estudiantes.

| Prueba | Estado | Evidencia |
|---|---|---|
| `python ops/check_seed.py --bootstrap` | PASS | 19 tarjetas; propietario correcto, grafo inicio+cierre acíclico, notebook seis fases y sintaxis, sin outputs |
| `python ops/build_main.py --check` | PASS | ensamblado reproducible |
| `python -m unittest discover -s tests -v` | PASS | 7/7 tests de semilla, incl. CLI, build, fixtures y extracción ZIP segura |
| `python ops/import_issues.py --repo OWNER/REPO` | PASS (dry-run) | 19 tarjetas, sin cambios remotos |
| `nbformat.validate` | PASS | notebook plantilla válido |
| `python ops/smoke_env.py --analytics-only` | PASS | CPU Python 3.13.5, NumPy 2.3.5, Pandas 2.2.3, scikit-learn 1.8.0, Matplotlib 3.10.8, OpenCV 4.13.0; formas de prueba SIFT 17/ORB 114/BRISK 77, LR y figura |
| `python ops/smoke_env.py` | BLOCKED | ModuleNotFoundError: flask; requiere venv real |
| Dependencias resueltas y entorno limpio | NOT RUN | rangos candidatos, comprobar en P00 |
| CEDAR, entrenamiento, holdout y Colab real | NOT RUN | faltan copia autorizada, implementación, ejecución y freeze |
| Drive, GitHub remoto, cuotas individuales y permiso docente | NOT RUN | requieren cuentas y autorización humana |

Las métricas de fixture no son resultados. El notebook no se ejecutó de principio a fin; contiene stubs intencionales. Las fuentes de cuotas fueron consultadas, pero no acreditan acceso de las cuentas. Pruebas seed no garantizan código futuro. La validación de propiedad de tarjetas y DAG no garantiza disponibilidad humana. Revisar P00 y conservar evidencia.

## SHA256 PDFs locales (no Git)
- 2003.05155v2.pdf: `4563fd74c0fffb51a0cb0191bf9503fbc45729af908fe506979acaa6fc609d0b`
- 2401.09467v1.pdf: `528ee7f6c16150e48fab536c43338852f87c8ae4096019b7d3aff283726fe544`
- EF (1).pdf: `a3f7318483d0cedb6c0646d89d5b71b52cc76f0df2704e18f39248b894c89024`

## Revalidación v2.1 — 12-12-2026
- ZIP V2 de entrada: 48 entradas, sin errores CRC; 47 hashes del manifiesto coincidentes. Se volvió a ejecutar la suite original: 7/7 PASS.
- V2.1: `python ops/check_seed.py --bootstrap` PASS (19 tarjetas, DAG acíclico, propietarios, estructura y sin outputs); `python ops/build_main.py --check` PASS; `python -m unittest discover -s tests -v` 9/9 PASS. Los dos nuevos tests verifican de manera estática que fit/calibración estén en rama de desarrollo, y coherencia textual de tarjetas/guías. No acreditan ejecución real de Colab ni freeze.
- DRY RUN PASS histórico del importador de Issues de la semilla, sin acciones remotas.
- `nbformat.validate` PASS.
- `python ops/smoke_env.py --analytics-only` PASS: Python 3.13.5, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, Matplotlib 3.10.8, OpenCV 4.13.0. SIFT 17, ORB 114 y BRISK 77 puntos en fixture geométrico; NO resultados de CEDAR.
- `python ops/smoke_env.py` BLOCKED: ModuleNotFoundError: flask. Instalación limpia, runtime Colab, CEDAR, Drive, GitHub y cuentas no comprobados. Las versiones observadas no son lock certificado. Mantener tareas reales pendientes.
- El guard de C03 permanece deliberadamente incompleto; no habilitar modo final sin implementar y validar la comprobación de artefactos.

## Revalidación V2.2 — visión de producto
- Entrada V2.1: 53 entradas, CRC correcto, 52 hashes coincidentes. Se mantiene sin cambios el notebook, motor, configuración científica, requisitos Python, 19 propietarios, prioridades y aristas de dependencias.
- `python ops/check_seed.py --bootstrap`: PASS. `python ops/build_main.py --check`: PASS. `python -m unittest discover -s tests -v`: 11/11 PASS históricos. Pruebas estáticas del blueprint, rutas y cobertura de UX01–UX09 en tarjetas. El dry-run histórico no acreditó cambios remotos.
- No se ejecutó ningún test de interfaz real; las vistas siguen pendientes. C09 especifica opción de catálogo y respuesta; su implementación y paridad pertenecen a A04/B04. No se certifica WCAG ni seguridad ni usabilidad. CEDAR, Colab, Drive, Flask en entorno limpio y acceso remoto siguen sin comprobarse aquí.
