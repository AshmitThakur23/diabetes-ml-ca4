# Running the notebook in VS Code

Open `final_ml_project.ipynb` in VS Code. In the notebook toolbar, select the
Python interpreter at `../.venv/Scripts/python.exe` as the kernel. If VS Code
does not list it, run **Python: Select Interpreter** and choose the project
`.venv`, then reopen the notebook and select that kernel.

Run **Restart Kernel and Run All** for a fresh, top-to-bottom execution. The
notebook loads the verified local CSV under `../dataset/raw/`; it does not
download the dataset again. It writes exploratory, comparison, explainability,
threshold, subgroup, and final-evaluation outputs to `../artifacts/figures/`
and `../artifacts/tables/`. It writes the input schema and fitted model
artifacts to `../models/`.

The preparation section fits preprocessing only on the training split and
transforms validation data. Standalone models, five-fold CV, bounded tuning,
and four ensembles follow the same training-only fitting rule; model and
threshold selection use validation data. The final section performs the
locked-model test evaluation once, saves the complete preprocessing/model
pipeline and metadata, and verifies a reloaded pipeline against a validation
input without persisting its values. Earlier EDA cells analyzed the full
dataset before the split, so the test partition is not a pristine blind
holdout for final performance claims. The exported threshold is validation
selected and not clinically validated. The notebook output is an academic
classification of a historical survey label, not a medical diagnosis or
clinical risk score. See the notebook and metadata for actual metrics and
caveats.
