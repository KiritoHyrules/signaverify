# R00 · Entrega preliminar y demostración sintética

Este procedimiento prueba que el producto se puede instalar y ejecutar sin el checkout. No completa la entrega científica ni inicia R01.

## Ensamblar desde el repositorio

1. Selecciona el commit que se revisará. En el checkout de ese SHA, verifica `python ops/build_main.py --check` y que sus cambios no incorporen material privado.
2. Ejecuta `python ops/build_release.py --source-sha <SHA-completo>`. El comando lee solo los archivos regulares no ejecutables (`100644`) permitidos de ese commit. Ignora las referencias de reemplazo de Git y no toma contenido de la carpeta de trabajo ni sus archivos sin seguimiento. El ZIP aparece en `delivery/signaverify-preliminary-<SHA-corto>.zip` solo después de escribir, sincronizar y cerrar el archivo temporal. El destino debe admitir enlaces duros: si la escritura o la publicación falla, no se crea un ZIP parcial ni se sobrescribe uno existente.
3. Registra el SHA de origen y el SHA-256 del ZIP fuera del ZIP. El `release-manifest.json` interno registra el SHA de origen y el hash de cada archivo de contenido. Orden, fechas y modos del ZIP son fijos; una segunda construcción desde el mismo commit en un directorio aislado debe dar el mismo hash.
4. El ZIP contiene `main.py`, los recursos de las cinco vistas, contratos y configuración, requisitos y restricciones Windows, guías y `demo/metrics.json` sintético. No contiene `src/`, notebook, modelo, datos, catálogos ni capturas. Extrae en un directorio nuevo fuera del checkout.

## Probar la instalación y las cinco vistas

Sigue el arranque de `README.md` desde la extracción. Usa un entorno virtual vacío (sin paquetes del sistema), un destino privado de captura distinto del paquete y una ruta de modelo inexistente. Si se usan distribuciones locales para instalar, coteja su procedencia y el perfil; no copies paquetes desde otro entorno virtual. Para la prueba de la demo no se requiere CEDAR, Drive, internet después de instalar, ni acceso a un LLM.

| Vista | Paso con fixture sintético | Estado que se debe observar |
|---|---|---|
| **Inicio** `/` | Abrir y recorrer la navegación. | La demo no tiene modelo operativo; las cinco vistas son accesibles. |
| **Verificar** `/verify` | Dibujar una figura geométrica con el titular fixture completo; probar también el titular sin referencias. | El fixture completo valida la entrada y no produce decisión real (`503`). El titular incompleto no se puede enviar desde la interfaz; la API rechaza referencias insuficientes (`422`). |
| **Registrar** `/capture` | Usar un alias ficticio y guardar un dibujo autorizando la captura local. | `201 local_only` y aumento del contador de genuinas. No asumir sincronización cloud. |
| **Captura de imitación** `/imitate` | Seleccionar esa referencia; usar un alias ficticio distinto y dibujar otra figura. | Se exige referencia genuina del titular y alias distinto. `201 local_only` no aumenta su contador de genuinas. |
| **Resultados** `/dashboard` | Arrancar con `--results demo`, y después reiniciar con un directorio vacío. | Fixture rotulado no científico, sin ROC inventada; con directorio vacío, estado pendiente sin cifras. Los bundles incompatibles deben ocultar cifras. |

Al terminar, detén el servidor. No copies al ZIP capturas, sidecars, predicciones ni el entorno de prueba. Un modelo real, si se utiliza más adelante, no convierte trazos de Canvas en evidencia científica.

## Checklist para la futura auditoría R01

I1, u otro revisor que no sea autor, registra `PASS`, `FAIL`, `BLOCKED` o `NOT RUN` con plataforma, comandos, SHA y artefactos revisados. Esta lista prepara la auditoría, no la ejecuta:

- **Privacidad:** antes de extraer, contrasta miembros del ZIP con los del manifiesto más el manifiesto mismo. Rechaza duplicados, rutas absolutas o ascendentes y enlaces. Inspecciona el contenido: no se admiten firmas, CEDAR, holdout, catálogos, rutas de acceso privadas, predicciones individuales, secretos ni `.git`, `.local`, `src/`, `.venv` o capturas. No abrir ni copiar datos privados para verificar su exclusión.
- **Integridad:** compara el SHA-256 del ZIP con el valor registrado fuera del ZIP. Por separado, compara el hash de cada fichero extraído con `files_sha256` del manifiesto interno. Verifica el SHA fuente, los bytes exactos de config y la correspondencia de `main.py` con los fragmentos en el checkout de construcción. Replica el ensamblado en un directorio separado y compara el ZIP.
- **Reproducibilidad operativa:** desde una extracción nueva, registra la versión de Python y dependencias instaladas; ejecuta `pip check`, `main.py --help` y el guion local de cinco vistas. Separa arranque y recursos de la verificación funcional; comprueba que el paquete no necesita Git ni `src/`. La CLI `audit` invoca al motor local; comprueba por separado el código de salida, los dos archivos de salida y la ausencia de sobrescritura. Requiere un conjunto autorizado externo al paquete; con un fixture sintético verifica la interfaz, no la integridad de CEDAR.
- **Trazabilidad académica:** documenta la discrepancia entre CEDAR y la recolección propia del EF, el permiso docente y los accesos como verificados o pendientes según evidencia. No compartir nada por defecto. Contrasta notebook, paper, presentación y dashboard con el mismo run aprobado antes de la entrega definitiva.

## Qué bloquea el candidato final

| Dependencia | Insumo y evidencia que se debe incorporar |
|---|---|
| **C03 — freeze y evaluación** | I2 entrega por canal privado el modelo aprobado con checksum, la configuración exacta, `metrics.json`, ambas ROC, el manifiesto de un solo run y la evidencia del freeze. Cotejar SHA analítico y hashes de config/modelo/split y artefactos; recibir el digest del split, no sus filas ni predicciones. Identificar el mismo run en Verificar y Resultados. |
| **C04 — notebook** | Notebook ejecutado y revisado, con outputs autorizados, trazabilidad de fases 4–6 y matriz Q, interpretación y evidencia UX08. Confirmar reproducción del freeze en CPU sin nueva optimización y acceso docente solo si fue comprobado. Distribución privada. |
| **D02 — paper y presentación** | Archivos finales revisados, paper de 9–10 páginas y presentación de ocho apartados; cifras del run aprobado, trazabilidad y desviación respecto del EF explícitas. |

Cuando I2 entregue C03, coteja primero los hashes y el manifiesto. Configura `serve` con el modelo, config y agregados exactos por las rutas autorizadas descritas en `web/README.md`. Repite entonces la paridad con referencias **train** autorizadas y comprueba que Resultados representa el run aprobado. No regeneres resultados, accedas a test ni reentrenes. La versión final debe agregar solo materiales revisados y autorizados, recalcular su manifiesto y pasar a R01 cuando estén también C04 y D02. Este ensamblador no incluye automáticamente ninguno de esos archivos.
