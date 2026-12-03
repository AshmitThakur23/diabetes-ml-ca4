# Diabetes-Related Health Status Classification Using Machine Learning

## Abstract

This project evaluates Scikit-learn models for classifying the binary
`Diabetes_binary` label in the UCI CDC Diabetes Health Indicators dataset. The
workflow includes data-quality checks, exploratory data analysis, a stratified
train/validation/test split, training-fitted preprocessing, a baseline,
standalone classifiers, cross-validation, randomized hyperparameter search,
four ensemble methods, feature importance, validation error analysis, model
selection, a saved pipeline, a FastAPI service, and a React frontend.

The selected model is a fitted preprocessing pipeline with a Random Forest
classifier. On the fixed test partition, at the validation-selected threshold
of `0.61`, it achieved accuracy `0.798618`, balanced accuracy `0.725487`,
precision `0.368527`, recall `0.624104`, F1 `0.463413`, ROC-AUC `0.826664`,
and average precision `0.424414`. These are measured outputs, but the
notebook creates the fixed stratified split before data-value quality
summaries and EDA, fits the selector and model on training rows, and uses
validation rows for comparisons and threshold selection. The test partition
is evaluated once after model and threshold lock. It remains an internal U.S.
survey holdout, not external or clinical validation. This prototype is an
academic survey-label classifier, not a medical diagnosis or clinical tool.

## 1. Problem statement and objectives

The task is to compare supervised learning methods for classifying a
survey-derived binary label using health indicators, reported behaviors, and
demographic/socioeconomic survey categories. The intended output is a
reproducible academic demonstration of a data science workflow, not an
assessment of any individual's health.

Objectives:

1. Verify the source data, target meaning, schema, and data quality.
2. Compare a majority/prior baseline, four standalone algorithms, and four
   ensembles with metrics that account for class imbalance.
3. Use cross-validation and bounded hyperparameter searches on training data.
4. Explain model behavior and inspect validation errors without making causal
   or clinical claims.
5. Select and persist a complete inference pipeline, then expose it through a
   local API and functional frontend.
6. Document reproducibility, ethical limits, deployment steps, and known gaps.

## 2. Domain context and intended use

The label is based on a public-health survey dataset, not a clinical trial,
laboratory-confirmed diagnosis record, hospital EHR, or prospective follow-up
study. Input fields are survey indicators, categorical codes, and reported
counts. The application classifies the dataset's recorded label; it does not
identify disease in an individual, predict future disease, offer medical
advice, or produce a validated clinical risk score.

## 3. Dataset source, target, and features

The dataset was retrieved from the [UCI Machine Learning Repository entry for
CDC Diabetes Health Indicators, dataset 891](https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators)
using `ucimlrepo.fetch_ucirepo(id=891)`.

The target is `Diabetes_binary`:

- `0`: no diabetes
- `1`: prediabetes or diabetes

Class 1 must not be described as diabetes only.

### Input feature groups

The source contains 21 model features. The separate `ID` field is excluded
from the model, as is the target.

| Group | Features and source meaning |
|---|---|
| Binary survey indicators (14) | `HighBP` (high blood pressure), `HighChol` (high cholesterol), `CholCheck` (cholesterol check in the prior five years), `Smoker` (100 or more lifetime cigarettes), `Stroke` (ever told of stroke), `HeartDiseaseorAttack` (coronary heart disease or myocardial infarction), `PhysActivity` (activity in the prior 30 days, excluding work), `Fruits` and `Veggies` (daily consumption indicators), `HvyAlcoholConsump` (source-coded heavy consumption), `AnyHealthcare` (health-care coverage), `NoDocbcCost` (could not see a doctor due to cost in prior 12 months), `DiffWalk` (serious difficulty walking/climbing stairs), and `Sex` (source code). Each is coded 0/1 as described by the UCI feature metadata. |
| Ordinal survey codes (4) | `GenHlth` (self-rated general health, 1 excellent through 5 poor); `Age` (13 age categories, not exact age); `Education` (six ordered education levels); `Income` (eight ordered income categories). Codes are categories, not continuous measurements. |
| Numeric/count fields (3) | `BMI` (survey dataset's body-mass-index value), `MentHlth` (number of days in the prior 30 days mental health was not good), and `PhysHlth` (number of days in the prior 30 days physical health was not good). The observed count ranges are dataset descriptors, not clinical cutoffs. |

Exact field names, allowed codes, UCI descriptions, feature order, and
validation rules are persisted in `models/feature_schema.json`.

## 4. Data quality and cleaning

The verified UCI extract contains **253,680 rows and 23 columns**: one
identifier, 21 candidate features, and one target. The fixed split reserves
177,576 rows for training. Data-value quality checks below are performed on
that training partition only; source-row count and column count come from the
verified file and retrieval metadata.

| Check | Result |
|---|---:|
| Source rows recorded in metadata | 253,680 |
| Training rows before checks | 177,576 |
| Training rows after checks | 177,576 |
| Training rows removed | 0 |
| Missing cells in training rows | 0 |
| Duplicate full training rows including IDs | 0 |
| Duplicate training feature/target rows after excluding IDs | 14,391 |
| Training class 0 | 152,834 |
| Training class 1 | 24,742 |

Repeated training feature/target combinations were reported rather than
silently deleted; identical encoded profiles do not establish duplicate
people. No training rows were removed. Imputers remain in the preprocessing
pipelines as safeguards for inference. The separate `ID` is preserved only
for source auditing and excluded from all model inputs.

## 5. Exploratory data analysis

The training class distribution is imbalanced: class 0 is **86.07%** and class
1 is **13.93%**. This makes accuracy alone insufficient: the prior
`DummyClassifier` obtains about `0.8607` accuracy while class-1 recall is
`0.0`. These are training-sample shares, not population prevalence.

The notebook includes target distribution, binary indicator frequencies,
health-category comparisons, BMI summaries, feature/target association
summaries, and other quality/feature-range plots. The largest absolute
Spearman associations with the binary target were:

| Feature | Spearman rho |
|---|---:|
| `GenHlth` | 0.2872 |
| `HighBP` | 0.2642 |
| `BMI` | 0.2278 |

In the training rows, the median BMI values were 27 (IQR 24–31) for class 0
and 31 (IQR 27–36) for class 1. These are descriptive associations and
distributions, not causal effects or individual-level medical interpretations.

![Dataset target distribution](../artifacts/figures/01_target_distribution.png)

**Leakage control:** the stratified split is created immediately after raw
schema checks and before feature-value quality summaries or target-oriented
EDA. The EDA tables and plots use training rows only. Validation rows are
reserved for comparison and selection; test values and labels are withheld
until the single final evaluation after the model and threshold are locked.

## 6. Preprocessing, split, and leakage controls

The project retained 21 source features and excluded the ID. A fixed
stratified split with seed `42` produced:

| Partition | Rows | Class 0 | Class 1 |
|---|---:|---:|---:|
| Train | 177,576 | 152,834 | 24,742 |
| Validation | 38,052 | 32,750 | 5,302 |
| Test | 38,052 | Withheld until final evaluation | Withheld until final evaluation |

Scale-sensitive pipelines used median imputation and scaling for numeric/count
features and most-frequent imputation plus one-hot encoding for binary and
ordinal features. Tree-oriented preprocessing imputed fields but retained
numeric codes rather than scaling or one-hot encoding them. All learned
transformations were fitted on training data within Scikit-learn pipelines.
The notebook checked split disjointness, train/validation class proportions,
feature order, training-only fitting, and validation transformation. The
test split's feature and target summaries are not used in model selection.

The final fitted model remains trained on the original training split;
validation data were used for model selection and threshold choice. The test
data were evaluated once after those decisions were locked. The test is an
internal holdout from this U.S. survey dataset and does not provide external
or clinical validation.

## 7. Feature engineering and selection

No derived feature was introduced: the source already supplies the survey
indicators, and no validated rule justified combining them. An embedded
`SelectFromModel` experiment was run using a Random Forest selector fitted on
training rows and a matching Random Forest evaluated on validation rows. At
the reference threshold 0.5:

| Candidate | Transformed inputs | Validation AP | ROC-AUC | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| All transformed inputs | 21 | 0.422227 | 0.824370 | 0.308415 | 0.774236 | 0.441113 |
| `SelectFromModel` top 12 | 12 | 0.418322 | 0.822316 | 0.307352 | 0.773482 | 0.439903 |

The capped selector did not improve the documented validation metrics, so the
all-feature policy was retained. The selected transformed inputs were BMI,
MentHlth, PhysHlth, HighBP, HighChol, HeartDiseaseorAttack, GenHlth, DiffWalk,
Sex, Age, Education, and Income. This selection used neither test features
nor test labels. The comparison and list are saved in
`artifacts/tables/feature_selection_validation_comparison.csv` and
`artifacts/tables/feature_selection_selected_features.csv`.

## 8. Models and evaluation method

The notebook fitted and evaluated the prior `DummyClassifier` baseline, four
standalone classifiers, and four ensemble approaches. Metrics include
accuracy, balanced accuracy, precision, recall, F1, ROC-AUC, average
precision, classification reports, and confusion matrices. Average precision
was emphasized because class 1 is the minority class.

Validation results below are from the model-comparison threshold (0.5); the
final Random Forest later uses a separately selected validation threshold of
0.61.

| Model | Validation AP | Validation F1 | Validation recall |
|---|---:|---:|---:|
| Prior Dummy | 0.139336 | 0.000000 | 0.000000 |
| Logistic Regression | 0.409850 | 0.235780 | 0.150886 |
| Decision Tree | 0.383204 | 0.264893 | 0.180309 |
| Gaussian Naive Bayes | 0.334677 | 0.413637 | 0.742550 |
| LinearSVC | 0.408379 | 0.130515 | 0.073369 |
| Random Forest | 0.422227 | 0.441113 | 0.774236 |
| AdaBoost | 0.399996 | 0.166185 | 0.097510 |
| Gradient Boosting | 0.406637 | 0.136849 | 0.077329 |
| Stacking Classifier | 0.414109 | 0.272396 | 0.183516 |

![Validation average-precision comparison](../artifacts/figures/all_models_validation_comparison.png)

The required ensemble set was executed: Random Forest, AdaBoost, Gradient
Boosting, and `StackingClassifier`. The stacking estimator used three base
pipelines, a three-fold internal stratified splitter, and Logistic Regression
as its final estimator.

## 9. Cross-validation and tuning

Five-fold `StratifiedKFold` cross-validation used training rows only and
average precision as the score. The final Random Forest obtained mean AP
`0.429057` with sample standard deviation `0.008691`. For comparison,
Logistic Regression obtained `0.415422 ± 0.009418`, LinearSVC
`0.413561 ± 0.008313`, Decision Tree `0.382458 ± 0.007300`, Gaussian Naive
Bayes `0.333645 ± 0.001944`, and the prior dummy `0.139332 ± 0.000014`.

Two six-candidate `RandomizedSearchCV` searches used five-fold training-only
CV:

- Logistic Regression best parameters: `C=0.6071989493441299`,
  `class_weight=None`; best CV AP `0.415429`. Validation AP changed from
  `0.409850` to `0.409926`.
- Gaussian Naive Bayes best `var_smoothing=5.061576888752309e-07`; best CV
  AP `0.333645`. Validation AP changed from `0.334677467` to
  `0.334677950`.

Neither tuned candidate materially improved validation AP. No test data were
used by either search.

## 10. Ensemble diversity

Prediction disagreement and error-indicator correlations were computed from
validation predictions. The largest observed disagreement was between the
prior dummy and Gaussian Naive Bayes: `13,734/38,052` rows, rate `0.3609`,
with error-indicator correlation `-0.0317`. Random Forest and Gradient
Boosting disagreed on `12,620/38,052` rows (rate `0.3317`); their error
correlation was approximately `0.0109`. These measures describe prediction
diversity and do not establish that combining models improves performance.

## 11. Explainability and feature importance

Random Forest mean-decrease-in-impurity and validation permutation importance
were calculated. Permutation importance used a reproducible 5,000-row
validation sample, five repeats, and average precision as the scoring metric.
The largest mean AP decreases after permutation were:

| Feature | Mean AP decrease |
|---|---:|
| `BMI` | 0.0833 |
| `GenHlth` | 0.0640 |
| `HighBP` | 0.0462 |
| `Age` | 0.0279 |
| `HighChol` | 0.0269 |

The corresponding impurity importance was highest for `GenHlth` (0.2423),
`HighBP` (0.2137), `BMI` (0.1450), `Age` (0.1050), and `HighChol` (0.0980).
SHAP was not installed or run; the notebook retains model-based and
permutation importance rather than adding an unneeded dependency.

![Random Forest feature importance](../artifacts/figures/random_forest_feature_importance.png)

Importance measures describe how the fitted model uses its input features;
they do **not** show that any feature causes diabetes or prediabetes. No
feature was removed based on test-set importance.

## 12. Error analysis and threshold choice

The selected threshold was `0.61`, chosen by maximizing validation F1 over a
0.05–0.95 threshold grid, with ties resolved toward 0.5. It is not clinically
validated. On validation:

| Threshold | Precision | Recall | F1 | TN | FP | FN | TP |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.50 reference | 0.308415 | 0.774236 | 0.441113 | 23,545 | 9,205 | 1,197 | 4,105 |
| 0.61 selected | 0.370488 | 0.636929 | 0.468475 | 27,012 | 5,738 | 1,925 | 3,377 |

![Validation threshold trade-off](../artifacts/figures/random_forest_validation_threshold_tradeoff.png)

Raising the threshold improved precision and F1 but reduced recall. This
illustrates the classification trade-off and is not a medical operating
recommendation.

Validation error tables include false-positive/false-negative profiles and
feature slices by selected survey codes, with minimum group-size rules.
Observed subgroup differences are descriptive, not causal. Some groups have
limited positive-class support, so rates can be unstable and are not evidence
of fairness or unfairness. The overall class imbalance and threshold policy
also affect the error counts.

## 13. Final model selection and test results

The Random Forest was selected using training-CV and validation evidence, not
the final test score. It had the highest validation AP among the evaluated
models (`0.422227`) and the highest listed training-CV mean AP
(`0.429057 ± 0.008691`). It offered a useful validation precision/recall
trade-off after selecting a threshold, supports genuine `predict_proba`, and
has model-based plus permutation explanations. The model uses 100 trees,
maximum depth 14, minimum leaf size 50, balanced subsampling weights, and
two CPU workers. Runtime was not benchmarked. This choice is a reasonable
educational balance, not a clinical recommendation.

After model and threshold selection were locked, the notebook evaluated the
test partition once:

| Metric | Test result |
|---|---:|
| Threshold | 0.61 |
| Accuracy | 0.798618 |
| Balanced accuracy | 0.725487 |
| Precision | 0.368527 |
| Recall | 0.624104 |
| F1 | 0.463413 |
| ROC-AUC | 0.826664 |
| Average precision | 0.424414 |
| Confusion counts (TN, FP, FN, TP) | (27,080, 5,670, 1,993, 3,309) |

![Final locked-model test confusion matrix](../artifacts/figures/final_test_confusion_matrix.png)

No model change was made after these results. The test set was not used for
EDA, feature selection, tuning, model selection, or threshold setting. It
remains an internal holdout from historical U.S. survey data and must not be
described as expected real-world, clinical, or external performance.

## 14. Pipeline persistence and inference schema

`models/model_pipeline.joblib` contains the complete fitted preprocessing
pipeline and Random Forest estimator. `models/model_metadata.json` records
the model, target labels, feature order, threshold, seed, source, versions,
training/CV/validation/test metrics, and the holdout caveat.
`models/feature_schema.json` stores 21 feature descriptions, types, allowed
codes/rules, and order. Metadata records the training-only selector
comparison, actual validation/CV/test metrics, and the internal-holdout
limitation. The reload verification reports matching probabilities and
thresholded predictions, matching schema order, and no stored raw probe
values or ID.

## 15. Backend and frontend

The FastAPI application loads the saved pipeline once at startup and exposes
`GET /health`, `GET /schema`, and `POST /predict`. It validates required and
extra fields, type, finiteness, and allowed binary/ordinal codes; builds the
input DataFrame in the persisted feature order; and uses the saved model
without retraining. The response includes the class label, actual model
probabilities, threshold, model/version information, and a non-diagnostic
disclaimer. CORS is restricted to the local frontend origin.

After the final notebook rerun, the current TestClient check returned:

- `/health`: `status=ok`, `model_loaded=true`, model `Random Forest`.
- `/schema`: 21 features; no target or ID field.
- Synthetic `/predict`: HTTP 200; class `0` (`No diabetes`); probabilities
  `0.9030364597421062` for class 0 and `0.09696354025789365` for class 1;
  threshold `0.61`. The probabilities sum to approximately 1.

The React/TypeScript/Vite frontend obtains field definitions from `/schema`,
sends requests to `/predict`, and renders actual backend results. It has
required-field and value feedback, loading and error states, reset behavior,
and a persistent academic/non-diagnostic disclaimer. A previously completed
browser smoke test at `http://localhost:5173` fetched all 21 feature
definitions, submitted the labelled synthetic example, matched its displayed
class/probabilities to a direct API request within floating-point rounding,
and showed a field-level error for `MentHlth=31`. That browser walk-through
was not repeated after this final notebook/model-artifact regeneration; the
frontend source itself was unchanged. API-offline behavior was not retested.
No frontend automated test runner is configured.

## 16. Test and build results

| Check | Actual result |
|---|---|
| Notebook clean-kernel execution | 35/35 code cells; no exceptions |
| Backend pytest | 27 passed; one Starlette/httpx deprecation warning |
| Python dependency consistency | `pip check`: no broken requirements |
| Frontend lockfile install | `npm ci`: succeeded; zero vulnerabilities reported |
| Frontend lint | `npm run lint`: succeeded |
| Frontend production build | `npm run build`: succeeded |
| Browser-to-API smoke test | Synthetic UI submission matched direct API output within floating-point rounding; `MentHlth=31` rejected in the UI |
| Browser API-offline handling | Not retested after the numeric-validation changes |
| PDF/DOCX export | Not generated or inspected; the deliverable is Markdown. Microsoft Word is installed, but no non-interactive Markdown-to-PDF/DOCX conversion workflow was available in this audit |

## 17. Reproducibility and project architecture

The project uses fixed seed `42`, a checked-in notebook with saved outputs,
CSV artifacts for metrics and analysis, a pinned direct Python
`requirements.txt`, a full tested environment `requirements-lock.txt`, and
`frontend/package-lock.json`. The complete setup and commands are in the root
`README.md`.

Main components:

- `notebooks/final_ml_project.ipynb`: end-to-end experiment and report.
- `dataset/`: UCI downloader, source metadata, and acquired raw dataset.
- `artifacts/figures/` and `artifacts/tables/`: 16 visualizations, 45 CSV
  tables, plus JSON/text reports.
- `models/`: fitted pipeline, metadata, feature schema, reload verification.
- `backend/`: FastAPI app and pytest suite.
- `frontend/`: React/Vite user interface.
- `docs/`: rubric traceability and unexecuted deployment guide.

## 18. Deployment information

No deployment was performed. Render has not been used. `docs/DEPLOYMENT.md`
recommends a Render static frontend plus Python ASGI backend for a student
demo, documents an Azure alternative, and records the model-artifact,
`VITE_API_BASE_URL`, exact-origin CORS, and verification requirements. No
cloud URLs or live status are claimed.

## 19. Limitations, ethics, fairness, and privacy

- The dataset represents historical U.S. survey responses and may include
  self-reported information. It may not generalize to Indian patients, other
  populations, clinical settings, or later periods.
- The label combines prediabetes and diabetes in class 1. Survey encoding is
  not equivalent to a clinical diagnosis.
- The final test partition is an internal holdout from historical U.S. survey
  data, not an external or clinical validation set.
- Class imbalance, low positive-class precision, selected threshold, and
  subgroup sample sizes affect error interpretation.
- Age, sex, and other demographic slices are descriptive only. No causal
  conclusions or fairness certification are established.
- Feature importance is not causation. The threshold is not clinically
  validated.
- The API does not persist requests or log submitted feature values. The UI
  sends inputs only to the configured API and does not retain them. Do not
  submit real personal health information.
- There is no authentication, authorization, clinical oversight, monitoring,
  or deployment validation. The app must not be used for screening, diagnosis,
  treatment, or clinical decisions.

## 20. Future work

1. Evaluate on a genuinely external or newly collected holdout when an
   appropriate, ethically sourced dataset is available.
2. Repeat the interactive browser/API integration after numeric validation
   changes; add automated browser-level tests if required.
3. Export the report to PDF/DOCX if the professor requires a formatted
   document submission, then inspect the rendered output.
4. Consider calibration and fairness analyses only with a documented
   research question, appropriate data, and no clinical claims.
5. Perform deployment only after runtime, privacy, security, and hosting
   requirements are approved; record real deployment evidence.

## Conclusion

The project provides a reproducible, executed ML notebook, a verified saved
pipeline, a tested FastAPI service, and a React frontend connected to actual
model predictions. The latest measured test scores and software checks are
documented. The project is **not fully complete against the strictest CA4
interpretation** until the full-data EDA leakage limitation is addressed with
a clean research split and an actual feature engineering/selection experiment
is added if required by the instructor.

## References

1. CDC Diabetes Health Indicators [Dataset]. (2017). UCI Machine Learning
   Repository. https://doi.org/10.24432/C53919.
2. UCI Machine Learning Repository. CDC Diabetes Health Indicators, dataset
   891. https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators.
   Retrieved 2026-11-30 using `ucimlrepo` (`fetch_ucirepo(id=891)`).
3. Python Software Foundation. Python 3.13 documentation.
   https://docs.python.org/3.13/.
4. McKinney, W. pandas documentation. https://pandas.pydata.org/docs/.
5. Harris, C. R., et al. (2020). Array programming with NumPy. *Nature*,
   585, 357–362. https://doi.org/10.1038/s41586-020-2649-2.
6. Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python.
   *Journal of Machine Learning Research*, 12, 2825–2830.
   https://jmlr.org/papers/v12/pedregosa11a.html.
7. FastAPI documentation. https://fastapi.tiangolo.com/.
8. React documentation. https://react.dev/.
9. Vite documentation. https://vite.dev/.

## Tested software versions

Python `3.13.7`; NumPy `2.5.5`; pandas `3.1.1`; Matplotlib `3.11.2`;
Seaborn `0.13.2`; Scikit-learn `1.9.1`; joblib `1.6.0`;
`ucimlrepo` `0.0.7`; FastAPI `0.165.0`; Pydantic `2.14.4`; Uvicorn `0.55.0`;
HTTPX `0.29.0`; pytest `8.4.2`; React `19.3.1`; TypeScript `7.0.2`;
Vite `8.4.0`.
