# Deployment Guide

## Current Render deployment

The app currently runs as two Render services:

- Frontend Static Site: <https://diabetes-ml-ca4-1o.onrender.com>
- Backend Web Service: <https://diabetes-ml-ca4.onrender.com>

The backend `/health` endpoint and the frontend-origin CORS preflight have
been verified. This repository has no `render.yaml`; service settings are
managed in the Render dashboard. The steps below describe the architecture
and checks to use when reproducing or updating the deployment.

## Render service configuration

1. Connect the GitHub repository and create a Python web service from the
   repository root.
2. Set the build command to install `requirements-lock.txt` and the start
   command to bind to the provider's `PORT`, for example:

   ```sh
   # Build command
   python -m pip install -r requirements-lock.txt

   # Start command
   python -m uvicorn backend.app:app --host 0.0.0.0 --port "${PORT:-8000}"
   ```

3. Keep `models/model_pipeline.joblib`, `models/model_metadata.json`, and
   `models/feature_schema.json` alongside the backend at the paths expected by
   `backend/app.py`. These tracked inference artifacts are required at startup;
   the API does not train a model.
4. Create a Static Site with `frontend/` as the root directory, build using
   `npm ci && npm run build`, and publish `dist/`. Set
   `VITE_API_BASE_URL` to `https://diabetes-ml-ca4.onrender.com` in the
   static site's build environment.
5. Before deployment, configure the backend CORS allowlist for the exact
   static-site HTTPS origin, then redeploy the backend and test browser
   preflight and requests. The current production origin is
   `https://diabetes-ml-ca4-1o.onrender.com`; do not use a wildcard.
6. Verify `/health`, `/schema`, valid synthetic `/predict`, invalid-input
   rejection, and the UI's displayed response. Record URLs only after these
   checks pass.

There is no `render.yaml` or Render-specific configuration in this repository.
Check the Render dashboard for current build settings and service status.

## Azure alternative

The same architecture can use Azure Static Web Apps for the frontend and
Azure App Service for Python or a container-based service for the API.
Configure the frontend build-time `VITE_API_BASE_URL`, update the exact-origin
CORS allowlist, package the three matching model artifacts, and run the same
endpoint and UI verification checklist. No Azure resource has been created.

## Runtime and model compatibility

Before choosing a managed runtime, verify that it supports the tested Python
version and the pinned dependency set. The model was saved with
Python `3.13.7` and Scikit-learn `1.9.1`; load only trusted model artifacts
produced by this project.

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

The production frontend has a guarded fallback to the paired Render API when
`VITE_API_BASE_URL` is empty, points to the frontend itself, or points to a
loopback address. It displays a configuration warning when using that fallback.
Treat the warning as a deployment misconfiguration and correct the Static
Site's build-time variable; the fallback prevents a same-origin 404 but is not
a substitute for verified service configuration.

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
The test partition is an internal survey holdout, not external or clinical
validation. Deployment does not remove these research limitations or
establish clinical suitability.
