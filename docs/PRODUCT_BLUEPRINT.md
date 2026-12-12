# Visión del producto · SignaVerify · v2.2
Estado: especificación de alcance y experiencia (no producto ejecutado). Autoridad: EF, PROJECT_SPEC y contratos C01–C09. Este documento define el destino común, no sustituye el protocolo científico. Prioridad P0 salvo indicación P1. Roles, 19 Issues, dependencias de tarjetas, stack y algoritmos se conservan. I3 es propietario de la UX. I1/I2 entregan los datos y evidencias descritos; no implementan frontend.

## 1. Visión y límites
Producto local de verificación offline 1:1: el operador declara un titular y aporta una imagen candidata; el motor compara con cinco referencias genuinas enroladas y produce decisión experimental, score y evidencia descriptiva. El participante registra trazos experimentales; el investigador/docente consulta desempeño y procedencia. Son perfiles conceptuales de uso, no cuentas/roles de autenticación. No es certificación legal, identificación 1:N, prueba de identidad, detección garantizada de fraude ni validación de firma digital criptográfica. CEDAR es único benchmark; Canvas es flujo funcional independiente, no demuestra generalización de CEDAR a firmas dibujadas en pantalla. Citar CEDAR y declarar desviación de recolección propia y estado de autorización, sin inventar procedencia. No exponer firmas reales sin permiso. El usuario ideal puede completar una verificación sin abrir Colab, y consultar el fundamento del resultado sin depender de un agente de IA.

## 2. Arquitectura de información
Menú persistente, mismos nombres en todas las páginas; móvil con menú compacto accesible. Orden: Inicio, Verificar, Registrar, Captura de imitación, Resultados. Mantener rutas C05; no agregar módulos, servicios, login, panel administrador o historial de verificaciones. Verificar es la acción principal. La navegación no depende de modelo ni Drive. Todas las pantallas comparten cabecera, área de estado y pie con versión de aplicación y aviso de prototipo. Ayuda contextual y sección de metodología en Resultados; no requiere ruta nueva. Español claro; términos técnicos con explicación. La aplicación, Colab y paper referencian el mismo run aprobado.

| Pantalla | Ruta | Objetivo y salida principal |
|---|---|---|
| Inicio | / | Acceder a verificación, captura y resultados; conocer disponibilidad |
| Verificar | /verify | Seleccionar titular, aportar candidata, recibir decisión experimental |
| Registrar | /capture | Guardar una referencia genuina experimental y conocer persistencia |
| Captura de imitación | /imitate | Demostración consentida/abstracta del flujo exigido por EF |
| Resultados | /dashboard | Leer métricas congeladas, gráficos y metodología |

## 3. Pantallas: requisitos, wireframes funcionales y criterios
Las cajas indican jerarquía y contenido, no posiciones exactas ni píxeles. No usar cifras inventadas en la interfaz final. No mostrar capturas reales de CEDAR en mockups. Lo visual (paleta, iconos, espaciado) puede perfeccionarse sin tocar los contratos.

### U01 Inicio — B01
```
[SignaVerify] [Inicio] [Verificar] [Registrar] [Imitación] [Resultados]
[Prototipo experimental · estado del sistema]
Verificación visual de firmas manuscritas
[Comenzar verificación] [Consultar resultados]
[Modelo: disponible/pendiente/incompatible] [Referencias: disponibles/no disponibles]
[Captura: local / sincronización pendiente / verificada]
Cómo funciona: declarar titular → aportar candidata → comparar → interpretar
[Registrar firma] [Captura experimental de imitación]
[Sobre el proyecto y límites]
```
- CTA principal siempre lleva a /verify; si falta modelo, esa vista explica el bloqueo. No fingir servicios en línea ni salud de Drive. Estado de almacenamiento se refiere a última evidencia disponible, nunca a conectividad en tiempo real. No métricas inventadas en Inicio ni cifras del paper base como KPI propio.

### U02 Verificar — B01/B04 (núcleo)
```
Verificar una firma | [modo: CEDAR autorizado / Capturas experimentales]
1. Titular declarado: [selector]    Referencias: 5 requeridas
2. Firma candidata: [Subir PNG/JPG] [Dibujar en Canvas]
   [vista previa candidata] [Limpiar / Cambiar]
3. [Verificar firma]   estado: listo / procesando / error
Resultado (solo después de una inferencia real)
[Compatible / No compatible con las referencias] [advertencia experimental]
[Score modelo] [Umbral fijo] [Similitud base] [5 referencias utilizadas]
[Detalle SIFT / ORB / BRISK: similitud, cobertura, evidencia, distancia]
[Advertencia de calidad, si existe] [run/modelo] [Nueva verificación]
```
- Selector poblado desde catálogo autorizado, separado por origen. No hay búsqueda 1:N. Mostrar alias opaco de titular CEDAR, no datos de estudiantes. Verificación CEDAR usa referencias genuinas registradas en catálogo; capturas experimentales usan solo referencias genuinas consentidas. El usuario no elige cuál de las cinco produce mejor score. Si hay menos de cinco, botón bloqueado + explicación y enlace a Registrar solo en modo capturas. El backend comprueba de nuevo. No mostrar candidatos/etiquetas reales del holdout al operador como datos de ejemplo; demo CEDAR usa train o ejemplo externo autorizado al experimento; el catálogo no modifica el split ni modelado. Si CEDAR no puede compartirse, mostrar modo no disponible y usar trazos experimentales autorizados o fixtures explícitos.
- Aportar una imagen por vez; PNG/JPG para verificación, Canvas exporta PNG; validar límites de config (4 MiB de archivo, 4 millones de píxeles, solicitud con margen multipart acotado). Previsualizar, limpiar/cambiar, preservar datos válidos al corregir, no guardar candidatas automáticamente. Enviar solo a servidor local; no a APIs de IA. Canvas con pointer events, touch, limpieza y alternativa de carga para verificar; no afirmar que dibujar se puede hacer por teclado. No bloquear scroll fuera del lienzo. No solicitar código/nombre para una comparación CEDAR.
- Etiquetas: decision=1 → «Compatible con las referencias»; 0 → «No compatible con las referencias». Ambas son decisiones del modelo, no certificaciones. Score del modelo y similitud base se distinguen; mostrar números en escala 0–1 y umbral exacto, no «% de autenticidad». Cualquier redondeo debe preservar interpretación de score >= threshold; si redondeados parecen iguales, aumentar precisión/mostrar valores originales. Si threshold >1, explicar rechazo de todas las consultas en ese punto de operación; no recortar a 1. No barra de umbral manipulable. Detalle por descriptor: cuatro componentes agregados de C03, available es fracción de cinco referencias con descriptor disponible; no mostrar como confianza. No usar 12 variables como 12 firmas. En baja evidencia válida, score 0 y rechazo con advertencia; en imagen inválida o referencias insuficientes, error sin resultado. No convertir un fallo técnico en falso/rechazado biométrico. Eliminar resultados anteriores al cambiar titular/candidata o al iniciar otro envío. Nunca conservar resultado de petición obsoleta.
- Estado procesando visible, botón no duplica envío, respuesta nueva o error recuperable. No animar porcentajes falsos. Si el servidor responde 503, no hacer inferencia artificial. Modo fixture: claramente identificado en todas las vistas, no emitir decisión de autenticidad real. No guardar historial de consultas (fuera de alcance).

### U03 Registrar — B01/B02
```
Registrar una firma experimental
[Identificador] [Nombre, solo si autorizado] [Consentimiento]
[Canvas de firma] [Limpiar]
[Referencias guardadas: n / 5 para habilitar demo]
[Guardar firma]
Resultado: [Guardada localmente] [Estado de sincronización] [ID]
[Registrar otra] [Ir a Verificar]
```
- Flujo genuino: actor=titular; datos y consentimiento requeridos según C05. Contador solo de referencias genuinas válidas persistidas del titular; cinco es umbral de enrolamiento para demo, no cuota académica 30. Guardar muestra PNG y sidecar; confirmación 201 solamente tras commit local. Mantener identidad si registra otra, limpiar Canvas tras éxito. No sobrescribir imagen anterior. Error conserva trazo si posible; evitar doble submit. Identificadores y nombres no se muestran públicamente, no van a Git.

### U04 Captura de imitación — B02
```
Captura experimental consentida
[Identificador del titular] [Identificador del participante] [Consentimiento]
[Referencia autorizada elegida] | [Canvas para ejercicio consentido]
[Limpiar] [Guardar muestra]
[ID] [Estado local/cloud]
```
- Solo demostraciones académicas consentidas o trazos abstractos; no habilitar exploración de firmas de terceros CEDAR. Referencia genuina del titular, actor distinto, referencia_id obligatorio. Validación del servidor aun si el cliente lo impide. Guardar como Falsa en árbol demo y no alimentar automáticamente modelo, benchmark ni dashboard científico. No exportar colecciones de referencias ajenas ni facilitar imitación no consentida.

### U05 Resultados — B03/B04, datos I2
```
Resultados del experimento | [CEDAR] [Partición test] [Run ID / versión]
[Modelo evaluado: Regresión logística] [Línea base de similitud]
[Accuracy] [Precision] [Recall] [F1]
[FAR: errores/imitaciones] [FRR: errores/genuinas]
[Matriz de confusión con etiquetas] [ROC + AUC + leyenda]
[Tabla comparativa B0 vs M1, n y umbrales]
[Interpretación, limitaciones y procedencia] [Colab si autorizado]
```
- Consumir un solo run C04/C08; `metrics.json`, `roc_baseline.csv`, `roc_model.csv`, `run_manifest.json`; figuras agregadas aprobadas opcionales, no filas privadas. No recalcular métricas en JS ni entrenar desde dashboard. Mostrar porcentajes para métricas con denominadores y n; FAR=FP/(FP+TN), FRR=FN/(FN+TP); null «No definida», jamás 0. Etiquetas matriz filas reales [Falsa,Genuina], columnas predichas [Falsa,Genuina]. ROC ejes FPR/TPR, ambas curvas si válidas, AUC no sustituye ninguna métrica EF. Usar SVG/HTML/CSS sin librería nueva o figuras ya producidas; datos numéricos accesibles en tabla. Comparar B0 y M1 sin declarar ganador por test; modelo operativo es el congelado. Sin selector de threshold o reentrenamiento. No confundir score de una consulta con accuracy de un experimento. No sumar capturas demo al n del test. Si run incompleto/incompatible, mostrar diagnóstico y no mezclar cifras de ejecuciones. Fixture explícito con rótulo permanente «Datos de prueba, no resultados científicos». Si no hay run, estado pendiente, no KPIs 0. La explicación de metodología referencia CRISP-ML(Q), split por titular, cinco referencias, umbral validado y limitaciones; no duplicar todo Colab. Enlace Colab solo si real, autorizado y comprobado; si falta, mostrar no disponible. P1 opcional: gráfico distribución de scores, calidad o análisis por titular solo agregado y permitido, si I2 ya lo exportó.

## 4. Estados transversales
| Estado | Qué mostrar | Qué NO hacer |
|---|---|---|
| Sin modelo / hash incompatible | Verificación no disponible, acción volver a Inicio/Resultados; 503 | fallback ficticio |
| Sin 5 referencias | n/5 y explicación; 422 | usar menos o buscar otras identidades |
| Imagen inválida / vacía | error junto al campo y resumen; 400/413/422 según C05 | inferir o limpiar silenciosamente |
| Procesando | estado textual y bloquear doble envío | progreso inventado |
| Rechazo con evidencia ausente | score 0, rechazo, advertencia | certificar falsificación |
| Guardada local | ID y estado real cloud | decir «en Drive» sin verificación |
| Sin resultados / run incompatible | pendiente o inválido | inventar métricas / mezclar runs |
| Error interno | mensaje útil, recuperar/reintentar, sin stack trace | mostrar rutas privadas o tokens |

## 5. Lenguaje visual y calidad UX
Referencias: WCAG 2.2 AA como objetivo de criterios seleccionados, Nielsen usability heuristics, GOV.UK Design System (validación/errores), OWASP File Upload Cheat Sheet. No se reclama certificación WCAG, ISO, NIST ni auditoría formal. Producto sobrio de escritorio primero, responsive a 360 px; navegación y formularios semánticos, labels visibles, encabezados jerárquicos, foco visible y no oculto, teclado para navegación/inputs/botones, contraste de texto normal ≥4.5:1 y controles/foco relevantes ≥3:1, objetivos táctiles preferidos 44px (mínimo WCAG 2.5.8 de 24px salvo excepciones), no depender solo de color; estados `aria-live`/role=status, alertas asociadas al campo y resumen. Alternativa de archivo en verificación; Canvas es entrada gráfica por naturaleza, no prometer accesibilidad completa de dibujo. Zoom/reflow sin recorte salvo tabla con scroll local; sin fuentes/CDN ni assets obligatorios externos. Iconos opcionales, texto siempre. Paleta orientativa neutra clara, azul tinta, acento verde/ámbar/rojo solo estados; no es requisito de marca. No dark mode, animaciones complejas o framework nuevo P0. Pruebas manuales navegador escritorio/móvil 360 y 1280, teclado, estados, errores y no scroll global. Medir latencia real en equipo demo; no prometer SLA.

## 6. Handoffs y responsabilidad
| Proveedor | Entrega | Consumidor / pantalla |
|---|---|---|
| I1 A01/A03 | inventario y 12 características agregadas | I2 Colab; I3 no recibe manifest privado por defecto |
| I1 A04 | verify_claim, scores, quality_warning, modelo sin threshold, muestra de paridad autorizada | I2 calibra; I3 U02 consume API congelada |
| I2 C01 → I1 | split aprobado; I1 recibe solo las particiones autorizadas para desarrollar | A03/A04 |
| I2 C03 → I3 | modelo calibrado, config exacta, métricas, ROC y manifest con hashes C09; aprobación opcional de catálogo demo train, sin split ni test crudo | U02/U05 |
| I3 B02/B05 | prueba captura y estado real local/Drive | I2 fases 5–6 y paper |
| I3 B04 | prueba paridad web/motor + evidencia UX sin datos sensibles | I2 fases 5–6; R01 |
No cambiar modelo por una cifra visual. No agregar endpoints para métricas si Flask puede renderizar server-side. C09 concreta entrada/salida compatible. El catálogo demo es un archivo privado simple, no una BD, no un nuevo dataset ni requisito de entrenamiento. R00 incorpora recursos HTML/CSS/JS y README; datos autorizados por separado.

## 7. Escenarios de aceptación del producto (no pruebas ya ejecutadas)
| ID | Caso observable | Tarjeta |
|---|---|---|
| UX01 | Navegación persistente y todas las rutas; Inicio explica estado pendiente y CTA | B01 |
| UX02 | Operador carga PNG/JPG o dibuja, cambia candidato, ve error y puede reintentar; no decisiones ficticias | B01/B04 |
| UX03 | Captura genuina consentida persiste con ID; contador de cinco, limpiar tras éxito, sin confirmar cloud ficticio | B02/B05 |
| UX04 | Captura imitación consentida, actor distinto, ref válida, fuera de benchmark | B02 |
| UX05 | Modelo congelado + catálogo autorizado; consulta devuelve mismos scores/decisión que verify_claim, detalle C03, umbral sin recorte; refs insuficientes 422; sin modelo 503 | A04/B04 |
| UX06 | Dashboard exacto al run, seis métricas numéricas + matriz + ROC, B0/M1, null no es cero, fixture visible, run incompatible no se muestra | B03/B04 |
| UX07 | Teclado, foco, contraste, 360/1280 px, recuperación de errores; no filtrar datos en capturas/logs | B01/B04 |
| UX08 | Colab y web apuntan al mismo run; evidencia fase 5/6, límites y fuente; no entrenamiento desde UI | C04/D02/R01 |
| UX09 | Release desde extracción limpia, CLI serve, recursos, sin conexión a LLM, no datos en repo, demo local reproducible con artefactos autorizados | R00/R01 |

## 8. Guion de demostración final (aprox. 3–5 minutos, propuesta)
Inicio → Verificar con titular CEDAR autorizado y candidata de ejemplo (no holdout; o muestra consentida, etiquetar origen) → mostrar score, threshold, decisión y detalle SIFT/ORB/BRISK → registrar trazo experimental y confirmar local/Drive solo con evidencia → Resultados, B0/M1, FAR/FRR, matriz/ROC y run → abrir notebook con fases y evidencia de ese run. Si un artefacto no está autorizado/disponible, declarar bloqueo y no sustituirlo por resultado falso. Preparar copia local y comandos antes de exponer; no depender de internet salvo acceso a Colab/Drive.

## 9. Fuera de alcance
Login/roles reales, despliegue público, comparación 1:N, historial de verificaciones, APIs facturadas, autenticidad legal, feedback de cómo eludir el verificador, generación de firmas, exportación masiva, gestor de modelos, entrenamiento web, cambio de threshold por usuario, datos adicionales, microservicios, UI de administración, dashboards en tiempo real, app móvil nativa. Cambios P1 de apariencia solo después de P0 y sin romper contratos. Referencias de diseño guían la interfaz, no constituyen certificaciones ni requisitos legales.
