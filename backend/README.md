# FastAPI model service

This service loads the saved Prompt 8 pipeline once during application startup.
It never trains or modifies a model. Paths to `models/` are resolved from this
file's project-relative location, not from the shell's working directory.

The pipeline and metadata were verified before this API was added:

- `models/model_pipeline.joblib`
- `models/model_metadata.json`
- `models/feature_schema.json`

If an artifact is missing or invalid, startup fails with a message to complete
Prompt 8. The service does not use a placeholder model.

## Install and run

From the project root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\requirements-lock.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

The local CORS allowlist contains only `http://localhost:5173`, the conventional
Vite development origin for the planned React frontend. If that frontend uses
a different origin, change the single `LOCAL_FRONTEND_ORIGIN` value in
`backend/app.py`; do not replace it with a wildcard.

## Run tests

From the project root:

```powershell
python -m pytest .\backend\tests -q
```

The tests use synthetic values based on the saved input schema. They do not
send or store real-person records. The API does not log submitted feature
values.

## Endpoints

- `GET /health` reports service status and model identity without exposing
  local paths.
- `GET /schema` returns the ordered feature names, labels, descriptions,
  categorical options, and validation rules for a frontend.
- `POST /predict` accepts one flat JSON object containing every schema feature
  exactly once. Missing or extra fields, incorrect types, non-finite numbers,
  and disallowed binary/ordinal codes receive HTTP 422.

Example request (synthetic; not a real person's record):

```json
{
  "HighBP": 0,
  "HighChol": 0,
  "CholCheck": 0,
  "BMI": 27,
  "Smoker": 0,
  "Stroke": 0,
  "HeartDiseaseorAttack": 0,
  "PhysActivity": 0,
  "Fruits": 0,
  "Veggies": 0,
  "HvyAlcoholConsump": 0,
  "AnyHealthcare": 0,
  "NoDocbcCost": 0,
  "GenHlth": 1,
  "MentHlth": 0,
  "PhysHlth": 0,
  "DiffWalk": 0,
  "Sex": 0,
  "Age": 1,
  "Education": 1,
  "Income": 1
}
```

Example response from a local call to the saved pipeline using the synthetic
request above:

```json
{
  "prediction": 0,
  "prediction_label": "No diabetes",
  "class_probabilities": {
    "0": 0.9014818609542715,
    "1": 0.09851813904572834
  },
  "threshold_used": 0.61,
  "model_name": "Random Forest",
  "model_version": "2026-11-30T19:30:37.806782+00:00",
  "scikit_learn_version": "1.9.1",
  "disclaimer": "Educational survey-data model output; not a diagnosis, medical advice, clinical risk score, or prediction of future disease."
}
```

`/predict` uses the saved pipeline's actual `predict_proba` output and the
validation-selected threshold in `model_metadata.json`. The response includes
class probabilities, the resulting class label, model version, and a
non-diagnostic disclaimer. It does not expose inputs in application logs.

The output is an educational classification of the historical UCI survey
label. It is not a diagnosis, medical advice, clinical risk score, or
prediction of future disease. The final test metrics also have the holdout
limitation documented in `models/model_metadata.json`.
