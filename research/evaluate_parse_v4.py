"""Replay Antive's V4 regression sets through the public ASGI parse endpoint."""

import argparse
from collections import Counter
import csv
from datetime import date
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from unittest.mock import patch

from fastapi.testclient import TestClient

from antive.ai import extract
from app import app
from research.fx_replay_reference import V4_FX_REFERENCE, frozen_v4_fx


LABELS = ("purchase", "expense", "clarify")
ENDPOINT = "/profiles/mahasiswa/parse"
FX_REPLAY_DAY = date(2026, 12, 26)
SETS = {
    "u3_blind3": ("experiments/u3/blind3/intent.jsonl", "intent", 120,
                  "c3e6992d8e32898cd258166bff6d8ff4d37f3145a2b699fb970475a6b841f4c5"),
    "dev": ("evaluation/intent-training/predictions_dev.csv", "label", 466,
            "1ccdc1d9e0a01f4ad3bad28fbbc67d0ae4792d4b836759cc9f242d57b01d9283"),
}
STAGES = {
    "raw_intent": "model",
    "threshold_intent": "threshold",
    "prior_intent": "guards",
    "u1_intent": "guards",
    "u2_intent": "guards",
    "intent": "guards",
    "extract": "guards",
    "http": "http_adapter",
}
RULES = ("v4_gate", "u1_policy", "u2_policy", "u3_policy")
PROBES = (
    ("sneakers", "naksir sneakers 899k lagi flash sale", "purchase", {"price": 899_000}),
    ("paylater", "pake paylater 6 bulan buat laptop 7,5 juta gimana", "purchase",
     {"item": "Laptop", "price": 7_500_000, "payment_method": "installment", "months": 6}),
    ("gopay", "barusan top up gopay buat bayar ojol 18rb", "expense", {"price": 18_000}),
    ("boba", "abis jajan boba 28k", "expense", {"item": "Boba", "price": 28_000}),
)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_cases(path, label_key, count, checksum):
    if digest(path) != checksum:
        raise ValueError(f"{path.name}: unexpected SHA-256; use the original handoff bytes")
    with path.open(encoding="utf-8", newline="") as stream:
        if path.suffix == ".csv":
            rows = list(csv.DictReader(stream))
        else:
            rows = [json.loads(line) for line in stream]
    if len(rows) != count or len({row["id"] for row in rows}) != count:
        raise ValueError(f"{path.name}: expected {count} rows with distinct IDs")
    cases = [(row["id"], row["text"], row[label_key]) for row in rows]
    if any(not text.strip() or gold not in LABELS for _, text, gold in cases):
        raise ValueError(f"{path.name}: empty text or unknown gold label")
    return cases


def evaluate_case(client, case_id, text, gold):
    trace = {}

    def observe(name, function):
        def record(value):
            result = function(value)
            trace[name] = result
            return result
        return record

    # Observe the actual request, including normalization and routes that bypass V4.
    with (
        patch.object(extract, "predict_intent", observe("intent", extract.predict_intent)),
        patch.object(extract, "parse", observe("extract", extract.parse)),
    ):
        response = client.post(ENDPOINT, json={"text": text})
    if response.status_code != 200:
        raise ValueError(f"{case_id}: parse returned HTTP {response.status_code}")
    payload = response.json()
    draft = payload["draft"]
    if (draft["intent"] != payload["intent"] or draft["requires_confirmation"] is not True
            or draft["transaction_written"] is not False):
        raise ValueError(f"{case_id}: draft disagrees with response intent or confirmation contract")

    model = trace.get("intent", {})
    parsed = trace.get("extract", {})
    stages = {key: model.get(key) for key in STAGES}
    stages.update(extract=parsed.get("intent"), http=payload["intent"])
    if any(label is not None and label not in LABELS for label in stages.values()):
        raise ValueError(f"{case_id}: unknown intent in trace")
    return {
        "id": case_id, "gold": gold, "stages": stages,
        "rules": {**{key: model.get(key) for key in RULES},
                  "extract_reason": parsed.get("intent_reason"), "http_reason": draft.get("reason")},
        "intent_source": draft["intent_source"],
        "fx": {"status": draft["fx_status"], "reason": draft["fx_reason"]},
        "error_stage": error_stage(gold, stages, model),
    }, draft, parsed.get("slots", {})


def error_stage(gold, stages, model):
    if stages["http"] == gold:
        return None
    if not model:
        return "model_bypassed"
    if not model["model_ready"]:
        return "model_unavailable"
    # Attribute a final error to the last transition away from the gold label.
    stage = "raw_intent"
    previous = stages[stage]
    for key, label in stages.items():
        if previous == gold and label != gold:
            stage = key
        previous = label
    return stage


def metrics(pairs):
    counts = Counter(pairs)
    confusion = [[counts[gold, actual] for actual in LABELS] for gold in LABELS]
    correct = sum(counts[label, label] for label in LABELS)
    f1 = []
    for label in LABELS:
        support = sum(counts[label, predicted] + counts[predicted, label] for predicted in LABELS)
        f1.append(2 * counts[label, label] / support if support else 0)
    return {"n": sum(counts.values()), "correct": correct, "macro_f1": sum(f1) / len(LABELS),
            "wrong_expense": sum(counts[label, "expense"] for label in LABELS if label != "expense"),
            "confusion": confusion}


def summarize(rows):
    stages = {key: metrics((row["gold"], row["stages"][key]) for row in rows
                           if row["stages"][key] is not None) for key in STAGES}
    errors = [row for row in rows if row["error_stage"]]
    abstentions = [row for row in errors if row["stages"]["http"] == "clarify"]
    return {
        "metrics": stages,
        "errors_by_stage": dict(Counter(row["error_stage"] for row in errors)),
        "errors_by_cause": dict(Counter(STAGES.get(row["error_stage"], row["error_stage"]) for row in errors)),
        "purchase_or_expense_to_clarify": len(abstentions),
        "clarify_errors_by_stage": dict(Counter(row["error_stage"] for row in abstentions)),
        "intent_sources": dict(Counter(row["intent_source"] for row in rows)),
        "rows": rows,
    }


def extraction_probes(client):
    probes = []
    slots_for_field = {"item": "item", "price": "price_idr", "payment_method": "method", "months": "term_months"}
    for case_id, text, gold, fields in PROBES:
        row, draft, slots = evaluate_case(client, case_id, text, gold)
        http_fields = {**draft, "months": (draft["installment"] or {}).get("months")}
        row["fields"] = {key: {"expected": expected, "http": http_fields[key],
                               "extract_slot": slots.get(slots_for_field[key])} for key, expected in fields.items()}
        probes.append(row)
    return probes


def replay_historical_u3(cases, http_rows):
    historical = {case_id: extract.predict_intent(text)["intent"] for case_id, text, _ in cases}
    return {
        "metrics": metrics((row["gold"], historical[row["id"]]) for row in http_rows),
        "differs_from_http": [
            {"id": row["id"], "gold": row["gold"], "u3": historical[row["id"]], "http": row["stages"]["http"]}
            for row in http_rows if historical[row["id"]] != row["stages"]["http"]
        ],
    }


def baseline_matches(sets, historical_u3):
    def signature(metric):
        return metric["correct"], round(metric["macro_f1"], 3), metric["wrong_expense"]

    return (signature(sets["u3_blind3"]["metrics"]["http"]) == (117, 0.975, 0)
            and signature(sets["dev"]["metrics"]["http"]) == (410, 0.882, 0)
            and sets["dev"]["purchase_or_expense_to_clarify"] == 40
            and signature(historical_u3["metrics"]) == (117, 0.975, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoff", required=True, type=Path, help="Unpacked handoff-v4 directory")
    parser.add_argument("--output", type=Path, help="Write JSON to this local file instead of stdout")
    parser.add_argument("--check", action="store_true", help="Fail unless HTTP matches the recorded V4 baseline")
    args = parser.parse_args()

    cases = {name: load_cases(args.handoff / spec[0], *spec[1:]) for name, spec in SETS.items()}
    with frozen_v4_fx(FX_REPLAY_DAY), TestClient(app) as client:
        sets = {name: summarize([evaluate_case(client, *row)[0] for row in rows]) for name, rows in cases.items()}
        probes = extraction_probes(client)
    historical_u3 = replay_historical_u3(cases["u3_blind3"], sets["u3_blind3"]["rows"])

    ai = Path(extract.__file__).parent
    artifacts = (ai / "ml/antive_intent/model_v4.json", ai / "explain/background.json")
    report = {
        "endpoint": ENDPOINT, "labels": LABELS, "sets": sets, "historical_u3": historical_u3,
        "extraction_probes": probes,
        "fx_reference": {
            "evaluation_day_utc": FX_REPLAY_DAY.isoformat(), "as_of": V4_FX_REFERENCE["AS_OF"],
            "source_url": V4_FX_REFERENCE["SOURCE_URL"], "source_sha256": V4_FX_REFERENCE["SOURCE_SHA256"],
        },
        "input_sha256": {spec[0]: spec[-1] for spec in SETS.values()},
        "artifact_sha256": {path.name: digest(path) for path in artifacts},
        "environment": {"python": sys.version.split()[0],
                        **{name: version(name) for name in ("fastapi", "httpx", "pydantic")}},
        "matches_v4_baseline": baseline_matches(sets, historical_u3),
    }
    output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    if args.check and not report["matches_v4_baseline"]:
        parser.exit(1, "HTTP results differ from the recorded V4 baseline.\n")


if __name__ == "__main__":
    main()
