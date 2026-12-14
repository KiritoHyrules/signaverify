# SignaVerify local · verificación y captura experimental

B04 conecta Verificar al motor existente. Usa un modelo calibrado y cinco referencias autorizadas por titular. No entrena, recalibra ni guarda la candidata. Registrar mantiene las capturas consentidas en local; Resultados muestra un solo run agregado o el fixture explícito.

Alcance: [PRODUCT_BLUEPRINT.md](../docs/PRODUCT_BLUEPRINT.md), UX01–UX04, UX06 y UX07, y contratos C04/C05/C08/C09.

## Ejecutar

Con el entorno del proyecto instalado, desde la raíz:

```sh
python ops/build_main.py --check
python main.py --config .local/config-exacto.json serve --capture-root .local/capturas --model .local/modelo-calibrado.json --results .local/resultados --reference-catalog .local/demo/reference_catalog.json
```

Abre `http://127.0.0.1:5000/`. Usa un único escritor por `--capture-root`; no apuntes al dataset. El archivo `<modelo-calibrado.json>.sha256` debe estar junto al modelo. Usa los bytes exactos de la configuración del handoff: un JSON con los mismos valores puede tener otro SHA-256. Reinicia el servidor al reemplazar el modelo o el catálogo.

`--reference-catalog` es opcional. Si se omite, se pueden usar cinco referencias genuinas y distintas de capturas locales consentidas. Si se incluye, verifica con I2 primero la procedencia train y los hashes del paquete por canal privado. La web valida cada archivo seleccionado y muestra alias opacos de demo; no expone las referencias CEDAR por las rutas de imitación. No expongas Flask ni publiques el catálogo, las imágenes o predicciones individuales.

## Comprobar

- **Verificar:** selecciona un titular con cinco referencias y sube un PNG/JPG o dibuja en el lienzo. El resultado muestra B0, M1, el umbral exacto (puede superar 1), la decisión experimental, 12 características y la advertencia de calidad si corresponde. No acredita autenticidad. El modelo de desarrollo se identifica como calibrado en validación y pre-freeze. El titular fixture permite ensayar la entrada, pero no emite una decisión.
- **Registrar:** usa un alias ficticio, confirma el consentimiento para guardar y usar el trazo como referencia, dibuja y guarda. Comprueba el ID, el estado local y el contador de genuinas. El alias se conserva; el lienzo y el consentimiento se limpian tras guardar.
- **Captura de imitación:** ingresa ese mismo titular y un alias de participante distinto. Selecciona una referencia consentida y realiza el ejercicio con un trazo sintético. Solo se ofrecen referencias genuinas del titular y la imitación no aumenta el contador.
- **Resultados:** abre sin bundle para ver el estado pendiente, o usa el ejemplo explícito de abajo.

La API de captura devuelve `201` con `id_firma`, `local_saved: true` y `cloud_status: local_only` tras confirmar el guardado. Verificar devuelve `200` con `status: experimental` solamente tras inferencia válida. Ambas APIs usan `error_code` y `message`: `400` para campos inválidos, `413` para tamaño, `422` para imagen o referencia inválida y `503` si el recurso necesario no está disponible. No hay inferencia de respaldo ni decisión simulada.

### Recuperar tras una interrupción

Detén los escritores antes de reiniciar. Al arrancar, SignaVerify toma los sidecars válidos como registro de compromiso y reconstruye `Proyecto_Firmas/metadata.csv`. Los PNG sin sidecar, los pares inválidos y temporales de captura se separan en `.recovery`, sin reutilizarlos como referencias. Revisa esa carpeta de forma privada; no la subas a Git. La recuperación no confirma Drive.

### Resultados: fixture o bundle confirmado

Para ver el ejemplo artificial, copia `tests/fixtures/metrics_example.json` como `metrics.json` a un directorio privado vacío y pasa ese directorio a `--results`, sin argumento de aprobación:

```sh
python -c "from pathlib import Path; import shutil; dst = Path('.local/b03-fixture'); dst.mkdir(parents=True, exist_ok=True); shutil.copyfile('tests/fixtures/metrics_example.json', dst / 'metrics.json')"
python main.py serve --capture-root .local/b02-captures --model .local/unused-model.json --results .local/b03-fixture
```

Abre `/dashboard`. B0 y M1 muestran los valores del artefacto, sin atribuirlos a CEDAR. El fixture no contiene ROC: se muestra como no disponible. Los porcentajes se redondean solo para la lectura; la fracción exportada queda en el atributo `value` del dato.

Para el cierre con C03, verifica por canal privado que el freeze aprobado por I2 vincule los bytes del modelo, config, split y los snapshots analíticos. No copies `split.csv`, predicciones ni imágenes crudas. Usa el `model.json` entregado sin editar ni recalibrar, con su checksum verificado y la config exacta. Apunta `--results` al run de I2 (modelo, métricas, ambas ROC y manifiesto). Usa `--approved-results-manifest-sha256` solo para el manifiesto confirmado por I2.

Sin esa vinculación, el bundle consistente permanece pendiente. La web no muestra cifras si el modelo operativo declara `frozen: false`, si sus bytes no coinciden con el modelo del run o si los artefactos contradicen el manifiesto, las matrices o la ROC. No agregues el campo `frozen` al modelo entregado: C08 acredita el congelamiento por separado y la opción no sustituye su validación externa. Tras el cambio, repite la paridad motor/web con una muestra autorizada de train. C03 y la revisión externa siguen siendo requisitos de aceptación.

```sh
python -m unittest discover -s tests -p "test_web*.py" -v
```

El smoke de Drive requiere comprobación independiente. Una carpeta en disco no acredita sincronización.
