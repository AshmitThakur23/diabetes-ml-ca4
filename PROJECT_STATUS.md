# CA4 Project Status

## Project summary

- **Project:** Diabetes-related health status classification (academic prototype).
- **Dataset:** UCI CDC Diabetes Health Indicators, dataset 891.
- **Target:** `Diabetes_binary`; `0` = no diabetes; `1` = prediabetes or
  diabetes.
- **Model:** fitted preprocessing pipeline plus Random Forest; threshold `0.61`.
- **Interpretation:** survey-label classification only; not a diagnosis,
  medical advice, clinical risk score, or prediction of future disease.
- **Deployment:** not deployed.
- **Git:** the workspace directory is not a Git repository, so a Git status
  could not be collected. No commit or push was attempted.

## Completed and verified

- [x] Official UCI dataset source, target definition, data-quality checks, and
  dataset citation documented.
- [x] Notebook is valid and executes from a fresh kernel: **95 cells, 33 code
  cells, all 33 executed, zero saved cell exceptions**.
- [x] EDA figures and interpretations; raw respondent-level row displays were
  removed from the notebook output.
- [x] Stratified train/validation/test split, training-fitted preprocessing,
  standalone classifiers, training-only 5-fold CV, and two bounded
  `RandomizedSearchCV` runs.
- [x] Baseline and four ensembles executed: Random Forest, AdaBoost, Gradient
  Boosting, and Stacking.
- [x] Validation-only permutation importance, model diversity, validation
  error slices, threshold selection, and final model rationale documented.
- [x] Complete 21-feature preprocessing + Random Forest pipeline saved at
  `models/model_pipeline.joblib`; metadata, feature schema, and reload
  verification match.
- [x] FastAPI `/health`, `/schema`, and `/predict` exercised against the current
  saved model. A synthetic request returned HTTP 200 and finite probabilities
  summing to 1.
- [x] Backend tests: **18 passed**, one upstream Starlette/httpx deprecation
  warning.
- [x] Frontend dependencies installed reproducibly using `npm ci`; lint and
  production build passed. npm reported zero vulnerabilities.
- [x] Manual local frontend/API integration and error-state checks were
  previously exercised; this project has no automated frontend test script.
- [x] Final report, rubric traceability, deployment guide, root README, and
  pinned Python dependency manifests added or updated.
- [x] No live deployment, commit, or push performed.

## Actual final test-set results

The locked model was evaluated at threshold `0.61`: accuracy `0.798618`,
balanced accuracy `0.725487`, precision `0.368527`, recall `0.624104`, F1
`0.463413`, ROC-AUC `0.826664`, and average precision `0.424414`. Confusion
counts (TN, FP, FN, TP): `27,080`, `5,670`, `1,993`, `3,309`.

These are actual saved outputs, but **not a pristine blind-holdout estimate**:
EDA inspected the full dataset before the split, including rows later assigned
to test. The test data were not used for tuning, threshold selection, or model
selection; the earlier EDA still weakens the independence of the final score.

## Remaining work / partial requirements

- [ ] **Leakage limitation:** redo the research split before EDA, keep a truly
  untouched test partition, then re-run selection and final evaluation. Do not
  describe the current test metrics as unbiased or external performance.
- [ ] **Feature engineering/selection:** no new derived feature or feature
  selection experiment was performed. Add a training-only, validation-
  evaluated experiment if the instructor expects an actual method rather than
  an explained decision to retain source features.
- [ ] **Optional PDF:** no PDF was generated because no suitable PDF generation
  tool/library was available in the existing environment. The Markdown report
  is complete.
- [ ] **Optional deployment:** deployment instructions are documented, but
  no resources were provisioned and no public URL exists.
- [ ] **Git audit:** initialize/use a Git repository if a formal tracked-file
  status is required; the current directory is not a repository.

## Run and verify

From the project root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest .\backend\tests -q
Set-Location .\frontend
npm ci
npm run lint
npm run build
```

For notebook execution, environment setup, backend/frontend commands, and
dataset retrieval, see `README.md`. For per-requirement evidence and
corrective actions, see `docs/CA4_RUBRIC_TRACEABILITY.md`.
