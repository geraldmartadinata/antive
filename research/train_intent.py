import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from antive.intent import IntentModel, LABELS, MODEL_PATH, character_counts
from antive.parser import preview
from research.intent_examples import SEED, make_examples, write_examples

TODAY = date(2027, 1, 11)


def score(rows: list[dict], predicted: list[str]) -> dict:
    expected = [row["label"] for row in rows]
    precision, recall, _, support = precision_recall_fscore_support(expected, predicted, labels=LABELS, zero_division=0)
    return {
        "macro_f1": round(f1_score(expected, predicted, labels=LABELS, average="macro"), 4),
        "coverage": round(sum(action != "clarify" for action in predicted) / len(rows), 4),
        "false_expense_routes": sum(actual == "expense" and target != "expense" for target, actual in zip(expected, predicted)),
        "per_class": {
            label: {"precision": round(float(p), 4), "recall": round(float(r), 4), "rows": int(n)}
            for label, p, r, n in zip(LABELS, precision, recall, support)
        },
        "confusion_matrix": confusion_matrix(expected, predicted, labels=LABELS).tolist(),
    }


def train(examples: list[dict]) -> tuple[dict, dict]:
    splits = {split: [row for row in examples if row["split"] == split] for split in ("train", "validation", "test")}
    training = splits["train"]
    counts = [character_counts(row["text"]) for row in training]
    frequencies = Counter(key for message in counts for key in message)
    allowed = {key for key, count in frequencies.items() if count >= 3}
    vectorizer = DictVectorizer()
    x = vectorizer.fit_transform([{key: value for key, value in message.items() if key in allowed} for message in counts])
    tfidf = TfidfTransformer()
    classifier = LogisticRegression(C=8.0, max_iter=600, random_state=SEED)
    classifier.fit(tfidf.fit_transform(x), [row["label"] for row in training])
    data = {
        "schema": 1, "labels": classifier.classes_.tolist(), "threshold": 0.5,
        "intercept": classifier.intercept_.tolist(),
        "features": {
            key: [float(weight), *coefficients.tolist()]
            for key, weight, coefficients in zip(vectorizer.feature_names_, tfidf.idf_, classifier.coef_.T)
        },
    }
    runtime = IntentModel.from_data(data)
    sample = [row["text"] for row in examples[:20]]
    numpy_probabilities = classifier.predict_proba(tfidf.transform(vectorizer.transform([character_counts(text) for text in sample])))
    for text, expected in zip(sample, numpy_probabilities):
        np.testing.assert_allclose(runtime.probabilities(text), expected, rtol=1e-10, atol=1e-10)

    validation = splits["validation"]
    test = splits["test"]
    rules = {row["id"]: preview(row["text"], TODAY)["intent"] for row in validation + test}

    def predictions(model, rows):
        return [model.predict(row["text"], rules[row["id"]]) for row in rows]

    def validation_objective(threshold):
        candidate = IntentModel(threshold, runtime.intercept, runtime.features)
        result = score(validation, predictions(candidate, validation))
        penalty = result["false_expense_routes"] / len(validation) / 2
        return result["macro_f1"] - penalty, threshold

    data["threshold"] = max((0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7), key=validation_objective)
    runtime = IntentModel.from_data(data)
    predicted = predictions(runtime, test)
    baseline = score(test, [rules[row["id"]] or "clarify" for row in test])
    candidate = score(test, predicted)
    failures = [
        {"text": row["text"], "expected": row["label"], "predicted": action}
        for row, action in zip(test, predicted) if action != row["label"]
    ]
    result = {
        "seed": SEED, "labels": LABELS, "split_rows": {key: len(value) for key, value in splits.items()},
        "origin": "Authored Indonesian patterns with fictional products and prices",
        "threshold_selected_on_validation": data["threshold"], "feature_count": len(data["features"]),
        "validation": score(validation, predictions(runtime, validation)),
        "held_out_rules": baseline, "held_out_model": candidate,
        "passes_authored_holdout": candidate["macro_f1"] > baseline["macro_f1"]
        and candidate["false_expense_routes"] <= baseline["false_expense_routes"],
        "held_out_misses": failures[:12],
    }
    return data, result


def main():
    parser = argparse.ArgumentParser(description="Train and evaluate Antive's Indonesian intent model.")
    parser.add_argument("--model", type=Path, default=MODEL_PATH)
    parser.add_argument("--output", type=Path, default=Path("research/intent-results.json"))
    parser.add_argument("--examples", type=Path, default=Path("research/intent-examples.csv"))
    args = parser.parse_args()
    examples = make_examples()
    data, result = train(examples)
    write_examples(args.examples)
    args.model.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(examples)} examples, rules macro F1: {result['held_out_rules']['macro_f1']:.4f}, "
          f"model macro F1: {result['held_out_model']['macro_f1']:.4f}, "
          f"passes authored holdout: {result['passes_authored_holdout']}")


if __name__ == "__main__":
    main()
