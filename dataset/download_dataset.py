"""Fetch, validate, and save the official UCI CDC Diabetes Health Indicators data."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any

import pandas as pd
from ucimlrepo import DatasetNotFoundError, fetch_ucirepo


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIRECTORY = PROJECT_ROOT / "dataset" / "raw"
RAW_PATH = RAW_DIRECTORY / "uci_cdc_diabetes_health_indicators_891.csv"
METADATA_PATH = RAW_DIRECTORY / "uci_cdc_diabetes_health_indicators_891.metadata.json"
DATASET_ID = 891
SOURCE_URL = (
    "https://archive.ics.uci.edu/dataset/891/"
    "cdc%2Bdiabetes%2Bhealth%2Bindicators"
)
TARGET_NAME = "Diabetes_binary"
TARGET_MEANING = {
    0: "no diabetes",
    1: "prediabetes or diabetes",
}


class DatasetValidationError(ValueError):
    """Raised when UCI data does not match this project's expected target."""


def _json_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _metadata_records(variables: pd.DataFrame) -> list[dict[str, Any]]:
    return [
        {str(key): _json_value(value) for key, value in row.items()}
        for row in variables.to_dict(orient="records")
    ]


def _make_raw_frame(
    features: pd.DataFrame,
    targets: pd.DataFrame,
    ids: pd.DataFrame | None,
    variables: pd.DataFrame,
) -> pd.DataFrame:
    frames = []
    if ids is not None:
        frames.append(ids.reset_index(drop=True))
    frames.extend(
        [
            features.reset_index(drop=True),
            targets.reset_index(drop=True),
        ]
    )
    raw = pd.concat(frames, axis=1)

    if raw.columns.duplicated().any():
        duplicates = raw.columns[raw.columns.duplicated()].tolist()
        raise DatasetValidationError(f"Duplicate columns returned by UCI: {duplicates}")

    variable_names = variables["name"].dropna().astype(str).tolist()
    if variable_names and set(variable_names) == set(raw.columns):
        raw = raw.loc[:, variable_names]
    return raw


def _validate_dataset(
    features: pd.DataFrame,
    targets: pd.DataFrame,
    ids: pd.DataFrame | None,
    raw: pd.DataFrame,
) -> pd.Series:
    if not isinstance(features, pd.DataFrame) or not isinstance(targets, pd.DataFrame):
        raise DatasetValidationError("UCI did not return features and targets as DataFrames.")
    if list(targets.columns) != [TARGET_NAME]:
        raise DatasetValidationError(
            f"Expected the sole target column to be {TARGET_NAME!r}; "
            f"UCI returned {targets.columns.tolist()!r}. No target was renamed."
        )

    target = targets[TARGET_NAME]
    if target.isna().any():
        raise DatasetValidationError("The UCI target contains missing values.")
    observed_values = set(target.unique().tolist())
    if observed_values != {0, 1}:
        raise DatasetValidationError(
            f"Expected target values {{0, 1}}; UCI returned {observed_values!r}."
        )
    if TARGET_NAME in features.columns:
        raise DatasetValidationError("The target column is present in the feature frame.")

    if len(features) != len(targets):
        raise DatasetValidationError(
            f"Feature/target row counts differ: {len(features)} vs {len(targets)}."
        )
    if ids is not None:
        if len(ids) != len(features):
            raise DatasetValidationError(
                f"ID/feature row counts differ: {len(ids)} vs {len(features)}."
            )
        leaked_id_columns = set(ids.columns).intersection(features.columns)
        if leaked_id_columns:
            raise DatasetValidationError(
                f"UCI ID columns leaked into the feature frame: {sorted(leaked_id_columns)}."
            )
        leaked_target_columns = set(ids.columns).intersection(targets.columns)
        if leaked_target_columns:
            raise DatasetValidationError(
                f"UCI ID columns conflict with target columns: {sorted(leaked_target_columns)}."
            )
    if len(raw) != len(features):
        raise DatasetValidationError(
            f"Raw table row count differs from features: {len(raw)} vs {len(features)}."
        )
    return target


def _print_dataset_report(
    features: pd.DataFrame,
    targets: pd.DataFrame,
    ids: pd.DataFrame | None,
    raw: pd.DataFrame,
    variables: pd.DataFrame,
    target: pd.Series,
) -> None:
    model_table = pd.concat(
        [features.reset_index(drop=True), targets.reset_index(drop=True)], axis=1
    )
    print(f"UCI dataset ID: {DATASET_ID}")
    print(f"Source URL: {SOURCE_URL}")
    print(f"Dataset name: CDC Diabetes Health Indicators")
    print(f"Features shape: {features.shape}; target shape: {targets.shape}")
    print(f"Raw shape (IDs + features + target): {raw.shape}")
    print(f"Feature count: {features.shape[1]}")
    print(f"Feature names: {features.columns.tolist()}")
    print(f"Target names: {targets.columns.tolist()}")
    print(f"Target meaning: 0 = {TARGET_MEANING[0]}; 1 = {TARGET_MEANING[1]}")
    print(f"Target observed values: {sorted(target.unique().tolist())}")
    print(
        "Target class counts: "
        f"{target.value_counts(dropna=False).sort_index().to_dict()}"
    )

    if ids is None:
        print("ID fields: none returned by UCI")
    else:
        print(f"ID fields: {ids.columns.tolist()}")
        print(f"ID shape: {ids.shape}")
        print(f"ID dtypes:\n{ids.dtypes.to_string()}")
        print(f"ID missing values by column:\n{ids.isna().sum().to_string()}")
        print(f"Duplicate ID rows: {int(ids.duplicated().sum())}")

    print(f"Raw data types:\n{raw.dtypes.to_string()}")
    print(f"Missing values by raw column:\n{raw.isna().sum().to_string()}")
    print(f"Total raw missing cells: {int(raw.isna().sum().sum())}")
    print(f"Duplicate rows including IDs: {int(raw.duplicated().sum())}")
    print(f"Duplicate feature+target rows (IDs excluded): {int(model_table.duplicated().sum())}")
    print("Value ranges (minimum, maximum, unique count):")
    for column in raw.columns:
        values = raw[column].dropna()
        minimum = values.min() if not values.empty else None
        maximum = values.max() if not values.empty else None
        print(
            f"  {column}: min={minimum}, max={maximum}, "
            f"unique={values.nunique()}"
        )

    print("UCI variable metadata:")
    print(variables.to_string(index=False))


def _stable_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    ignored_keys = {"retrieved_at"}
    stable = {key: value for key, value in metadata.items() if key not in ignored_keys}
    return json.loads(json.dumps(stable, sort_keys=True, ensure_ascii=False))


def _existing_csv_matches(path: Path, expected: pd.DataFrame) -> bool:
    try:
        existing = pd.read_csv(path)
        pd.testing.assert_frame_equal(
            existing,
            expected,
            check_dtype=False,
            check_exact=True,
            check_names=True,
        )
        return True
    except (OSError, ValueError, AssertionError, pd.errors.ParserError):
        return False


def _existing_metadata_matches(path: Path, expected: dict[str, Any]) -> bool:
    try:
        existing = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return _stable_metadata(existing) == _stable_metadata(expected)


def _write_atomically(path: Path, content: str, replace: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary.write(content)
            temporary_path = Path(temporary.name)

        if replace:
            os.replace(temporary_path, path)
        else:
            os.rename(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _save_outputs(raw: pd.DataFrame, metadata: dict[str, Any]) -> None:
    RAW_DIRECTORY.mkdir(parents=True, exist_ok=True)
    csv_content = raw.to_csv(index=False, lineterminator="\n")
    metadata_content = json.dumps(metadata, indent=2, ensure_ascii=False) + "\n"

    expected_outputs = (
        (RAW_PATH, csv_content, lambda: _existing_csv_matches(RAW_PATH, raw)),
        (
            METADATA_PATH,
            metadata_content,
            lambda: _existing_metadata_matches(METADATA_PATH, metadata),
        ),
    )
    conflicting_paths = []
    for path, _, matches in expected_outputs:
        if path.exists() and not matches():
            conflicting_paths.append(path)

    if conflicting_paths:
        print("Existing output does not match the fetched official dataset:")
        for path in conflicting_paths:
            print(f"  {path}")
        try:
            answer = input("Replace only these conflicting file(s)? [y/N] ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in {"y", "yes"}:
            raise FileExistsError(
                "Existing files were preserved. Rerun interactively and confirm "
                "replacement only if you intend to overwrite them."
            )

    for path, content, matches in expected_outputs:
        if path.exists() and matches():
            print(f"Preserved verified existing file: {path}")
            continue
        _write_atomically(path, content, replace=path.exists())
        print(f"Saved: {path}")


def _compare_local_download(location: Path, official_model_table: pd.DataFrame) -> None:
    if location.is_dir():
        files = sorted(location.glob("*.csv"))
    elif location.is_file() and location.suffix.lower() == ".csv":
        files = [location]
    else:
        raise FileNotFoundError(f"Local comparison path is not a CSV or directory: {location}")

    if not files:
        print(f"No CSV files found for comparison at: {location}")
        return

    print(f"Comparing local CSV files at: {location}")
    for path in files:
        print(f"Local file: {path.name}")
        try:
            local = pd.read_csv(path)
        except (OSError, UnicodeError, pd.errors.ParserError) as error:
            print(f"  Could not read file: {type(error).__name__}: {error}")
            continue
        print(
            f"  Shape: {local.shape}; columns: {local.columns.tolist()}; "
            f"missing cells: {int(local.isna().sum().sum())}; "
            f"duplicate rows: {int(local.duplicated().sum())}"
        )

        if list(local.columns) != list(official_model_table.columns):
            if set(local.columns) == set(official_model_table.columns):
                local = local.loc[:, official_model_table.columns]
            else:
                print("  Does not match the official binary feature/target schema.")
                continue
        try:
            pd.testing.assert_frame_equal(
                local,
                official_model_table,
                check_dtype=False,
                check_exact=True,
                check_names=True,
            )
        except AssertionError as error:
            first_difference = str(error).splitlines()[0]
            print(f"  Exact data match: no ({first_difference})")
        else:
            print("  Exact data match to official UCI features + target: yes")


def _build_metadata(
    features: pd.DataFrame,
    targets: pd.DataFrame,
    ids: pd.DataFrame | None,
    raw: pd.DataFrame,
    variables: pd.DataFrame,
    target: pd.Series,
) -> dict[str, Any]:
    id_columns = [] if ids is None else ids.columns.tolist()
    return {
        "source_url": SOURCE_URL,
        "uci_dataset_id": DATASET_ID,
        "dataset_name": "CDC Diabetes Health Indicators",
        "retrieved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "target_name": TARGET_NAME,
        "target_meaning": TARGET_MEANING,
        "target_observed_values": sorted(target.unique().tolist()),
        "target_class_counts": {
            str(label): int(count)
            for label, count in target.value_counts().sort_index().items()
        },
        "raw_row_count": int(raw.shape[0]),
        "raw_column_count": int(raw.shape[1]),
        "model_feature_count": int(features.shape[1]),
        "feature_names": features.columns.tolist(),
        "id_columns_excluded_from_features": id_columns,
        "target_columns": targets.columns.tolist(),
        "raw_schema": {
            column: str(dtype) for column, dtype in raw.dtypes.items()
        },
        "missing_values_by_raw_column": {
            column: int(count) for column, count in raw.isna().sum().items()
        },
        "duplicate_raw_rows_including_ids": int(raw.duplicated().sum()),
        "duplicate_feature_target_rows_excluding_ids": int(
            pd.concat(
                [features.reset_index(drop=True), targets.reset_index(drop=True)],
                axis=1,
            ).duplicated().sum()
        ),
        "variable_metadata": _metadata_records(variables),
        "source_citation": (
            "CDC Diabetes Health Indicators. UCI Machine Learning Repository, "
            f"dataset 891. {SOURCE_URL}."
        ),
        "interpretation_limitations": (
            "This is a historical public-health survey dataset, not hospital "
            "electronic health records or prospective patient follow-up. It is "
            "not laboratory-confirmed clinical diagnosis data. Diabetes_binary "
            "class 1 combines prediabetes and diabetes."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compare-local",
        type=Path,
        help="Optionally compare a local CSV or directory of CSV files to UCI's data.",
    )
    args = parser.parse_args()

    try:
        repository = fetch_ucirepo(id=DATASET_ID)
    except (
        DatasetNotFoundError,
        OSError,
        json.JSONDecodeError,
        pd.errors.ParserError,
        UnicodeError,
    ) as error:
        print(
            f"UCI fetch failed: {type(error).__name__}: {error}",
            file=sys.stderr,
        )
        print(
            "Manual fallback: open the official UCI dataset page "
            f"({SOURCE_URL}), download dataset 891, and place the original CSV "
            "in diabetes-ml-ca4/dataset/raw/. Do not substitute another source. "
            "No dataset file was created by this failed fetch.",
            file=sys.stderr,
        )
        return 1

    features = repository.data.features
    targets = repository.data.targets
    ids = getattr(repository.data, "ids", None)
    variables = repository.variables
    if not isinstance(features, pd.DataFrame) or not isinstance(targets, pd.DataFrame):
        raise DatasetValidationError("UCI returned missing or unsupported data frames.")
    if not isinstance(variables, pd.DataFrame) or "name" not in variables.columns:
        raise DatasetValidationError("UCI variable metadata is missing or malformed.")
    if ids is not None and not isinstance(ids, pd.DataFrame):
        raise DatasetValidationError("UCI returned the ID fields in an unsupported format.")

    raw = _make_raw_frame(features, targets, ids, variables)
    target = _validate_dataset(features, targets, ids, raw)
    _print_dataset_report(features, targets, ids, raw, variables, target)

    if args.compare_local is not None:
        official_model_table = pd.concat(
            [features.reset_index(drop=True), targets.reset_index(drop=True)], axis=1
        )
        _compare_local_download(args.compare_local, official_model_table)

    metadata = _build_metadata(features, targets, ids, raw, variables, target)
    _save_outputs(raw, metadata)

    reopened = pd.read_csv(RAW_PATH)
    pd.testing.assert_frame_equal(
        reopened,
        raw,
        check_dtype=False,
        check_exact=True,
        check_names=True,
    )
    saved_target_counts = reopened[TARGET_NAME].value_counts().sort_index()
    fetched_target_counts = target.value_counts().sort_index()
    if not saved_target_counts.equals(fetched_target_counts):
        raise DatasetValidationError(
            "Saved CSV target distribution differs from the fetched UCI object."
        )
    saved_feature_names = [
        name for name in reopened.columns if name in features.columns
    ]
    if saved_feature_names != features.columns.tolist():
        raise DatasetValidationError(
            "Saved CSV feature names or order differ from the fetched UCI object."
        )
    if ids is not None and set(ids.columns).intersection(saved_feature_names):
        raise DatasetValidationError("An ID column is present in the saved features.")
    id_excluded = ids is None or not set(ids.columns).intersection(features.columns)
    print(
        "Reopened raw CSV and verified exact values, shape, column order, "
        f"and target distribution: {RAW_PATH}"
    )
    print(f"Verified saved target counts: {saved_target_counts.to_dict()}")
    print(f"Model feature columns exclude ID fields: {id_excluded}")
    print(f"Metadata/schema JSON: {METADATA_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
