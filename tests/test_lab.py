"""Pruebas ejecutables del contrato del Lab 1.

Los nombres describen el comportamiento esperado. Cada prueba prepara un caso,
ejecuta una unidad pequeña y comprueba una evidencia observable.
"""

import json
import sys
from pathlib import Path

import pytest

from frc_incidents.classifier import tokenize
from frc_incidents.cli import main
from frc_incidents.domain import DomainValidationError, Incident, Prediction
from frc_incidents.repositories import IncidentCsvRepository
from frc_incidents.service import IncidentClassificationService, JsonPredictionWriter, PriorityPolicy


# Dominio: los datos imposibles deben fallar antes de llegar al clasificador.
def test_incident_rejects_negative_amount() -> None:
    with pytest.raises(DomainValidationError):
        Incident("INC-X", "Descripción válida", -1, False)


@pytest.mark.parametrize(
    ("incident_id", "description"),
    [
        (" ", "Descripción válida"),
        ("INC-X", "Corta"),
    ],
)
# Tarea 1 | Comprueba ID vacío y descripción corta para cubrir las invariantes
# nuevas de Incident más allá del importe negativo ya probado.
def test_incident_rejects_empty_id_or_short_description(
    incident_id: str, description: str
) -> None:
    with pytest.raises(DomainValidationError):
        Incident(incident_id, description, 0, False)


# Tarea 1 | Comprueba confianza bajo cero y sobre uno, y prioridad desconocida,
# para asegurar que Prediction rechaza salidas fuera del contrato.
def test_prediction_rejects_invalid_confidence_and_priority() -> None:
    with pytest.raises(DomainValidationError, match="confidence"):
        Prediction("INC-X", "transfer_risk", -0.1, "HIGH", "Explicación válida")
    with pytest.raises(DomainValidationError, match="confidence"):
        Prediction("INC-X", "transfer_risk", 1.1, "HIGH", "Explicación válida")
    with pytest.raises(DomainValidationError, match="priority"):
        Prediction("INC-X", "transfer_risk", 0.8, "URGENT", "Explicación válida")


# Tarea 1 | Comprueba que 0 y 1 se aceptan como límites válidos de confianza.
@pytest.mark.parametrize("confidence", [0, 1])
def test_prediction_accepts_confidence_boundaries(confidence: float) -> None:
    prediction = Prediction(
        "INC-X", "transfer_risk", confidence, "HIGH", "Explicación válida"
    )

    assert prediction.confidence == confidence


# Tarea 2 | Comprueba conversión de importe y urgencia en ambas variantes para
# asegurar que el repositorio produce entidades con campos tipados.
def test_csv_repository_loads_synthetic_incidents(tmp_path) -> None:
    # ``tmp_path`` aísla el archivo de prueba y evita modificar el dataset del Lab.
    source = tmp_path / "incidents.csv"
    source.write_text(
        "incident_id,description,amount_eur,urgent\n"
        "INC-1,Transferencia duplicada detectada,30.5,true\n"
        "INC-2,Documento de identidad caducado,0,false\n",
        encoding="utf-8",
    )
    incidents = IncidentCsvRepository().load(source)

    assert [incident.incident_id for incident in incidents] == ["INC-1", "INC-2"]
    assert [incident.amount_eur for incident in incidents] == [30.5, 0.0]
    assert [incident.urgent for incident in incidents] == [True, False]


def test_csv_repository_rejects_invalid_urgent(tmp_path: Path) -> None:
    source = tmp_path / "invalid.csv"
    source.write_text(
        "incident_id,description,amount_eur,urgent\n"
        "INC-1,Transferencia duplicada detectada,30.5,yes\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="urgent debe ser true o false"):
        IncidentCsvRepository().load(source)


# Tarea 3 | Comprueba normalización y predicción para validar el contrato del
# clasificador proporcionado, sin cambiar ni reimplementar su algoritmo.
def test_classifier_tokenizes_and_predicts(classifier) -> None:
    assert tokenize("¡TRANSFERENCIA, sospechosa!") == ["transferencia", "sospechosa"]
    category, confidence = classifier.predict("Transferencia internacional sospechosa")

    assert category
    assert 0 <= confidence <= 1


# Tarea 4 | Comprueba los importes justo debajo y en los límites, además de la
# urgencia con importe bajo, para verificar cada rama y su precedencia.
@pytest.mark.parametrize(
    ("amount", "urgent", "expected"),
    [
        (999.99, False, "LOW"),
        (1_000, False, "MEDIUM"),
        (9_999.99, False, "MEDIUM"),
        (10_000, False, "HIGH"),
        (20, True, "HIGH"),
    ],
)
def test_priority_policy(amount: float, urgent: bool, expected: str) -> None:
    assert PriorityPolicy().calculate(Incident("INC-1", "Descripción de prueba", amount, urgent)) == expected


# Tarea 5 | Comprueba que el servicio combine clasificación y prioridad, y
# explique el criterio aplicado para que la propuesta sea revisable.
def test_service_returns_explained_prediction(classifier) -> None:
    service = IncidentClassificationService(classifier, PriorityPolicy())
    incident = Incident("INC-2", "Transferencia internacional sospechosa", 12_000, True)
    prediction = service.classify(incident)
    assert prediction.category
    assert 0 <= prediction.confidence <= 1
    assert prediction.priority == "HIGH"
    assert "prioridad HIGH" in prediction.explanation
    assert "marcada como urgente" in prediction.explanation

    amount_based_incident = Incident(
        "INC-4", "Transferencia internacional sospechosa", 1_000, False
    )
    amount_based_prediction = service.classify(amount_based_incident)
    assert amount_based_prediction.priority == "MEDIUM"
    assert "importe es igual o superior a 1000 EUR" in amount_based_prediction.explanation


# Tarea 5 | Comprueba JSON legible en UTF-8 y creación de carpetas intermedias
# para garantizar que la predicción se pueda exportar a una ruta nueva.
def test_json_writer_exports_valid_json(classifier, tmp_path) -> None:
    service = IncidentClassificationService(classifier, PriorityPolicy())
    predictions = [service.classify(Incident("INC-3", "Documento de cliente caducado", 0, False))]
    destination = tmp_path / "nested" / "predictions.json"
    JsonPredictionWriter().write(predictions, destination)
    serialized = destination.read_text(encoding="utf-8")
    payload = json.loads(serialized)
    assert "Categoría sugerida" in serialized
    assert payload[0]["incident_id"] == "INC-3"
    assert set(payload[0]) == {"incident_id", "category", "confidence", "priority", "explanation"}


# Tarea 6 | Verifica el CLI de extremo a extremo y el contrato JSON para
# confirmar que la composición procesa todas las incidencias sin reglas duplicadas.
def test_cli_processes_all_incidents(monkeypatch, capsys, tmp_path: Path) -> None:
    # El test extremo a extremo sustituye los argumentos de consola, captura la
    # salida y escribe en una carpeta temporal segura.
    lab_root = Path(__file__).parents[1]
    destination = tmp_path / "predictions.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "frc-incidents",
            "--training",
            str(lab_root / "data" / "training.csv"),
            "--input",
            str(lab_root / "data" / "incidents.csv"),
            "--output",
            str(destination),
        ],
    )

    main()

    output = capsys.readouterr().out
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert "Procesadas 3 incidencias sintéticas" in output
    assert len(payload) == 3
    expected_keys = {"incident_id", "category", "confidence", "priority", "explanation"}
    assert all(set(prediction) == expected_keys for prediction in payload)
    assert all(
        prediction["category"]
        and 0 <= prediction["confidence"] <= 1
        and prediction["priority"] in {"LOW", "MEDIUM", "HIGH"}
        and prediction["explanation"]
        for prediction in payload
    )
