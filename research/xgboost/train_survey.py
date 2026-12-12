import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

DATASET = "https://data.mendeley.com/datasets/wkjdmrmrg4/4"
CSV_SHA256 = "98998d0edad0db044626457e758605a8e54ced3cc425806bfe37d1e26e3eca2f"
SEED = 20261206
GROUP = "E-Paylater User Status"
TARGET = tuple(f"IBB{i}" for i in range(1, 5))
FEATURES = tuple(
    f"{prefix}{item}"
    for prefix, count in (("P", 4), ("SI", 6), ("H", 4), ("SC", 5), ("NE", 5))
    for item in range(1, count + 1)
)


def read_survey(path: Path):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != CSV_SHA256:
        raise ValueError("CSV differs from the published v4 file. Check the dataset and its encoding.")
    reader = csv.DictReader(content.decode("utf-8-sig").splitlines(), delimiter=";")
    reader.fieldnames = [name.strip() for name in reader.fieldnames or ()]
    if not set((*FEATURES, *TARGET, GROUP)).issubset(reader.fieldnames):
        raise ValueError("The CSV is missing expected survey columns")
    x, y, groups = [], [], []
    for row in reader:
        features = [int(row[key]) for key in FEATURES]
        scores = [int(row[key]) for key in TARGET]
        group = row[GROUP].strip()
        if group not in {"1", "2"} or any(value not in range(1, 6) for value in features + scores):
            raise ValueError(f"Unexpected survey response on line {reader.line_num}")
        x.append(features)
        y.append(mean(scores))
        groups.append(group)
    if len(y) != 810:
        raise ValueError(f"Expected 810 survey responses, received {len(y)}")
    return np.asarray(x), np.asarray(y), np.asarray(groups)


def benchmark(path: Path) -> dict:
    x, y, groups = read_survey(path)
    train, test = train_test_split(np.arange(len(y)), test_size=0.2, random_state=SEED, stratify=groups)
    cv = KFold(n_splits=5, shuffle=True, random_state=SEED)
    models = {
        "mean": DummyRegressor(strategy="mean"),
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        "xgboost": XGBRegressor(
            n_estimators=160, max_depth=2, learning_rate=0.04, min_child_weight=5,
            subsample=0.85, colsample_bytree=0.85, random_state=SEED, tree_method="hist", n_jobs=2,
        ),
    }
    results = {}
    for name, model in models.items():
        errors = -cross_val_score(model, x[train], y[train], cv=cv, scoring="neg_mean_absolute_error")
        prediction = model.fit(x[train], y[train]).predict(x[test])
        cohorts = {}
        for group in sorted(set(groups)):
            mask = groups[test] == group
            cohorts[group] = {"rows": int(mask.sum()), "mae": round(mean_absolute_error(y[test][mask], prediction[mask]), 4)}
        results[name] = {
            "validation_mae": round(float(errors.mean()), 4),
            "validation_fold_mae": [round(float(error), 4) for error in errors],
            "test_mae": round(mean_absolute_error(y[test], prediction), 4),
            "test_cohorts": cohorts,
        }
    return {
        "dataset": DATASET, "csv_sha256": CSV_SHA256, "seed": SEED, "rows": len(y),
        "target": "mean(IBB1, IBB2, IBB3, IBB4)", "features": FEATURES,
        "train_rows": len(train), "test_rows": len(test),
        "selected_by_validation_mae": min(results, key=lambda name: results[name]["validation_mae"]),
        "models": results,
    }


def main():
    parser = argparse.ArgumentParser(description="Benchmark the public Indonesian pay-later survey score.")
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("research/xgboost/survey-results.json"))
    args = parser.parse_args()
    result = benchmark(args.csv)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['rows']} survey rows. Mean absolute error on the held-out set:")
    for name, row in result["models"].items():
        print(f"  {name}: {row['test_mae']:.4f}")


if __name__ == "__main__":
    main()
