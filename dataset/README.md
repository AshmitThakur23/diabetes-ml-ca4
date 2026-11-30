# Dataset

## Source and retrieval

The project dataset is retrieved from the official UCI Machine Learning
Repository entry [CDC Diabetes Health Indicators, dataset 891](https://archive.ics.uci.edu/dataset/891/cdc%2Bdiabetes%2Bhealth%2Bindicators)
with the `ucimlrepo` package and `fetch_ucirepo(id=891)`. Run the downloader
from the project root using the project virtual environment:

```powershell
.\.venv\Scripts\python.exe .\dataset\download_dataset.py
```

The raw dataset and retrieval/schema metadata are stored under `raw/`. The
downloader validates the target, reports data-quality details and UCI variable
metadata, checks for existing outputs before replacing anything, and reopens
the saved CSV for verification. The dataset was retrieved on 2026-11-30 at
21:36:23 (+05:30). The official result contains 253,680 rows, 21 features, one
target, and one separate ID field. Target counts: 218,334 class-0 rows and
35,346 class-1 rows. There are no missing cells, no duplicate full raw rows
including IDs, and 24,206 duplicate feature/target rows when IDs are excluded.

The local `diabetes_binary_health_indicators_BRFSS2015.csv` copy matched the
official UCI features and target exactly by values. A three-class
`Diabetes_012` file and a balanced 50/50 subset were present in the local
download folder but are not the project dataset and were not copied.

An optional local copy can be compared with the official result using:

```powershell
.\.venv\Scripts\python.exe .\dataset\download_dataset.py --compare-local "C:\path\to\csv-folder"
```

## Target

The target is exactly `Diabetes_binary`: `0` means no diabetes, and `1` means
prediabetes or diabetes. Class 1 must not be described as diabetes only.
Identifier fields, if returned separately by UCI, are retained only in the raw
audit copy and are excluded from the feature matrix.

## Limitations

This is a historical public-health survey dataset, not hospital electronic
health records, prospective patient follow-up, or laboratory-confirmed clinical
diagnosis data. Survey-based measurements and self-reported responses may have
measurement and reporting limitations, and results may not generalize to other
populations, settings, or time periods. This academic classification exercise
is not a clinical diagnosis, medical advice, or a prediction of future disease.
