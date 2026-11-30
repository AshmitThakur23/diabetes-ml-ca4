# Survey Signals frontend

Responsive React + TypeScript interface for the Diabetes ML CA4 academic project. The form
loads its feature definitions from the FastAPI `/schema` endpoint and sends completed values
only to the local `/predict` API. It does not calculate predictions in the browser, save form
values, or retain prediction history.

## Run locally

Use two terminals from the project root (`diabetes-ml-ca4`).

**Terminal 1 — backend**

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — frontend**

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

Open <http://localhost:5173>. The default API URL is `http://127.0.0.1:8000`; to override
it, copy `.env.example` to `.env.local`, edit `VITE_API_BASE_URL`, and restart Vite. The
backend CORS policy allows the local Vite origin `http://localhost:5173`.

## Build and lint

```powershell
npm ci
npm run build
npm run lint
```

## Local integration checklist

1. Start the backend and confirm `http://127.0.0.1:8000/health` reports `model_loaded: true`.
2. Start Vite and confirm the page shows **Local model ready** and all required features from
   `/schema`, without target or identifier fields.
3. Submit the clearly labelled synthetic example and check that the displayed class,
   probability estimates, model name and threshold match the actual `/predict` response.
4. Reset the form; submit it empty to check required-field feedback.
5. Stop the backend and reload the page to confirm the connection error and retry action.

The persisted disclaimer explains that this is a survey-data educational demonstration, not
medical advice or a diagnosis. Do not enter real personal health information.
