# SignaVerify — semilla

Destino público: `KiritoHyrules/signaverify`, rama `main`. El código es público; CEDAR, capturas, referencias académicas privadas y artefactos de ejecución se gestionan fuera de Git.

Proyecto de Analítica de Datos con Python, FIIS-UNI. Verificación experimental offline de firmas mediante similitud y ML. **Este estado es BOOTSTRAP: no hay resultados ni funciones de producción implementadas.** Consulta `00_LEEME_BOOTSTRAP.md`, `docs/CONTINUIDAD_AGENTES.md` y `docs/COLAB_CRISP_MLQ.md`.

## Desarrollo local
Python 3.12 preferido (semilla probada con Python 3.13 en contenedor, no en sus equipos). Crear venv con `python -m venv .venv`, activar, instalar `python -m pip install -r requirements.txt`, `python -m pip check`. La semilla usa rangos; resolver versiones y fijarlas antes de la entrega. Evitar instalar variantes OpenCV múltiples. `python ops/build_main.py` genera `main.py` desde fragmentos; `python ops/build_main.py --check` verifica paridad. `python ops/check_seed.py`; `python -m unittest discover -s tests -v`.

## Analítica
Abrir `notebooks/G4_CRISP_MLQ.ipynb` en Colab. Es plantilla, falla explícitamente hasta completar implementación. I2 documenta rutas autorizadas, entorno, freeze y Run All. Fases CRISP-ML(Q), objetivos, métricas y fórmulas en `docs/COLAB_CRISP_MLQ.md` y `docs/EXPERIMENTO.md`. CEDAR no se incluye. No ejecutar test antes del freeze. El notebook es principal para resultados, no solo llamada CLI. No almacenar imágenes ni outputs sensibles en Git. Para preparar ZIP autorizado, `python ops/prepare_archive.py <archivo.zip> <directorio_nuevo>`; el script valida rutas y no sobrescribe.

## Producto (comandos previstos, aún no implementados)
`python main.py --help` funciona en semilla. Tras completar tarjetas:
- `python main.py audit --dataset-root <ruta CEDAR> --out <ruta privada>`
- `python main.py serve --capture-root <carpeta autorizada Drive> --model <model.json> --results <run>`

Abrir localhost en el puerto que anuncie el CLI, debug off. No exponer servidor de desarrollo a Internet. La persistencia cloud debe comprobarse por separado.

## Entrega
Se publicará versión reproducible con `main.py` único, README, requirements exacto, config, web assets, notebook ejecutado y resultados permitidos; paper y slides. Datos por medio autorizado. Antes de release actualizar README con pasos realmente verificados, modo de modelado/evaluación, tiempos medidos, limitaciones y acceso docente. No declarar éxito en semilla.

## Revisión v2.1
Ver `docs/AUDITORIA_V2_1.md`, `docs/GUIA_ANTIGRAVITY.md` y `prompts/`. Reproducción final Colab carga bundle congelado, no reajusta; C03 debe implementar y comprobar guard. Los PDF de referencia y datos no están en clone por privacidad: distribuir exclusivamente por vía autorizada. `delivery/` es privado.

## Visión de producto (v2.2)
Antes de implementar leer [Product blueprint](docs/PRODUCT_BLUEPRINT.md), especialmente U01–U05, estados y criterios UX01–UX09. C09 amplía el contrato de demo y presentación. El producto final no está implementado en esta semilla. La aplicación local podrá usar un catálogo privado CEDAR autorizado mediante `--reference-catalog` (opcional, a implementar B04), o capturas consentidas. No confundir demo con benchmark. No se agregan librerías.
