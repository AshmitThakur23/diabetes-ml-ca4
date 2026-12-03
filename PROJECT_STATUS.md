# CA4 Project Status

## Project summary

- **Project:** Academic classification of the UCI `Diabetes_binary` survey label.
- **Target meaning:** `0` = no diabetes; `1` = prediabetes or diabetes.
- **Selected model:** Saved preprocessing pipeline plus Random Forest;
  validation-selected threshold `0.61`.
- **Intended use:** Educational demonstration only; not a diagnosis, medical
  advice, clinical risk score, or prediction of future disease.
- **Deployment:** Not deployed. Render and Azure hosting have not been used.
- **Git:** Changes from this work are local and uncommitted; nothing was pushed.

## Completed and verified

- [x] Notebook now creates the fixed stratified 70/15/15 split before
  data-value quality summaries and EDA. Those summaries use the training
  partition; test values and labels are reserved for the final locked-model
  evaluation.
- [x] Full notebook executed from a fresh kernel: **99 cells, 35/35 code
  cells executed, zero exceptions**.
- [x] Training-only embedded feature-selection comparison completed. All
  transformed inputs: validation AP `0.422227`, ROC-AUC `0.824370`, F1
  `0.441113` at threshold 0.5. Capped top-12 selector: AP `0.418322`,
  ROC-AUC `0.822316`, F1 `0.439903`. All features were retained based on
  validation evidence; test data were not used for this decision.
- [x] Four ensemble approaches, standalone models, baseline, training-only
  cross-validation, randomized search, model diversity, explainability, and
  validation error analysis remain in the executed notebook.
- [x] Final Random Forest and threshold were locked before the single test
  evaluation. Test results are stored in the notebook and metadata; this is an
  internal U.S. survey holdout, not external or clinical validation.
- [x] Complete fitted pipeline, versioned schema, model metadata, feature
  selection evidence, and reload-equivalence result saved under `models/` and
  `artifacts/`.
- [x] Backend tests: **27 passed**, with one upstream Starlette/httpx
  deprecation warning.
- [x] Frontend `npm run lint` and `npm run build` passed.
- [x] A prior browser/API smoke test verified real schema fields and
  model-backed output. API-offline/retry behavior has not been rechecked in a
  browser after the numeric-domain validation update.
- [x] README, final report, rubric traceability, and deployment guide refreshed
  for the split-first notebook results.

## Final locked test metrics

Threshold `0.61`: accuracy `0.798618`, balanced accuracy `0.725487`,
precision `0.368527`, recall `0.624104`, F1 `0.463413`, ROC-AUC `0.826664`,
and average precision `0.424414`. Confusion counts (TN, FP, FN, TP):
`27,080`, `5,670`, `1,993`, `3,309`.

The test partition was withheld from data-value EDA, feature selection,
preprocessing fitting, tuning, model selection, and threshold selection. It
was evaluated once after model and threshold lock. The reported result is not
external validation and does not establish clinical suitability.

## Remaining work and limitations

- [ ] **Report format:** the technical report is Markdown. Generate and inspect
  a PDF/DOCX only if the professor requires that format.
- [ ] **Browser resilience check:** verify API-offline/retry behavior in the
  current UI; there is no automated frontend browser test runner configured.
- [ ] **Optional live hosting:** deployment instructions are documented, but
  no public deployment exists. If a hosted URL is required, choose a host,
  configure production CORS and frontend API URL, then verify the deployed
  endpoints and UI. Render has not been configured or used.
- [ ] **Publication:** review local changes and explicitly authorize any
  commit or push before publishing them.

## Run and verify

From the project root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3600 .\notebooks\final_ml_project.ipynb
.\.venv\Scripts\python.exe -m pytest .\backend\tests -q
Set-Location .\frontend
npm run lint
npm run build
```

For data retrieval, environment setup, and local app start commands, see
`README.md`. For per-requirement evidence, see
`docs/CA4_RUBRIC_TRACEABILITY.md`.
