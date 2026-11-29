# Evidencias de mi práctica

## Identificación

Nombre/equipo: Juan Pedro Gómez Béliz.  
Python y fecha: Python 3.12.10 · 25-11-2026.

## Comprobaciones reales

| Comando o escenario | Resultado obtenido | Archivo o prueba que lo demuestra |
|---|---|---|
| `.venv\Scripts\python.exe -m pytest -q tests/test_lab.py::test_incident_rejects_negative_amount tests/test_lab.py::test_incident_rejects_empty_id_or_short_description tests/test_lab.py::test_prediction_rejects_invalid_confidence_and_priority tests/test_lab.py::test_prediction_accepts_confidence_boundaries` | `6 passed in 0.06s` | Pruebas de dominio de `tests/test_lab.py` |
| Crear una `Incident` válida con importe `0` | Se creó el objeto con sus cuatro campos. | Comprobación manual ejecutada con Python 3.12.10 |
| Crear una `Incident` con importe `-1` | Rechazada con `DomainValidationError: amount_eur no puede ser negativo`. | Comprobación manual ejecutada con Python 3.12.10 |
| Crear una `Prediction` con confianza `0` | Se creó el objeto; el límite inferior está permitido. | Comprobación manual ejecutada con Python 3.12.10 |
| `.venv\Scripts\python.exe -m pytest -q tests/test_lab.py::test_csv_repository_loads_synthetic_incidents tests/test_lab.py::test_csv_repository_rejects_invalid_urgent` | `2 passed in 0.04s` | Pruebas del repositorio CSV de `tests/test_lab.py` |
| Cargar `data/incidents.csv` y `data/training.csv` | 3 incidencias convertidas; 6 pares de entrenamiento. Importes convertidos a `float` y urgencias a `bool`. | Comprobación manual ejecutada con Python 3.12.10 |
| `.venv\Scripts\python.exe -m pytest -q tests/test_lab.py::test_classifier_tokenizes_and_predicts` | `1 passed in 0.02s` | Prueba del clasificador en `tests/test_lab.py` |
| Entrenar una instancia con `TrainingCsvRepository().load('data/training.csv')` y predecir `Transferencia internacional sospechosa` | Se cargaron 6 ejemplos; predicción `('transfer_risk', 0.8184)`. | Comprobación manual con el clasificador proporcionado y Python 3.12.10 |
| `.venv\Scripts\python.exe -m pytest -q tests/test_lab.py::test_priority_policy` | `5 passed in 0.04s` | Pruebas parametrizadas de prioridad en `tests/test_lab.py` |
| `.venv\Scripts\python.exe -m pytest -q tests/test_lab.py::test_service_returns_explained_prediction tests/test_lab.py::test_json_writer_exports_valid_json` | `2 passed in 0.06s` | Pruebas del servicio y writer JSON en `tests/test_lab.py` |
| `.venv\Scripts\python.exe -m pytest -q` | `17 passed in 0.08s` | Suite completa de `tests/` |
| `.venv\Scripts\python.exe -m frc_incidents.cli --output output/predictions.json` | CLI procesó 3 incidencias; el JSON se pudo abrir y contiene las cinco claves del contrato. Prioridades observadas: FRC-101 `LOW`, FRC-102 `HIGH`, FRC-103 `LOW`. | `output/predictions.json` (salida generada, ignorada por Git) |

## Casos positivos y negativos

- Positivo: incidencia con identificador `FRC-1`, descripción suficientemente larga, importe `0` y urgencia `False` → se crea correctamente.
- Negativo: incidencia con importe `-1` → `DomainValidationError`; el importe negativo no continúa al resto del flujo.
- Positivo: la fila `FRC-102` del CSV se carga con importe `12500.0` y urgencia `True`; `FRC-101` se carga con urgencia `False`.
- Negativo: una fila con urgencia `yes` → `ValueError` con el mensaje `urgent debe ser true o false`.
- Positivo: `Transferencia internacional sospechosa` → categoría `transfer_risk`, confianza `0.8184` en la ejecución manual.
- Positivo: importe `999.99` sin urgencia → prioridad `LOW`; `1000` → `MEDIUM`; `9999.99` → `MEDIUM`; `10000` → `HIGH`; urgencia con importe `20` → `HIGH`.
- Positivo: el servicio devuelve una predicción con categoría, confianza y explicación del criterio de prioridad; la prueba del writer usa `tmp_path/nested` para comprobar creación de carpeta y lectura UTF-8, sin dejar una subcarpeta permanente.
- Positivo: el CLI genera tres resultados; FRC-102 → `transfer_risk`, confianza `0.9538`, prioridad `HIGH` y explicación basada en su urgencia.

## Decisiones y limitaciones

- Decisión 1 y motivo: validar los datos en `__post_init__` para que las invariantes se apliquen al crear la entidad, independientemente de si procede del CSV o de otro punto de entrada.
- Decisión 2 y motivo: aceptar la confianza en el intervalo inclusivo `[0, 1]` y únicamente las prioridades `LOW`, `MEDIUM` y `HIGH`, según el contrato de la práctica.
- Decisión 3 y motivo: abrir los CSV con `encoding="utf-8"` y `newline=""` para leerlos de forma reproducible.
- Decisión 4 y motivo: convertir urgencia mediante `_as_bool` y rechazar valores distintos de `true` y `false`, en lugar de interpretar cualquier texto no vacío como verdadero.
- Decisión 5 y motivo: utilizar el clasificador proporcionado sin modificar su algoritmo y entrenar una instancia con los ejemplos del CSV, tal como define su contrato.
- Decisión 6 y motivo: asignar `HIGH` primero para urgencia o importes desde 10000, `MEDIUM` desde 1000 y `LOW` por debajo; así la urgencia tiene precedencia y los límites quedan explícitos.
- Decisión 7 y motivo: mantener el servicio dependiente del protocolo `Classifier` y explicar prioridad por urgencia o importe para conservar la inyección de dependencias y hacer revisable el resultado.
- Decisión 8 y motivo: dejar que el CLI componga repositorios, clasificador, servicio y writer, sin duplicar reglas, para conservar una sola fuente de comportamiento.
- Limitación: las Tareas 1 a 6 están completadas y la suite pasó; el clasificador y los datos son didácticos y sintéticos, y ninguna propuesta constituye una decisión material.

## Ayuda consultada y comprensión

Consulté la guía de inicio, la guía del alumno y `LEEME_PRACTICA.md`. Usé los conocimietnos del curso 0 de Python y la interfaz de IA de Copilot asociada a la cuenta de GITHUB.Comprobé los resultados con pruebas específicas, la suite completa y la ejecución real del CLI. `Incident` valida los datos de entrada, `Prediction` valida el contrato de salida, los repositorios convierten las filas CSV, el clasificador transforma texto en categoría y confianza, la política asigna prioridad, el servicio explica la predicción y el CLI compone el flujo.

La **categoría** describe el tipo de incidencia y la propone el clasificador a partir del texto; la **prioridad** ordena la atención según urgencia e importe. Una invariante comprobada es que `Incident` rechaza un importe negativo. Los datos son sintéticos y una persona analista conserva la decisión: la salida solo propone una clasificación y no ejecuta acciones materiales.

La autoevaluación la ejecuta directamente Copilot:

## Autoevaluación

### Hoja de corrección basada en `RUBRICA.md`

| Área/subcriterio | Puntos concedidos | Evidencia | Mejora necesaria |
|---|---:|---|---|
| Dominio: `Incident` y `Prediction` son dataclasses congeladas (4) | 4 | `src/frc_incidents/domain.py` (`@dataclass(frozen=True)`) | — |
| Dominio: rechaza ID vacío y descripción menor de 10 caracteres (4) | 4 | `domain.py`; `test_incident_rejects_empty_id_or_short_description` | — |
| Dominio: rechaza importe negativo (4) | 4 | `domain.py`; `test_incident_rejects_negative_amount` | — |
| Dominio: rechaza confianza fuera de [0,1] y prioridad desconocida (3) | 3 | `domain.py`; `test_prediction_rejects_invalid_confidence_and_priority` y `test_prediction_accepts_confidence_boundaries` | — |
| CSV: carga tres `Incident` tipados desde `incidents.csv` (5) | 5 | `repositories.py`; carga manual registrada arriba (3 incidencias) | — |
| CSV: valida `urgent` y convierte `false` a `False` sin `bool(cadena)` (5) | 5 | `_as_bool` y `test_csv_repository_rejects_invalid_urgent`; dataset y carga manual | — |
| CSV: carga pares de entrenamiento y conserva validaciones de dominio (5) | 5 | `TrainingCsvRepository.load`; 6 pares cargados; `IncidentCsvRepository.load` construye `Incident` | — |
| Clasificador: usa `fit` y `predict` según contrato, sin reimplementar Naive Bayes (5) | 5 | `cli.py`, `service.py`, `classifier.py`; prueba del clasificador y CLI real | — |
| Clasificador: categoría no vacía y confianza válida (5) | 5 | `test_classifier_tokenizes_and_predicts`; prueba del servicio; JSON generado | — |
| Prioridad: urgencia o importe ≥10.000 da HIGH (5) | 5 | `PriorityPolicy.calculate`; `test_priority_policy` | — |
| Prioridad: 1.000–<10.000 sin urgencia da MEDIUM; por debajo da LOW (5) | 5 | `PriorityPolicy.calculate`; casos parametrizados de `test_priority_policy` | — |
| Prioridad: demuestra 999,99 / 1.000 / 9.999,99 / 10.000 y urgencia baja (5) | 5 | `test_priority_policy`; ejecución real de pytest | — |
| Servicio: recibe dependencias y delega categoría y prioridad (5) | 5 | Constructor y `classify` en `service.py`; prueba de servicio | — |
| Servicio: conserva identificador, orden y número de entradas (5) | 5 | `classify_all`; JSON real con FRC-101, FRC-102 y FRC-103 en ese orden | — |
| Servicio: cada predicción incluye explicación coherente (5) | 5 | `test_service_returns_explained_prediction`; explicaciones del JSON real | — |
| Exportación/CLI: procesa los tres registros de las rutas indicadas (5) | 5 | Ejecución real del CLI con los CSV predeterminados; 3 predicciones | — |
| Exportación/CLI: JSON UTF-8 con todos los campos y carpeta creada (5) | 5 | `test_json_writer_exports_valid_json`; `output/predictions.json` validado | — |
| Pruebas: suite proporcionada pasa sin desactivar aserciones (5) | 5 | `.venv\Scripts\python.exe -m pytest -q` → `17 passed` | — |
| Pruebas: evidencia de límites y rechazo de `urgent` inválido (5) | 5 | `test_priority_policy`; `test_csv_repository_rejects_invalid_urgent` | — |
| Comprensión: explica categoría frente a prioridad y una invariante (4) | 4 | Explicación anterior; dominio y pruebas negativas | — |
| Comprensión: registra comandos, resultados reales y ayuda consultada (3) | 3 | Secciones “Comprobaciones reales” y “Ayuda consultada y comprensión” | — |
| Comprensión: declara datos sintéticos, limitación y decisión humana (3) | 3 | Párrafo de comprensión y sección “Decisiones y limitaciones” | — |
| **Puntuación bruta** | **100/100** | Suma de los subcriterios demostrados | — |

**Límites críticos aplicados:** ninguno; solo se utilizaron datos sintéticos y no se ejecutaron acciones materiales.  
**Nota final:** `min(100, 100) = 100/100`.  
**Una evidencia lograda:** suite completa con 17 pruebas pasadas y CLI que genera JSON válido con las tres incidencias.  
**Próxima acción:** conservar los datos sintéticos y entregar `EVIDENCIAS.md`, código y pruebas sin `.venv`, cachés ni salidas ignoradas.
