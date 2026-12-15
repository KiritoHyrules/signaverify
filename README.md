# SignaVerify

Proyecto de Analítica de Datos con Python, FIIS-UNI. Verificación experimental offline de firmas manuscritas 1:1: compara una candidata con cinco referencias genuinas del titular declarado. La decisión no acredita autenticidad legal. El repositorio público no distribuye CEDAR, capturas ni artefactos privados.

## Arranque del candidato preliminar

Desde el ZIP extraído, con Python 3.12 x86-64 en Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -c constraints-windows-py312.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe main.py serve --capture-root ..\signaverify-capturas-demo --model ..\signaverify-modelo-ausente.json --results demo
```

Usa un directorio de capturas nuevo y privado y una ruta de modelo que no exista para esta demo. Abre `http://127.0.0.1:5000/`. No expongas el servidor de desarrollo ni compartas el directorio entre procesos escritores. `main.py` funciona sin `src/`; requiere los recursos `web/` y la configuración `contracts/config.json` del paquete.

Consulta la [guía de entrega R00](docs/ENTREGA_R00.md) para el guion, la verificación del paquete y los requisitos de aceptación. La demo usa solo fixtures sintéticos. Para el modelo calibrado y los agregados autorizados, sigue la [guía web](web/README.md). La demostración no valida el bundle científico C03 ni confirma sincronización de Drive.

## Desarrollo desde el repositorio

El perfil fijado corresponde a Windows x86-64 con Python 3.12; no es un lock de Colab ni de otros sistemas. Evita instalar variantes múltiples de OpenCV.

```sh
python ops/build_main.py --check
python ops/check_seed.py
python -m unittest discover -s tests -v
```

Si modificas un fragmento, regenera `main.py` con `python ops/build_main.py`; no lo edites a mano. `python main.py --help` y `python main.py serve --help` describen la CLI.

### Auditar un conjunto autorizado

`python main.py audit --dataset-root <carpeta-o-zip-privado> --out <directorio-nuevo>` ejecuta el motor local de inventario sobre datos CEDAR autorizados fuera del paquete. Los datos no viajan en el ZIP. El comando es silencioso en éxito y escribe `images.csv` y `audit.json` solo en el directorio nuevo; nunca sobrescribe uno existente. Código `0` significa integridad `ok`, `1` que completó el informe con hallazgos de calidad y `2` que no pudo validar o publicar el resultado. Este resultado no acredita autenticidad legal ni reemplaza R01. Mantén el informe y el conjunto privados.

## Analítica y entrega científica

El notebook del repositorio (`notebooks/G4_CRISP_MLQ.ipynb`) y su ejecución final corresponden a I2. No ejecutar el test antes del freeze aprobado. La reproducción final usa ese freeze, sin reajustar el modelo ni recalibrar. No guardar imágenes ni outputs sensibles del notebook en Git. CEDAR no se incluye ni se declara recolección propia. Para extraer un ZIP autorizado desde el repositorio, usar `python ops/prepare_archive.py <archivo.zip> <directorio_nuevo>`; comprueba rutas y no sobrescribe.

Antes de la entrega final, consignar metodología de modelado y evaluación, tiempos medidos, limitaciones y estado verificable del permiso y acceso docente. No afirmar permiso ni acceso sin evidencia.

Para contexto de desarrollo, consulta `docs/PRODUCT_BLUEPRINT.md`, `docs/EXPERIMENTO.md` y `docs/COLAB_CRISP_MLQ.md` en el repositorio. El paquete preliminar no incluye notebook ejecutado, resultados científicos, paper ni diapositivas. Los entregables finales se guardan en `delivery/` privado y solo se comparten tras su revisión y autorización.
