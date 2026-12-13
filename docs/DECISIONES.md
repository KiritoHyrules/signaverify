# Registro de decisiones y comprobaciones

Estado inicial: todas las comprobaciones operativas NOT RUN. Decisiones D01–D08 de PROJECT_SPEC son propuestas de arranque. Las decisiones metodológicas (cap, tamaño, split, umbrales) deben congelarse antes de test. No editar este registro para aparentar autorización.

| ID | Punto pendiente | Responsable | Evidencia requerida | Estado |
|---|---|---|---|---|
| V01 | Licencia de copia CEDAR y permiso de almacenamiento/redistribución | I1 + I3 | términos textuales, fecha, fuente | NOT RUN |
| V02 | Sustitución de dataset propio y 24 vs 30 genuinas | I3 humano | respuesta docente o declaración pendiente | NOT RUN |
| V03 | Entorno local y Colab CPU/compatibilidad | I2 + I1 + I3 | versiones, pip check, smoke | NOT RUN |
| V04 | Drive sincronizado y acceso docente | I3 humano | prueba real y hash | NOT RUN |
| V05 | Repositorio público y permisos de colaboración separados | I3 humano | URL/SHA, lectura y permisos de compañeros | NOT RUN |
| V06 | Plantilla LACCEI 2025 y condiciones de entrega | I2 humano | plantilla oficial, confirmación | NOT RUN |

## Plantilla de cambio
`DEC-nnn | fecha | propuesta | evidencia | alternativas | impacto en contratos/tarjetas/notebook | aprobación afectados | SHA | prueba | estado`. Nunca incluir secretos ni imágenes identificables. Los cambios post-freeze que afecten evaluación invalidan la pretensión de test intacto; seguir EXPERIMENTO.md.

## Decisiones v2 previas a G0
- I3 cambia a web/Drive/dashboard y empaquetado, conserva P00; I2 asume evaluación/Colab/paper y custodia científica. I1 motor. Asignación propuesta a partir de petición explícita de I3; validar aceptación de compañeros al onboarding.
- R00 separa empaquetado de notebook; inicio/cierre diferenciados para A03/C02/B04/C04/D02.
- CRISP-ML(Q) matriz Q, criterios tres niveles, seis propiedades.
- Cero sobreconsumos: verificar cuentas/quotas locales; no esperar a que se agoten. V07 = cuotas, overages, recuperación; cada persona reporta estado, NOT RUN hasta comprobación.

## v2.1 (antes de G0)
Se conserva la decisión de roles y 19 tarjetas. Se añade C08 (bundle y modo de reproducción), guías por agente, modelo I2 recomendado y fallback, transferencia privada de referencias, release sin bloquear por permisos externos, excepción WIP y exclusión delivery/. No implica aprobación externa ni resultados.

## v2.2 · Visión de producto
D09: cinco pantallas existentes como flujo unificado, Verificar principal, dashboard read-only del run aprobado, estado explícito; contrato C09 concreta salida de motor y catálogo demo autorizado privado. No cambia modelo/split/roles/DAG. Motivo: evitar diseño por ensamblaje tardío. Aprobación operativa P00 y pruebas B01–R01 pendientes. No introducir nuevos módulos de autenticación, almacenamiento o historial.

## B05 · Aplicación de D02 a la demostración

Si Drive Desktop no está disponible, se mantiene el guardado local y se aplica la contingencia prevista: subida manual de una instantánea sintética por una cuenta autorizada, comprobación web y comparación de hashes tras una descarga independiente. No se introduce una API ni se cambia C05/C09. V04 requiere evidencia separada de existencia remota, integridad y acceso docente; el estado operativo se registra únicamente en [B05 #10](https://github.com/KiritoHyrules/signaverify/issues/10).

La contingencia se comprobó para la muestra sintética: la persona operadora confirmó la subida y la descarga desde Drive web; la copia descargada coincidió en estructura y en los cinco SHA-256. La persona operadora confirmó además que un integrante del equipo autorizado abrió los archivos desde su propia cuenta en la carpeta restringida. La evidencia acredita la transferencia manual y el acceso de esa segunda cuenta, no sincronización automática ni acceso docente.
