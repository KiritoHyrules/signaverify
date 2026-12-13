# SignaVerify local · captura experimental

B02 guarda capturas experimentales consentidas en un directorio privado. B03 muestra resultados agregados de un solo run o del fixture explícito. Verificar sigue en modo fixture y no ejecuta inferencia. La web no lee imágenes CEDAR ni filas individuales.

Alcance: [PRODUCT_BLUEPRINT.md](../docs/PRODUCT_BLUEPRINT.md), UX01–UX04, UX06 y UX07, y contratos C04/C05/C08/C09.

## Ejecutar

Con el entorno del proyecto instalado, desde la raíz:

```sh
python ops/build_main.py --check
python main.py serve --capture-root .local/b02-captures --model .local/b02-model.json --results .local/b02-results
```

Abre `http://127.0.0.1:5000/`. Usa un único proceso de Flask por `--capture-root`; no apuntes al dataset ni compartas el directorio entre servidores. `--model` sigue reservado para Verificar. `--results` selecciona los artefactos agregados para Resultados. No expongas Flask ni uses nombres, códigos o firmas reales en la demo.

## Comprobar

- **Verificar:** titular de prueba completo → subir PNG/JPG o dibujar → validar. Una imagen válida muestra que el modelo está pendiente; la imagen incorrecta se puede sustituir. Con el titular vacío, se informa que faltan referencias.
- **Registrar:** usa un alias ficticio, confirma el consentimiento para guardar y usar el trazo como referencia, dibuja y guarda. Comprueba el ID, el estado local y el contador de genuinas. El alias se conserva; el lienzo y el consentimiento se limpian tras guardar.
- **Captura de imitación:** ingresa ese mismo titular y un alias de participante distinto. Selecciona una referencia consentida y realiza el ejercicio con un trazo sintético. Solo se ofrecen referencias genuinas del titular y la imitación no aumenta el contador.
- **Resultados:** abre sin bundle para ver el estado pendiente, o usa el ejemplo explícito de abajo.

La API de captura devuelve `201` con `id_firma`, `local_saved: true` y `cloud_status: local_only` únicamente tras escribir el PNG recodificado, el índice y el sidecar. Los errores son `error_code` y `message`: `400` para campos inválidos, `413` para tamaño, `422` para imagen o referencia no válida y `503` si no se puede confirmar el almacenamiento. En Verificar, el `503` de modelo pendiente sigue siendo intencional.

### Recuperar tras una interrupción

Detén los escritores antes de reiniciar. Al arrancar, SignaVerify toma los sidecars válidos como registro de compromiso y reconstruye `Proyecto_Firmas/metadata.csv`. Los PNG sin sidecar, los pares inválidos y temporales de captura se separan en `.recovery`, sin reutilizarlos como referencias. Revisa esa carpeta de forma privada; no la subas a Git. La recuperación no confirma Drive.

### Resultados: fixture o bundle confirmado

Para ver el ejemplo artificial, copia `tests/fixtures/metrics_example.json` como `metrics.json` a un directorio privado vacío y pasa ese directorio a `--results`, sin argumento de aprobación:

```sh
python -c "from pathlib import Path; import shutil; dst = Path('.local/b03-fixture'); dst.mkdir(parents=True, exist_ok=True); shutil.copyfile('tests/fixtures/metrics_example.json', dst / 'metrics.json')"
python main.py serve --capture-root .local/b02-captures --model .local/unused-model.json --results .local/b03-fixture
```

Abre `/dashboard`. B0 y M1 muestran los valores del artefacto, sin atribuirlos a CEDAR. El fixture no contiene ROC: se muestra como no disponible. Los porcentajes se redondean solo para la lectura; la fracción exportada queda en el atributo `value` del dato.

Para un run científico, `--results` debe apuntar al directorio entregado por I2 con `metrics.json`, `run_manifest.json`, `model.json`, `roc_baseline.csv` y `roc_model.csv`. Usa `--approved-results-manifest-sha256` únicamente con el SHA-256 del manifiesto del run que I2 confirmó en el Issue. Sin esa vinculación, un bundle consistente permanece pendiente; con artefactos incompatibles no se muestran cifras. No copies `split.csv`, predicciones ni imágenes crudas. La opción no otorga aprobación científica por sí misma ni prueba paridad con el modelo operativo o el freeze; esa integración corresponde a B04.

```sh
python -m unittest discover -s tests -p "test_web*.py" -v
```

El smoke de Drive requiere comprobación independiente. Una carpeta en disco no acredita sincronización.
