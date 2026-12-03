# Deployment Guide (Not Executed)

**No hosting platform has been used.** The app has not been deployed to
Render, Azure, or another provider; no cloud resources or public URLs exist.
This guide is a deployment plan only.

## Recommended student-demo option: Render

For a straightforward course demonstration, use one Render **Web Service**
for FastAPI and one Render **Static Site** for the Vite build. This is a
recommendation, not a configured or tested deployment. Verify current Render
runtime availability, pricing, and plan limits before creating services.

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
   `VITE_API_BASE_URL` to the actual API URL in the static site's build
   environment.
5. Before deployment, configure the backend CORS allowlist for the exact
   static-site HTTPS origin, then redeploy the backend and test browser
   preflight and requests. The current backend allows only the local
   development origin; do not use a wildcard.
6. Verify `/health`, `/schema`, valid synthetic `/predict`, invalid-input
   rejection, and the UI's displayed response. Record URLs only after these
   checks pass.

There is no `render.yaml` or Render-specific configuration in this repository.
Do not submit placeholder URLs as deployment evidence.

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
