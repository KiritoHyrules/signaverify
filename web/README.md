# SignaVerify local · captura experimental

B02 guarda capturas experimentales consentidas en un directorio privado. Verificar y Resultados siguen en modo fixture: no leen CEDAR, no ejecutan inferencia ni muestran métricas científicas.

Alcance: [PRODUCT_BLUEPRINT.md](../docs/PRODUCT_BLUEPRINT.md), UX01–UX04 y UX07, y contratos C05/C09.

## Ejecutar

Con el entorno del proyecto instalado, desde la raíz:

```sh
python ops/build_main.py --check
python main.py serve --capture-root .local/b02-captures --model .local/b02-model.json --results .local/b02-results
```

Abre `http://127.0.0.1:5000/`. Usa un único proceso de Flask por `--capture-root`; no apuntes al dataset ni compartas el directorio entre servidores. Los argumentos de modelo y resultados siguen reservados y no se leen en B02. No expongas Flask ni uses nombres, códigos o firmas reales en la demo.

## Comprobar

- **Verificar:** titular de prueba completo → subir PNG/JPG o dibujar → validar. Una imagen válida muestra que el modelo está pendiente; la imagen incorrecta se puede sustituir. Con el titular vacío, se informa que faltan referencias.
- **Registrar:** usa un alias ficticio, confirma el consentimiento para guardar y usar el trazo como referencia, dibuja y guarda. Comprueba el ID, el estado local y el contador de genuinas. El alias se conserva; el lienzo y el consentimiento se limpian tras guardar.
- **Captura de imitación:** ingresa ese mismo titular y un alias de participante distinto. Selecciona una referencia consentida y realiza el ejercicio con un trazo sintético. Solo se ofrecen referencias genuinas del titular y la imitación no aumenta el contador.
- **Resultados:** estado pendiente, sin cifras.

La API de captura devuelve `201` con `id_firma`, `local_saved: true` y `cloud_status: local_only` únicamente tras escribir el PNG recodificado, el índice y el sidecar. Los errores son `error_code` y `message`: `400` para campos inválidos, `413` para tamaño, `422` para imagen o referencia no válida y `503` si no se puede confirmar el almacenamiento. En Verificar, el `503` de modelo pendiente sigue siendo intencional.

### Recuperar tras una interrupción

Detén los escritores antes de reiniciar. Al arrancar, SignaVerify toma los sidecars válidos como registro de compromiso y reconstruye `Proyecto_Firmas/metadata.csv`. Los PNG sin sidecar, los pares inválidos y temporales de captura se separan en `.recovery`, sin reutilizarlos como referencias. Revisa esa carpeta de forma privada; no la subas a Git. La recuperación no confirma Drive.

```sh
python -m unittest discover -s tests -p "test_web*.py" -v
```

El smoke de Drive requiere comprobación independiente. Una carpeta en disco no acredita sincronización.
