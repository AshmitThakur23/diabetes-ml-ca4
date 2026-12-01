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
- **Git:** on `main` tracking `origin/main`; audit changes are uncommitted.
  No commit or push was made during this audit.

## Completed and verified

- [x] Official UCI dataset source, target definition, data-quality checks, and
  dataset citation documented.
- [x] Notebook was executed from a fresh kernel after the schema-generator
  fix: **95 cells, 33 code cells, all 33 executed, zero cell exceptions**.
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
- [x] FastAPI `/health`, `/schema`, and `/predict` exercised against the
  regenerated saved model. A schema-valid synthetic request returned HTTP
  200, finite probabilities summing to 1, and invalid numeric cases returned
  HTTP 422.
- [x] Backend tests: **27 passed**, one upstream Starlette/httpx deprecation
  warning.
- [x] Frontend dependencies installed reproducibly using `npm ci`; lint and
  production build passed. npm reported zero vulnerabilities.
- [x] Latest browser smoke test loaded the 21-field schema, submitted the UI's
  clearly labelled synthetic example, and matched its class and probability
  output to a direct API request within floating-point rounding. The UI showed
  a field error for `MentHlth=31`.
- [ ] API-offline/retry behavior was not rechecked after the latest
  numeric-domain changes; there is no automated browser test runner.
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
- [ ] **Browser integration:** open the frontend and verify a valid
  submission, a day-count boundary, rejected BMI/day-count values, and
  API-offline handling against the current backend. Valid synthetic submission
  and client rejection of `MentHlth=31` have now been verified; finish the
  remaining cases if full browser-level coverage is required.
- [ ] **Report format:** the technical report is Markdown. If the assessment
  requires a PDF/DOCX submission, export and inspect that required format.
- [ ] **Optional deployment:** deployment instructions are documented, but
  no resources were provisioned and no public URL exists.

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
