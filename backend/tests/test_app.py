from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sklearn.pipeline import Pipeline

from backend import app as api


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((PROJECT_ROOT / "models" / "feature_schema.json").read_text(encoding="utf-8"))


def synthetic_payload() -> dict[str, int | float]:
    values: dict[str, int | float] = {}
    for feature in SCHEMA["features"]:
        name = feature["name"]
        if feature["feature_type"] in {"binary", "ordinal"}:
            values[name] = feature["allowed_values"][0]
        elif name == "BMI":
            values[name] = 27.0
        else:
            values[name] = 0.0
    return values


@pytest.fixture
def client():
    with TestClient(api.app) as test_client:
        yield test_client


def test_health_reports_loaded_model(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["model_name"] == "Random Forest"
    assert body["model_version"]
    assert "D:\\" not in json.dumps(body)


def test_schema_returns_model_input_fields(client: TestClient) -> None:
    response = client.get("/schema")
    assert response.status_code == 200
    body = response.json()
    assert body["feature_order"] == SCHEMA["feature_order"]
    assert [feature["name"] for feature in body["features"]] == SCHEMA["feature_order"]
    assert all(feature["description"] and feature["validation_rule"] for feature in body["features"])


def test_cors_allows_only_the_configured_frontend_origin(client: TestClient) -> None:
    allowed = client.options(
        "/schema",
        headers={
            "Origin": api.FRONTEND_ORIGIN,
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == api.FRONTEND_ORIGIN

    rejected = client.options(
        "/schema",
        headers={
            "Origin": "https://unapproved.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in rejected.headers


def test_valid_synthetic_prediction_has_finite_probabilities(client: TestClient) -> None:
    response = client.post("/predict", json=synthetic_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"] in {0, 1}
    assert body["prediction_label"] in {"No diabetes", "Prediabetes or diabetes"}
    assert set(body["class_probabilities"]) == {"0", "1"}
    assert all(math.isfinite(value) for value in body["class_probabilities"].values())
    assert sum(body["class_probabilities"].values()) == pytest.approx(1.0, abs=1e-5)
    assert body["threshold_used"] == 0.61
    assert body["model_name"] == "Random Forest"
    assert body["model_version"]
    assert "not a diagnosis" in body["disclaimer"]


def test_missing_feature_is_rejected(client: TestClient) -> None:
    payload = synthetic_payload()
    payload.pop("HighBP")
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert any("HighBP" in str(error["loc"]) for error in response.json()["detail"])


def test_extra_feature_is_rejected(client: TestClient) -> None:
    payload = synthetic_payload()
    payload["unexpected"] = 1
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert any(error["type"] == "extra_forbidden" for error in response.json()["detail"])


def test_invalid_binary_value_is_rejected(client: TestClient) -> None:
    payload = synthetic_payload()
    payload["HighBP"] = 2
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert "HighBP" in str(response.json()["detail"])


def test_invalid_ordinal_value_is_rejected(client: TestClient) -> None:
    payload = synthetic_payload()
    payload["Age"] = 99
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert "Age" in str(response.json()["detail"])


@pytest.mark.parametrize(
    "non_finite",
    ["NaN", "Infinity", "-Infinity", "1e999", "-1e999"],
)
def test_non_finite_numeric_values_are_rejected(
    client: TestClient,
    non_finite: str,
) -> None:
    payload = synthetic_payload()
    encoded_payload = json.dumps(
        {**payload, "BMI": 27.0},
        separators=(",", ":"),
    ).replace('"BMI":27.0', f'"BMI":{non_finite}', 1)
    response = client.post(
        "/predict",
        content=encoded_payload,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert "BMI" in str(response.json()["detail"])


def test_numeric_overflow_is_rejected(client: TestClient) -> None:
    payload = synthetic_payload()
    encoded_payload = json.dumps(
        {**payload, "BMI": 27.0},
        separators=(",", ":"),
    ).replace('"BMI":27.0', f'"BMI":1{"0" * 400}', 1)
    response = client.post(
        "/predict",
        content=encoded_payload,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert "BMI" in str(response.json()["detail"])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("MentHlth", -1),
        ("MentHlth", 31),
        ("MentHlth", 1.5),
        ("PhysHlth", -1),
        ("PhysHlth", 31),
        ("PhysHlth", 1.5),
        ("BMI", 0),
        ("BMI", -1),
    ],
)
def test_values_outside_documented_numeric_domain_are_rejected(
    client: TestClient,
    field: str,
    value: int | float,
) -> None:
    payload = synthetic_payload()
    payload[field] = value
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert field in str(response.json()["detail"])


def test_documented_numeric_boundaries_are_accepted(client: TestClient) -> None:
    payload = synthetic_payload()
    payload["MentHlth"] = 0
    payload["PhysHlth"] = 30
    payload["BMI"] = 0.1
    response = client.post("/predict", json=payload)
    assert response.status_code == 200


@pytest.mark.parametrize(
    ("field", "value"),
    [("HighBP", True), ("BMI", "27")],
)
def test_wrong_feature_types_are_rejected(
    client: TestClient,
    field: str,
    value: Any,
) -> None:
    payload = synthetic_payload()
    payload[field] = value
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert field in str(response.json()["detail"])


def test_saved_pipeline_missing_or_invalid_gives_prompt_8_error(tmp_path: Path) -> None:
    missing_model = tmp_path / "model_pipeline.joblib"
    with pytest.raises(RuntimeError, match="Complete Prompt 8"):
        api.load_model_bundle(
            model_path=missing_model,
            metadata_path=api.METADATA_PATH,
            schema_path=api.SCHEMA_PATH,
        )

    invalid_model = tmp_path / "model_pipeline.joblib"
    invalid_model.write_bytes(b"")
    with pytest.raises(RuntimeError, match="Complete Prompt 8"):
        api.load_model_bundle(
            model_path=invalid_model,
            metadata_path=api.METADATA_PATH,
            schema_path=api.SCHEMA_PATH,
        )


def test_invalid_artifacts_abort_startup_with_prompt_8_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_loader() -> api.ModelBundle:
        raise RuntimeError("Saved artifacts are invalid. Complete Prompt 8.")

    monkeypatch.setattr(api, "load_model_bundle", fail_loader)
    with pytest.raises(RuntimeError, match="Complete Prompt 8"):
        with TestClient(api.app):
            pytest.fail("Application startup should not continue without a valid model.")


def test_model_loads_once_and_api_never_trains(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0
    original_loader = api.load_model_bundle

    def counting_loader(*args: Any, **kwargs: Any) -> api.ModelBundle:
        nonlocal calls
        calls += 1
        return original_loader(*args, **kwargs)

    def fail_if_fit(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("The API must never fit or retrain the saved pipeline.")

    monkeypatch.setattr(api, "load_model_bundle", counting_loader)
    monkeypatch.setattr(Pipeline, "fit", fail_if_fit)
    with TestClient(api.app) as test_client:
        assert test_client.get("/health").status_code == 200
        assert test_client.get("/schema").status_code == 200
        assert test_client.post("/predict", json=synthetic_payload()).status_code == 200
    assert calls == 1
