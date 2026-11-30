# CA4 Rubric Traceability Audit

This table was checked against the executed notebook, current model artifacts,
API source/tests, frontend source/build, and saved experiment outputs. `PASS`
means there is direct evidence for the stated requirement; `PARTIAL` records a
specific limitation rather than implying full completion.

| Requirement | Evidence file/section | Verification method | Status | Corrective action |
|---|---|---|---|---|
| Project definition and objective | `README.md`; notebook introduction | Read objective, target, and intended academic use | PASS | None |
| Real-world dataset source, target, citation, and feature descriptions | `dataset/README.md`; notebook data-source/feature sections; `models/feature_schema.json` | Compared source URL, target labels, 21 feature records, and UCI descriptions | PASS | None |
| Data quality checks and row counts before/after cleaning | Notebook data-quality section; `artifacts/tables/dataset_quality_summary.csv`; UCI metadata JSON | Confirmed 253,680 rows before/after checks, zero removed, zero missing cells, 23 raw columns, 21 model features | PASS | None; retain the duplicate-response caveat in interpretation |
| Meaningful EDA visualizations and written interpretations | Notebook EDA; `artifacts/figures/`; `artifacts/tables/` | Inspected plots, target distribution, group summaries, associations, and accompanying interpretation | PASS | Interpret findings as descriptive, not causal |
| Valid notebook, useful outputs, and clean-kernel execution | `notebooks/final_ml_project.ipynb` | Validated notebook JSON; confirmed 95 cells, 33/33 executed code cells, no saved exceptions, sequential fresh-kernel run | PASS | Re-run after any notebook edit |
| Preprocessing and train/validation/test split | Notebook preprocessing/split sections; `artifacts/tables/leakage_validation_checks.csv` | Checked split sizes, stratification, feature order, and training-only preprocessing fit | PASS | None for the executed pipeline |
| Strictly untouched test data for the entire research workflow | Notebook EDA occurs before split; `models/model_metadata.json` holdout caveat | Reviewed notebook order and metadata: full-data EDA included rows later assigned to test | PARTIAL | Redo EDA after establishing the split and report a genuinely untouched test result; do not call the current test score unbiased |
| Feature engineering/selection experiment with explanation | Notebook feature-engineering section; `artifacts/tables/feature_grouping.csv` | Confirmed source columns are retained and transformed, but no derived features or feature-selection experiment is run | PARTIAL | Add a training-only feature engineering/selection comparison and evaluate on validation; do not use the current test set to choose features |
| Baseline model | `artifacts/tables/standalone_model_comparison_validation.csv`; notebook baseline section | Confirmed prior `DummyClassifier` executed; validation class-1 recall is 0 and AP is 0.139336 | PASS | None |
| At least four standalone ML algorithms | Notebook standalone comparison; `artifacts/tables/standalone_model_comparison_validation.csv` | Confirmed Logistic Regression, Decision Tree, Gaussian Naive Bayes, and LinearSVC fitted and evaluated | PASS | None |
| Suitable metrics and model comparison | Notebook comparison sections; `artifacts/tables/all_model_comparison_validation.csv` | Inspected accuracy, balanced accuracy, precision, recall, F1, ROC-AUC, AP, reports, and confusion matrices | PASS | Keep minority-class limitations visible |
| Cross-validation | `artifacts/tables/training_cv_summary.csv`; `artifacts/tables/random_forest_training_cv.csv` | Confirmed five-fold stratified training-only CV for standalone models and final Random Forest | PASS | None |
| GridSearchCV or RandomizedSearchCV | Notebook tuning section; `artifacts/tables/randomized_search_cv_results.csv`; `artifacts/tables/randomized_search_best_params.csv` | Confirmed two six-candidate randomized searches, each using training-only CV | PASS | None |
| Four ensembles: Random Forest, two boosting methods, and Voting/Stacking/Blending | Notebook ensemble section; `artifacts/tables/ensemble_comparison_validation.csv`; `artifacts/tables/ensemble_fit_configurations.csv` | Confirmed Random Forest, AdaBoost, Gradient Boosting, and StackingClassifier executed | PASS | None |
| Model diversity analysis | Notebook diversity section; `artifacts/tables/validation_pairwise_model_diversity.csv` | Confirmed validation-only prediction disagreement and error-indicator correlations | PASS | Interpret disagreement as diversity, not evidence that an ensemble improves |
| Explainability/feature importance | Notebook explainability section; `artifacts/tables/random_forest_impurity_importance.csv`; `artifacts/tables/random_forest_permutation_importance_validation.csv` | Confirmed impurity and five-repeat permutation importance on a reproducible 5,000-row validation sample; SHAP limitation documented | PASS | No causal or clinical claims |
| Error analysis | Notebook error-analysis section; `artifacts/tables/random_forest_validation_error_slices.csv`; `artifacts/figures/` | Confirmed validation false-positive/false-negative profiles, threshold comparison, confusion matrix, and adequately sized feature slices | PASS | Keep subgroup results descriptive and discuss uncertainty |
| Evidence-based final model selection | Notebook selection section; metadata CV/validation results | Checked training-CV stability, validation AP/precision/recall/F1, threshold trade-off, explainability, and model size/complexity rationale | PASS | Do not revise selection based on current test results |
| Complete preprocessing/model persistence and reload verification | `models/model_pipeline.joblib`; `models/model_metadata.json`; `models/feature_schema.json`; `models/reload_verification.json` | Loaded pipeline; confirmed preprocessor + Random Forest, 21-feature order agreement, matching reload predictions/probabilities, and no saved probe inputs | PASS | Preserve matching Scikit-learn version and artifacts together |
| Backend `/health` and `/predict`; saved model is loaded, not retrained | `backend/app.py`; `backend/tests/test_app.py` | Ran current TestClient endpoints; verified startup loading, synthetic HTTP 200 response, and tests asserting no training call | PASS | None |
| API input validation and privacy safeguards | `backend/app.py`; backend tests | Confirmed required/extra/type/category/finiteness checks, exact DataFrame order, local-only CORS, and no feature-value logging | PASS | Change CORS to one exact origin before any deployment |
| Functional frontend using actual API/model outputs | `frontend/src/`; `frontend/README.md` | Prior local browser integration exercised `/schema`, valid `/predict`, empty/invalid form, offline/retry, and responsive layout; current API was rechecked after model regeneration | PASS | No automated frontend test runner is configured |
| End-to-end integration and error handling | Frontend integration checklist; actual TestClient output | Verified schema-to-form and actual API result flow in the local browser; confirmed latest API response, finite probabilities, and error handling | PASS | Add browser automation if the course requires automated UI tests |
| Deployment information and reproducibility | `docs/DEPLOYMENT.md`; root README; Python/npm lockfiles | Reviewed exact local commands, environment variables, artifact requirements, CORS instructions, and explicit non-deployment status | PASS | Deployment itself was intentionally not performed |
| README, requirements, and technical report | `README.md`; `requirements.txt`; `requirements-lock.txt`; `reports/CA4_Final_Project_Report.md` | Checked documented setup/run/test steps and report against measured outputs | PASS | Keep generated results synchronized if experiments change |
| No hard-coded secrets or machine-specific application paths | Backend/frontend/dataset source; `.gitignore`; `.env.example` | Searched application source for credential patterns and absolute Windows paths; none found in application code | PASS | Recheck before any repository publication |
| Git status and publication | Workspace root | `git status` unavailable because this directory is not a Git repository; no commit/push performed | PARTIAL | Initialize or use the intended repository if tracked-file status is required |

## Audit conclusion

The notebook, saved pipeline, API, React client, automated backend suite, and
documentation are present and have direct verification evidence. The overall
CA4 result is **not fully complete** because (1) full-dataset EDA preceded the
split, weakening test-set independence, and (2) no actual feature engineering
or feature-selection experiment was performed. These two items are the
substantive corrective actions before claiming a fully leakage-controlled,
feature-engineering-complete submission.
