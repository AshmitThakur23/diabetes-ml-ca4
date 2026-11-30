# Deployment Guide (Not Executed)

This guide describes a possible deployment path; **no cloud resources have
been created and no public deployment has been tested**. Treat all URLs below
as placeholders.

## Suggested architecture

- Publish the Vite build as a static site (for example, Azure Static Web Apps).
- Host `backend.app:app` as a Python ASGI web service (for example, Azure App
  Service for Python or a container-based web service).
- Package the matching `models/model_pipeline.joblib`,
  `models/model_metadata.json`, and `models/feature_schema.json` with the
  backend. The API requires these at startup and does not train a model.
- Do not deploy the raw survey CSV unless there is a separate, justified need;
  it is not required for inference.

Before choosing a managed runtime, verify that it supports the tested Python
version and the pinned dependency set. The model was saved with
Scikit-learn `1.9.1`; load only trusted model artifacts produced by this
project.

## Frontend build and configuration

From `frontend/`:

```powershell
npm ci
$env:VITE_API_BASE_URL = "https://<your-api-origin>"
npm run build
```

`VITE_API_BASE_URL` is substituted during the Vite build, so set it in the
static host's build environment before building. Publish the contents of
`frontend/dist/` at the frontend origin. The local development value is
`http://127.0.0.1:8000`.

The frontend has no API secret. Do not add credentials to Vite environment
variables or the client bundle.

## Backend install and start

From the project root, build/deploy the backend with the model files and
install the exact tested dependencies:

```powershell
python -m pip install -r requirements-lock.txt
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

For a Linux managed host that supplies a `PORT` environment variable, the
equivalent startup command is:

```sh
python -m uvicorn backend.app:app --host 0.0.0.0 --port "${PORT:-8000}"
```

The current API resolves model files relative to `backend/app.py`; preserve the
project layout or update that path logic deliberately. Verify
`GET /health`, `GET /schema`, and a synthetic `POST /predict` after startup.

## CORS and origins

The current backend allowlist is exactly `http://localhost:5173`. Before
publishing, change `LOCAL_FRONTEND_ORIGIN` in `backend/app.py` to the final
HTTPS frontend origin, rebuild/redeploy the backend, and verify a browser
preflight and request. The current setting is a source constant, not an
environment-variable setting. Do **not** use `*` or allow arbitrary origins.
If the frontend origin changes, rebuild the frontend with its matching
`VITE_API_BASE_URL`.

## Artifact handling

- Keep the pipeline, metadata, and schema as one versioned set. Metadata
  expects the exact feature order and model filename.
- Keep the serving Scikit-learn version aligned with the metadata (`1.9.1`)
  and lockfile.
- Do not upload a replacement model through the API. Model loading is a
  trusted deployment/startup operation.
- The raw CSV is unnecessary for inference. Exclude it from the serving image
  unless operationally required.
- Do not store submitted feature values, request bodies, or prediction
  histories. Review host/access logs and observability settings before
  accepting requests.
- Use HTTPS for the public UI/API and restrict administration of hosting
  resources. This academic prototype has no authentication or authorization.

## Deployment verification checklist

- [ ] Confirm cloud runtime supports Python 3.13 and the locked libraries.
- [ ] Set `VITE_API_BASE_URL` to the deployed API origin and rebuild the UI.
- [ ] Set the exact production frontend origin in the API CORS allowlist.
- [ ] Confirm all three model artifacts are packaged and the API starts.
- [ ] Check `/health`, `/schema`, valid synthetic prediction, and invalid input.
- [ ] Check the deployed frontend displays the actual API response and
  disclaimer, and handles API errors.
- [ ] Confirm HTTPS, logging, and data-retention behavior.
- [ ] Record real deployment URLs and evidence only after the deployment has
  been completed and verified.

## Limitations

The application is an educational classification of a historical U.S. survey
label, not a medical product. It has no clinical validation, no user accounts,
no patient-history storage, no authentication, and no production monitoring.
The existing final test metrics are limited by full-dataset EDA before the
split. Deployment does not remove these research limitations or establish
clinical suitability.
