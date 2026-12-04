from __future__ import annotations

import json
import logging
import math
import os
import pickle
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import joblib
import numpy as np
import pandas as pd
from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictInt,
    ValidationError,
    create_model,
)

LOGGER = logging.getLogger("diabetes_ml_api")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODELS_DIR / "model_pipeline.joblib"
METADATA_PATH = MODELS_DIR / "model_metadata.json"
SCHEMA_PATH = MODELS_DIR / "feature_schema.json"
LOCAL_FRONTEND_ORIGIN = "http://localhost:5173"
FRONTEND_ORIGIN = (
    os.getenv("FRONTEND_ORIGIN", LOCAL_FRONTEND_ORIGIN).strip().rstrip("/")
)
DISCLAIMER = (
    "Educational survey-data model output; not a diagnosis, medical advice, "
    "clinical risk score, or prediction of future disease."
)


@dataclass(frozen=True)
class ModelBundle:
    pipeline: Any
    metadata: dict[str, Any]
    schema: dict[str, Any]
    feature_order: tuple[str, ...]
    request_model: type[BaseModel]


def _read_json_object(path: Path, artifact_name: str) -> dict[str, Any]:
    if not path.is_file():
        raise RuntimeError(
            f"Required {artifact_name} is missing. Complete Prompt 8 to create "
            "and verify the saved model artifacts."
        )
    try:
        contents = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Required {artifact_name} contains invalid JSON. Complete Prompt 8 "
            "to regenerate and verify the saved model artifacts."
        ) from exc
    if not isinstance(contents, dict):
        raise RuntimeError(
            f"Required {artifact_name} must contain a JSON object. "
            "Complete Prompt 8 to verify the saved model artifacts."
        )
    return contents


def _validate_schema(metadata: dict[str, Any], schema: dict[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    metadata_order = metadata.get("feature_order")
    schema_order = schema.get("feature_order")
    features = schema.get("features")
    if (
        not isinstance(metadata_order, list)
        or not metadata_order
        or not all(isinstance(name, str) and name for name in metadata_order)
        or len(metadata_order) != len(set(metadata_order))
        or metadata_order != schema_order
    ):
        raise RuntimeError(
            "Model metadata and feature schema have missing, duplicate, or "
            "inconsistent feature order. Complete Prompt 8 to verify the artifacts."
        )
    if not isinstance(features, list) or not all(isinstance(item, dict) for item in features):
        raise RuntimeError(
            "Feature records are malformed. Complete Prompt 8 to verify the schema."
        )
    if [item.get("name") for item in features] != metadata_order:
        raise RuntimeError(
            "Feature records do not match the saved feature order. "
            "Complete Prompt 8 to verify the artifacts."
        )

    for feature in features:
        if not all(
            isinstance(feature.get(key), str) and feature[key]
            for key in ("human_readable_label", "description", "validation_rule")
        ):
            raise RuntimeError(
                f"Feature {feature['name']} is missing display or validation metadata. "
                "Complete Prompt 8 to verify the schema."
            )
        feature_type = feature.get("feature_type")
        allowed_values = feature.get("allowed_values")
        if feature_type in {"binary", "ordinal"}:
            if (
                not isinstance(allowed_values, list)
                or not allowed_values
                or not all(type(value) is int for value in allowed_values)
                or len(allowed_values) != len(set(allowed_values))
            ):
                raise RuntimeError(
                    f"Categorical feature {feature['name']} has no documented allowed values. "
                    "Complete Prompt 8 to verify the schema."
                )
            if feature_type == "binary" and set(allowed_values) != {0, 1}:
                raise RuntimeError(
                    f"Binary feature {feature['name']} must document 0 and 1. "
                    "Complete Prompt 8 to verify the schema."
                )
        elif feature_type != "numeric/count":
            raise RuntimeError(
                f"Feature {feature['name']} has an unsupported type. "
                "Complete Prompt 8 to verify the schema."
            )
        else:
            constraints = feature.get("numeric_constraints")
            if not isinstance(constraints, dict):
                raise RuntimeError(
                    f"Numeric feature {feature['name']} is missing input constraints. "
                    "Complete Prompt 8 to verify the schema."
                )
            for bound in ("minimum", "maximum", "minimum_exclusive", "maximum_exclusive"):
                value = constraints.get(bound)
                if value is not None and (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(float(value))
                ):
                    raise RuntimeError(
                        f"Numeric feature {feature['name']} has invalid {bound}. "
                        "Complete Prompt 8 to verify the schema."
                    )
            if "integer_only" in constraints and not isinstance(
                constraints["integer_only"], bool
            ):
                raise RuntimeError(
                    f"Numeric feature {feature['name']} has invalid integer_only metadata. "
                    "Complete Prompt 8 to verify the schema."
                )
    return metadata_order, features


def _parse_finite_number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("must be a JSON number")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError("must be finite") from exc
    if not math.isfinite(number):
        raise ValueError("must be finite")
    return number


FiniteNumber = Annotated[float, BeforeValidator(_parse_finite_number)]


def _build_request_model(features: list[dict[str, Any]]) -> type[BaseModel]:
    fields: dict[str, tuple[Any, Any]] = {}
    for feature in features:
        annotation = (
            StrictInt
            if feature["feature_type"] in {"binary", "ordinal"}
            else FiniteNumber
        )
        fields[feature["name"]] = (
            annotation,
            Field(..., description=feature.get("description", "")),
        )
    return create_model(
        "PredictionInput",
        __config__=ConfigDict(extra="forbid"),
        **fields,
    )


def load_model_bundle(
    model_path: Path = MODEL_PATH,
    metadata_path: Path = METADATA_PATH,
    schema_path: Path = SCHEMA_PATH,
) -> ModelBundle:
    metadata = _read_json_object(metadata_path, "model_metadata.json")
    schema = _read_json_object(schema_path, "feature_schema.json")
    feature_order, features = _validate_schema(metadata, schema)
    if metadata.get("pipeline_file") != model_path.name:
        raise RuntimeError(
            "The model metadata does not name the expected pipeline artifact. "
            "Complete Prompt 8 to verify the saved artifacts."
        )

    try:
        pipeline = joblib.load(model_path)
    except (
        OSError,
        EOFError,
        ValueError,
        pickle.UnpicklingError,
        ImportError,
        AttributeError,
    ) as exc:
        raise RuntimeError(
            "The saved model_pipeline.joblib is invalid or incompatible. "
            "Complete Prompt 8 to create and verify the fitted pipeline."
        ) from exc

    if not callable(getattr(pipeline, "predict", None)):
        raise RuntimeError(
            "The saved model artifact does not expose predict(). "
            "Complete Prompt 8 to verify the fitted pipeline."
        )
    if getattr(pipeline, "n_features_in_", None) != len(feature_order):
        raise RuntimeError(
            "The saved pipeline feature count does not match the feature schema. "
            "Complete Prompt 8 to verify the fitted pipeline."
        )

    raw_classes = getattr(pipeline, "classes_", None)
    if raw_classes is None:
        raise RuntimeError(
            "The saved pipeline has no fitted class metadata. "
            "Complete Prompt 8 to verify the fitted pipeline."
        )
    try:
        classes = [int(value) for value in raw_classes]
    except (TypeError, ValueError) as exc:
        raise RuntimeError(
            "The saved pipeline class metadata is invalid. "
            "Complete Prompt 8 to verify the fitted pipeline."
        ) from exc
    target_labels = metadata.get("target_labels")
    positive_class = metadata.get("positive_class")
    threshold = metadata.get("threshold")
    if (
        set(classes) != {0, 1}
        or not isinstance(target_labels, dict)
        or any(str(value) not in target_labels for value in classes)
        or not isinstance(metadata.get("model_name"), str)
        or not metadata["model_name"]
        or isinstance(positive_class, bool)
        or not isinstance(positive_class, int)
        or positive_class not in classes
        or isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not math.isfinite(float(threshold))
        or not 0 <= float(threshold) <= 1
    ):
        raise RuntimeError(
            "Saved target labels, classes, or threshold are inconsistent. "
            "Complete Prompt 8 to verify the model metadata."
        )
    if not callable(getattr(pipeline, "predict_proba", None)) and not callable(
        getattr(pipeline, "decision_function", None)
    ):
        raise RuntimeError(
            "The saved pipeline exposes neither probabilities nor a decision score. "
            "Complete Prompt 8 to verify the fitted pipeline."
        )

    request_model = _build_request_model(features)
    return ModelBundle(
        pipeline=pipeline,
        metadata=metadata,
        schema=schema,
        feature_order=tuple(feature_order),
        request_model=request_model,
    )


def _model_version(metadata: dict[str, Any]) -> str:
    return str(
        metadata.get("model_version")
        or metadata.get("training_date_utc")
        or metadata.get("scikit_learn_version")
        or "version-unspecified"
    )


@asynccontextmanager
async def lifespan(application: FastAPI):
    try:
        application.state.model_bundle = load_model_bundle()
    except RuntimeError as exc:
        LOGGER.error("Model startup failed: %s", exc)
        raise
    LOGGER.info("Saved model artifacts loaded; no training was performed.")
    try:
        yield
    finally:
        application.state.model_bundle = None


app = FastAPI(
    title="Diabetes ML CA4 Educational API",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _get_model_bundle(request: Request) -> ModelBundle:
    bundle = getattr(request.app.state, "model_bundle", None)
    if bundle is None:
        raise HTTPException(status_code=503, detail="The saved model is not loaded.")
    return bundle


def _validation_details(exc: ValidationError) -> list[dict[str, Any]]:
    details = []
    for error in exc.errors(include_url=False):
        details.append(
            {
                "loc": ["body", *error["loc"]],
                "msg": error["msg"],
                "type": error["type"],
            }
        )
    return details


@app.get("/health")
def health(request: Request) -> dict[str, Any]:
    bundle = getattr(request.app.state, "model_bundle", None)
    return {
        "status": "ok" if bundle is not None else "unavailable",
        "model_loaded": bundle is not None,
        "model_name": bundle.metadata.get("model_name") if bundle else None,
        "model_version": _model_version(bundle.metadata) if bundle else None,
    }


@app.get("/schema")
def get_schema(request: Request) -> dict[str, Any]:
    bundle = _get_model_bundle(request)
    return {
        "feature_order": list(bundle.feature_order),
        "features": [
            {
                "name": feature["name"],
                "label": feature["human_readable_label"],
                "type": feature["feature_type"],
                "description": feature["description"],
                "units": feature.get("units"),
                "allowed_values": feature.get("allowed_values"),
                "observed_range": feature.get("training_observed_range"),
                "numeric_constraints": feature.get("numeric_constraints"),
                "validation_rule": feature["validation_rule"],
            }
            for feature in bundle.schema["features"]
        ],
    }


@app.post("/predict")
def predict(request: Request, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    bundle = _get_model_bundle(request)
    try:
        validated = bundle.request_model.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=_validation_details(exc)) from exc

    values = validated.model_dump()
    for feature in bundle.schema["features"]:
        name = feature["name"]
        if feature["feature_type"] in {"binary", "ordinal"}:
            if values[name] not in feature["allowed_values"]:
                raise HTTPException(
                    status_code=422,
                    detail=[
                        {
                            "loc": ["body", name],
                            "msg": f"must be one of {feature['allowed_values']}",
                            "type": "value_error.allowed_values",
                        }
                    ],
                )
        else:
            constraints = feature["numeric_constraints"]
            value = float(values[name])
            error_message = None
            if "minimum" in constraints and value < constraints["minimum"]:
                error_message = f"must be at least {constraints['minimum']}"
            elif (
                "minimum_exclusive" in constraints
                and value <= constraints["minimum_exclusive"]
            ):
                error_message = f"must be greater than {constraints['minimum_exclusive']}"
            elif "maximum" in constraints and value > constraints["maximum"]:
                error_message = f"must be at most {constraints['maximum']}"
            elif (
                "maximum_exclusive" in constraints
                and value >= constraints["maximum_exclusive"]
            ):
                error_message = f"must be less than {constraints['maximum_exclusive']}"
            elif constraints.get("integer_only") and not value.is_integer():
                error_message = "must be a whole-number count"

            if error_message:
                raise HTTPException(
                    status_code=422,
                    detail=[
                        {
                            "loc": ["body", name],
                            "msg": error_message,
                            "type": "value_error.numeric_constraints",
                        }
                    ],
                )

    frame = pd.DataFrame(
        [{name: values[name] for name in bundle.feature_order}],
        columns=list(bundle.feature_order),
    )
    pipeline = bundle.pipeline
    metadata = bundle.metadata
    classes = [int(value) for value in pipeline.classes_]
    positive_class = int(metadata["positive_class"])
    threshold: float | None = None
    probabilities: dict[str, float] | None = None
    decision_score: float | None = None

    try:
        if callable(getattr(pipeline, "predict_proba", None)):
            raw_probabilities = pipeline.predict_proba(frame)[0]
            probabilities = {
                str(class_value): float(probability)
                for class_value, probability in zip(classes, raw_probabilities)
            }
            if (
                any(not math.isfinite(value) for value in probabilities.values())
                or not math.isclose(sum(probabilities.values()), 1.0, rel_tol=1e-5, abs_tol=1e-5)
            ):
                raise RuntimeError("The fitted model returned invalid class probabilities.")
            threshold = float(metadata["threshold"])
            prediction = (
                positive_class
                if probabilities[str(positive_class)] >= threshold
                else next(class_value for class_value in classes if class_value != positive_class)
            )
        else:
            prediction = int(pipeline.predict(frame)[0])
            raw_score = np.asarray(pipeline.decision_function(frame))
            if raw_score.ndim == 1:
                decision_score = float(raw_score[0])
                if classes[1] != positive_class:
                    decision_score *= -1
            else:
                decision_score = float(raw_score[0, classes.index(positive_class)])
            if not math.isfinite(decision_score):
                raise RuntimeError("The fitted model returned an invalid decision score.")
    except (ValueError, TypeError, IndexError, RuntimeError) as exc:
        LOGGER.error("Prediction failed with %s.", type(exc).__name__)
        raise HTTPException(
            status_code=500,
            detail="The saved model could not produce a valid prediction.",
        ) from exc

    target_labels = metadata["target_labels"]
    label = str(target_labels[str(prediction)])
    prediction_response: dict[str, Any] = {
        "prediction": prediction,
        "prediction_label": label[:1].upper() + label[1:],
        "class_probabilities": probabilities,
        "threshold_used": threshold,
        "model_name": str(metadata["model_name"]),
        "model_version": _model_version(metadata),
        "scikit_learn_version": str(metadata.get("scikit_learn_version", "unspecified")),
        "disclaimer": DISCLAIMER,
    }
    if decision_score is not None:
        prediction_response["decision_score"] = decision_score
    return prediction_response
