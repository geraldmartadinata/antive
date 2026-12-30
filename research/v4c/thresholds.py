"""Select V4c E3 thresholds ONLY on held-new-family, full-HTTP OOF replay.

No model fitting, temperature fitting, source text, human_val, or locked reader.
Two precomputed route outcomes per row preserve the deployed V4 decision rule:
accept raw argmax or pass clarify upstream through the identical downstream API.
A third original-threshold HTTP result must agree, or selection fails closed.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
from random import Random
import re
import tempfile

LABELS = ("clarify", "expense", "purchase")
POS = {label: i for i, label in enumerate(LABELS)}
SOURCES = {"human_dev", "colloquial_train"}
ORIGINAL = {"expense": .55, "purchase": .70}
# Native V4: first max in LABELS, >= cutoff (including exact equality).
GRID = tuple(i / 20 for i in range(21))
SEED = 1216
REPLICATES = 5000
PLAN_FIELDS = {"id", "family_id", "gold", "source", "fold"}
REPLAY_FIELDS = PLAN_FIELDS | {"p_clarify", "p_expense", "p_purchase",
                               "http_accept", "http_clarify", "e0_http", "http_original"}
PROVENANCE_KEYS = {"schema", "stage", "parent_experiment", "temperature",
                   "protocol_sha256", "fold_plan_sha256", "predictions_sha256"}
HEX = re.compile(r"[0-9a-f]{64}\Z")


def digest(raw):
    return sha256(raw).hexdigest()


def read_csv(raw, fields):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    names = reader.fieldnames
    if not names or len(names) != len(set(names)) or set(names) != fields:
        raise ValueError("Unexpected metadata-only CSV schema; source text is not an input")
    rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError("Malformed CSV row")
    return rows


def key(row):
    rid, family = row["id"], row["family_id"]
    if not rid or not family or rid != rid.strip() or family != family.strip():
        raise ValueError("Empty or invalid row/family ID")
    if row["gold"] not in POS or row["source"] not in SOURCES:
        raise ValueError("Only known gold labels and held-new development sources are permitted")
    if row["fold"] not in {"1", "2", "3", "4", "5"}:
        raise ValueError("Fold must be 1..5")
    return rid, family, row["gold"], row["source"], int(row["fold"])


def index(rows):
    out, family_folds = {}, {}
    for row in rows:
        ident = key(row)
        rid, family, _, _, fold = ident
        if rid in out:
            raise ValueError("Duplicate OOF row ID")
        if family_folds.setdefault(family, fold) != fold:
            raise ValueError("A family spans held-out folds")
        out[rid] = ident
    if not out or {x[2] for x in out.values()} != set(LABELS):
        raise ValueError("OOF requires all classes")
    if {x[4] for x in out.values()} != {1, 2, 3, 4, 5}:
        raise ValueError("OOF requires all five folds")
    return out


def route(row, thresholds):
    if row["top"] is None:
        return row["http_accept"]
    label, prob = row["top"]
    if label == "clarify":
        return row["http_clarify"]
    return row["http_accept"] if prob >= thresholds[label] else row["http_clarify"]


def load_rows(plan_raw, replay_raw, *, enforce_counts=True):
    plan = read_csv(plan_raw, PLAN_FIELDS)
    replay = read_csv(replay_raw, REPLAY_FIELDS)
    expected, actual = index(plan), index(replay)
    if expected != actual:
        raise ValueError("Replay membership/labels/sources/folds differ from frozen plan")
    counts = {name: sum(x[3] == name for x in expected.values()) for name in SOURCES}
    if enforce_counts and (counts["human_dev"] != 60 or counts["colloquial_train"] < 600):
        raise ValueError("Selection pool must contain all 60 human_dev and >=600 colloquial rows")
    result = []
    for row in replay:
        rec = {k: row[k] for k in PLAN_FIELDS}
        rec["fold"] = int(rec["fold"])
        for field in ("http_accept", "http_clarify", "e0_http", "http_original"):
            if row[field] not in POS:
                raise ValueError("HTTP must return exactly one known label")
            rec[field] = row[field]
        vals = [row["p_" + label] for label in LABELS]
        if not any(vals):
            rec["top"] = None
            if rec["http_accept"] != rec["http_clarify"]:
                raise ValueError("Bypassed predictor cannot depend on candidate thresholds")
        else:
            if not all(vals):
                raise ValueError("Partial probability row")
            probs = [float(x) for x in vals]
            if any(not math.isfinite(x) or not 0 <= x <= 1 for x in probs) or abs(math.fsum(probs)-1.) > 1e-9:
                raise ValueError("Invalid class probabilities")
            top = max(range(len(LABELS)), key=probs.__getitem__)
            rec["top"] = (LABELS[top], probs[top])
            if LABELS[top] == "clarify" and rec["http_accept"] != rec["http_clarify"]:
                raise ValueError("Clarify argmax cannot vary with either cutoff")
        if route(rec, ORIGINAL) != rec["http_original"]:
            raise ValueError("Counterfactual replay does not reproduce original-threshold HTTP output")
        result.append(rec)
    return sorted(result, key=lambda x: x["id"])


def confusion(rows, predict):
    cm = [0] * 9
    for row in rows:
        cm[3 * POS[row["gold"]] + POS[predict(row)]] += 1
    return cm


def stats(cm):
    n = sum(cm)
    gold = [sum(cm[i:i+3]) for i in (0, 3, 6)]
    pred = [sum(cm[i::3]) for i in range(3)]
    diag = [cm[i] for i in (0, 4, 8)]
    if not n or min(gold) <= 0:
        raise ValueError("All gold classes required for valid macro-F1")
    f1 = sum((Fraction(2*diag[i], gold[i]+pred[i]) for i in range(3)), Fraction(0))/3
    nonexp = gold[0] + gold[2]
    fe = cm[1] + cm[7]
    n_nonclarify = pred[1] + pred[2]
    return {"n": n, "correct": sum(diag), "accuracy": sum(diag)/n,
            "recall": {la: diag[i]/gold[i] for i, la in enumerate(LABELS)},
            "expense_correct": diag[1], "gold_expense": gold[1],
            "macro_f1": float(f1), "_exact_f1": f1, "false_expense": fe,
            "gold_non_expense": nonexp, "false_expense_rate": fe/nonexp,
            "coverage": n_nonclarify/n,
            "selective_risk": ((n_nonclarify-diag[1]-diag[2])/n_nonclarify
                               if n_nonclarify else None), "confusion": cm}


def wilson(k, n):
    if not n:
        raise ValueError("Wilson denominator is zero")
    z = 1.959963984540054
    p = k/n
    a = 1+z*z/n
    mid = (p+z*z/(2*n))/a
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/a
    return [max(0., mid-half), min(1., mid+half)]


def public(m):
    out = {k: v for k, v in m.items() if k != "_exact_f1"}
    out["accuracy_ci95_wilson"] = wilson(m["correct"], m["n"])
    out["false_expense_ci95_wilson"] = wilson(m["false_expense"], m["gold_non_expense"])
    return out


def choose(rows):
    baseline = stats(confusion(rows, lambda row: row["e0_http"]))
    ceiling = baseline["false_expense"]
    grid, best = [], None
    for expense in GRID:
        for purchase in GRID:
            cutoff = {"expense": expense, "purchase": purchase}
            m = stats(confusion(rows, lambda row: route(row, cutoff)))
            feasible = m["false_expense"] <= ceiling
            entry = {"thresholds": cutoff, "feasible": feasible, **public(m)}
            grid.append(entry)
            # Exact Fraction F1 prevents platform epsilon deciding a tie.
            rank = (m["expense_correct"], m["_exact_f1"], expense, purchase)
            if feasible and (best is None or rank > best[0]):
                best = rank, entry
    return public(baseline), grid, None if best is None else best[1]


def quantile(values, q):
    ordered = sorted(values)
    i = (len(ordered)-1)*q
    low, high = math.floor(i), math.ceil(i)
    return ordered[low] + (ordered[high]-ordered[low])*(i-low)


def paired_group_bootstrap(rows, selected, replicates=REPLICATES, seed=SEED):
    groups = defaultdict(list)
    for row in rows:
        groups[row["family_id"]].append(row)
    vectors = [(confusion(groups[g], lambda r: r["e0_http"]),
                confusion(groups[g], lambda r: route(r, selected))) for g in sorted(groups)]
    series = defaultdict(list)
    rng, valid = Random(seed), 0
    names = ("macro_f1", "accuracy", "expense_recall", "purchase_recall",
             "clarify_recall", "false_expense_rate", "coverage")
    def metrics(v):
        m = stats(v)
        return (m["macro_f1"], m["accuracy"], m["recall"]["expense"],
                m["recall"]["purchase"], m["recall"]["clarify"],
                m["false_expense_rate"], m["coverage"])
    for _ in range(replicates):
        a, b = [0] * 9, [0] * 9
        for _ in vectors:
            x, y = rng.choice(vectors)
            for i in range(9):
                a[i] += x[i]
                b[i] += y[i]
        if any(sum(a[i:i+3]) == 0 for i in (0, 3, 6)):
            continue
        valid += 1
        for name, x, y in zip(names, metrics(a), metrics(b), strict=True):
            series[(name, "e0")].append(x)
            series[(name, "e3")].append(y)
            series[(name, "delta_e3_minus_e0")].append(y-x)
    if valid == 0:
        raise ValueError("No valid group bootstrap replicate")
    return {"seed": seed, "replicates": replicates, "valid": valid,
            "discarded_missing_gold_class": replicates-valid, "n_families": len(vectors),
            "unit": "whole family, shared resampling E0/E3; descriptive after selection",
            "ci95": {name: {kind: [quantile(series[(name, kind)], .025),
                                    quantile(series[(name, kind)], .975)]
                            for kind in ("e0", "e3", "delta_e3_minus_e0")}
                     for name in names}}


def strict_json(raw):
    def no_duplicates(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError("Duplicate JSON key")
            obj[k] = v
        return obj
    return json.loads(raw, object_pairs_hook=no_duplicates,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON number")))


def verify_provenance(provenance, protocol_raw, plan_raw, replay_raw, expected_protocol):
    if not isinstance(provenance, dict) or not PROVENANCE_KEYS <= set(provenance):
        raise ValueError("Missing OOF replay provenance")
    if (type(provenance["schema"]) is not int or provenance["schema"] != 1 or provenance["stage"] != "group_oof_http_replay"
            or provenance["parent_experiment"] not in {"E1", "E2"}
            or type(provenance["temperature"]) not in {int, float} or provenance["temperature"] != 1):
        raise ValueError("Only fixed-temperature E1/E2 grouped HTTP OOF replay accepted")
    actual = {"protocol_sha256": digest(protocol_raw), "fold_plan_sha256": digest(plan_raw),
              "predictions_sha256": digest(replay_raw)}
    if not HEX.fullmatch(expected_protocol) or actual["protocol_sha256"] != expected_protocol:
        raise ValueError("Frozen protocol digest mismatch")
    if any(provenance[k] != value for k, value in actual.items()):
        raise ValueError("OOF provenance digest mismatch")
    return actual


def build_report(provenance, protocol_raw, plan_raw, replay_raw, expected_protocol):
    hashes = verify_provenance(provenance, protocol_raw, plan_raw, replay_raw, expected_protocol)
    rows = load_rows(plan_raw, replay_raw)
    baseline, grid, selected = choose(rows)
    report = {"schema": 1, "experiment": "E3", "stage": "threshold_selection_grouped_http_oof",
              "status": "SELECTED_DEVELOPMENT_ONLY" if selected else "NO_FEASIBLE_THRESHOLDS",
              "parent_experiment": provenance["parent_experiment"], "temperature": 1,
              **hashes, "n": len(rows), "n_families": len({r["family_id"] for r in rows}),
              "source_counts": {s: sum(r["source"] == s for r in rows) for s in sorted(SOURCES)},
              "bypassed_predictor": sum(r["top"] is None for r in rows),
              "original_threshold_http_parity": len(rows),
              "grid_values": list(GRID),
              "selection_rule": "FE <= E0 HTTP; maximize expense recall, then exact macro-F1; ties higher expense then purchase threshold",
              "label_order": list(LABELS), "original_thresholds": ORIGINAL,
              "e0": baseline, "selected": selected, "grid": grid,
              "feasible_count": sum(x["feasible"] for x in grid),
              "note": "Selected OOF is tuning evidence, not human_val or release evidence; no calibrated-probability claim."}
    if selected:
        report["paired_bootstrap"] = paired_group_bootstrap(rows, selected["thresholds"])
    return report


def write_report(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+"\n"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        name = temp.name
        temp.write(content)
    try:
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--expected-protocol-sha256", required=True)
    parser.add_argument("--fold-plan", type=Path, required=True)
    parser.add_argument("--oof", type=Path, required=True)
    parser.add_argument("--provenance", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report = build_report(strict_json(args.provenance.read_bytes()), args.protocol.read_bytes(),
                          args.fold_plan.read_bytes(), args.oof.read_bytes(), args.expected_protocol_sha256)
    write_report(args.output, report)
    print(report["status"], "n", report["n"], "feasible", report["feasible_count"])
    return 0 if report["selected"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
