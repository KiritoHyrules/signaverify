# Matriz de trazabilidad EF → evidencia

Fuente: EF original 7 páginas, fecha 15-12-2026. Estado inicial de todas las implementaciones: NOT RUN. Distinguir requisitos escritos y nueva instrucción reportada por I3.

| ID | Fuente | Requisito | Tarjetas | Evidencia de aceptación |
|---|---|---|---|---|
| R01 | EF pp1,7 | Captura genuina, código/nombre, Canvas | B01/B02 | navegador, POST validado, imagen+metadata |
| R02 | EF pp1–2,5 | Dataset propio, 30 G/10 F por estudiante | P00/B02 | **desviación CEDAR**; autorización docente o no cumplimiento; no fabricar capturas |
| R03 | EF pp2,7 | Imitación, referencia visible, titular/imitador | B02 | demo consentida, reference_id, actor≠owner |
| R04 | EF p2 | Drive compartido, estructura titular Genuine/Forged, metadata.csv, PNG/JPG, acceso docente | B02/B05 | hash remoto, acceso real, licencia comprobada; CEDAR separado |
| R05 | EF p3 | Grupo 4: similitud por distancia y características | A02/A03 | funciones y scores interpretables |
| R06 | EF p3 | columnas analíticas y etiqueta 0/1 | A01/A03 | manifest, tabla enriquecida; faltantes CEDAR explícitos |
| R07 | EF pp3–4 | grises, ruido, umbral, resize, SIFT, ORB, BRISK, tabular | A02/A03 | código + notebook + pruebas |
| R08 | EF pp1,4–5 | ML y arquitectura analítica | A04/B04 | modelo entrenado, baseline y app |
| R09 | EF p4 | accuracy, precision, recall, F1, confusión, ROC, FAR, FRR | C01/C03 | notebook y CSV/JSON derivados de predicciones |
| R10 | EF p5 | dashboard analítico | B03/B04 | dashboard con run real, valores iguales a notebook |
| R11 | EF pp5–6 | paper 9–10 páginas, IEEE, LACCEI 2025, IMRyD | D01/D02 | archivo final y revisión de referencias |
| R12 | EF p6 | presentación de 8 apartados | D01/D02 | slides y ensayo |
| R13 | EF pp6–7 | `main.py` único comentado, README, requirements | P00/C04 | paquete autónomo y entorno limpio |
| R14 | EF p7 | CRISP-ML(Q) cuando amerite | C02/C03/C04 | seis fases, criterios de calidad, riesgos, interpretación |
| R15 | indicación adicional verbal reportada 12-12 | notebook Colab con resultados e interpretación exhaustiva | C02/C03/C04 | Run All CPU limpio y link docente + ipynb |

Si la fuente no especifica algo (algoritmo exacto, framework web, número de referencias, split, versiones), es decisión propuesta en PROJECT_SPEC/EXPERIMENTO/config. El paper base es referencia científica, no nuevo enunciado normativo. G0 no autoriza afirmar PASS de R01–R15.
