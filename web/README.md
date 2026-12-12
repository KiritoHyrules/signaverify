# SignaVerify local · fixture B01

B01 permite recorrer las cinco vistas y validar trazos sintéticos. No guarda imágenes, no lee CEDAR, no ejecuta inferencia y no muestra métricas científicas.

Alcance: [PRODUCT_BLUEPRINT.md](../docs/PRODUCT_BLUEPRINT.md), UX01/UX02/UX07, y contratos C05/C09.

## Ejecutar

Con el entorno del proyecto instalado, desde la raíz:

```sh
python ops/build_main.py --check
python main.py serve --capture-root .local/b01-captures --model .local/b01-model.json --results .local/b01-results
```

Abre `http://127.0.0.1:5000/`. Las tres rutas son argumentos reservados del contrato: no deben existir y el fixture no las lee ni crea. No expongas el servidor ni uses nombres, códigos o firmas reales.

## Comprobar

- **Verificar:** titular de prueba completo → subir PNG/JPG o dibujar → validar. Una imagen válida muestra que el modelo está pendiente; la imagen incorrecta se puede sustituir. Con el titular vacío, se informa que faltan referencias.
- **Registrar:** usa un alias ficticio, confirma el consentimiento y dibuja. La entrada válida informa que el guardado no está habilitado. No hay confirmación local ni de Drive.
- **Imitación y Resultados:** estados pendientes; no se exponen referencias ni se presentan cifras.

Los POST devuelven `error_code` y `message`: `400` para campos inválidos, `413` para tamaño, `422` para imagen no válida o referencias insuficientes y `503` para modelo o guardado no disponibles. `503` tras validar es intencional: no hay decisión `200` ni guardado `201` ficticios.

```sh
python -m unittest discover -s tests -p test_web_fixture.py -v
```

El smoke de Drive requiere comprobación independiente. Una carpeta en disco no acredita sincronización.
