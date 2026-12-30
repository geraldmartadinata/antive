"""Import owner-authorized human data without printing sentences. 
Run: python -B research/v4c/data/import_human.py SOURCE OUTPUT_DIR --repo .
Only A5 may use human_val for scoring; all other consumers use human_dev.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import io
import json
import pathlib
import re
import unicodedata

EXPECTED = "c7b9eff2f8dfc284d8c2ee7cee70e979fb3af6efc45385bfd9597310dcbb5b0c"
COLUMNS = ["id","text","label","label_original","label_note","slice","split","family_id","price","payment_method","months"]
LABELS = {"purchase","expense","clarify"}
SOURCES = [
    "research/v5/wip/archive/v4/training/fit.csv",
    "research/v5/wip/archive/v4/training/development.csv",
    "research/v5/wip/archive/v4/training/v3_train.csv",
    "research/v5/wip/archive/v4/training/v3_dev.csv",
    "research/v5/wip/archive/v4/tests/legacy_regression.csv",
    "research/v5/wip/archive/replay/experiments/u3/blind3/intent.jsonl",
    "research/v5/data/intent_corpus.csv",
    "research/intent-examples.csv",
    "research/v5/slots/dev_slots.csv",
]
PRIVACY_PATTERNS = {
    "email": r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b",
    "phone": r"(?<!\d)(?:\+?62[\s.-]*8|08)(?:[\s.-]*\d){8,12}(?!\d)",
    "labeled_identifier": r"(?i)\b(?:nim|nik|npwp|nomor rekening|nomor hp|no hp|nomor telepon|no telp|ktp|paspor)\s*[:#= -]*\d{5,}",
    "credentials": r"(?i)\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|(?:api[_ -]?key|password|secret|token)\s*[:=]\s*[^\s]{8,})",
    "address": r"(?i)\b(?:jalan|jl\.?|gang|komplek|perumahan)\s+[\w .-]{2,50}\s+(?:no\.?|nomor|blok|rt\b|rw\b)\s*\d+",
    "card": r"(?<!\d)(?:\d[ -]?){15,18}(?!\d)",
}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def normalized(s):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", s).casefold()))

def tokens(s):
    return set(normalized(re.sub(r"\d+(?:[.,]\d+)*", " <n> ", s)).split())

def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0

def csv_bytes(rows):
    f = io.StringIO(newline="")
    writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode("utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("output_dir", type=pathlib.Path)
    parser.add_argument("--repo", type=pathlib.Path, default=pathlib.Path("."))
    args = parser.parse_args()
    original = args.source.read_bytes()
    if len(original) != 13293 or digest(original) != EXPECTED:
        raise ValueError("Source size or SHA does not match owner pin")
    reader = csv.DictReader(io.StringIO(original.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != COLUMNS:
        raise ValueError("Schema mismatch")
    rows = list(reader)
    assert len(rows) == 120 and all(set(r) == set(COLUMNS) and None not in r.values() for r in rows)
    assert len({r["id"] for r in rows}) == 120 and len({r["family_id"] for r in rows}) == 120
    assert all(r["label"] in LABELS and r["label_original"] in LABELS for r in rows)
    assert all(r["text"].strip() for r in rows)
    changes = sum(r["label"] != r["label_original"] for r in rows)
    assert changes == 7 and all(bool(r["label_note"]) == (r["label"] != r["label_original"]) for r in rows)
    dev = [r for r in rows if r["split"] == "human_dev"]
    val = [r for r in rows if r["split"] == "human_val"]
    expected_counts = {"purchase":19,"expense":18,"clarify":23}
    counts = {sp:dict(collections.Counter(r["label"] for r in subset)) for sp, subset in [("human_dev",dev),("human_val",val)]}
    assert all(v == expected_counts for v in counts.values()) and len(dev) + len(val) == 120
    assert not {r["family_id"] for r in dev} & {r["family_id"] for r in val}
    assert len({normalized(r["text"]) for r in rows}) == 120
    cross = [jaccard(tokens(a["text"]), tokens(b["text"])) for a in dev for b in val]
    assert not any(x >= .8 for x in cross)
    scans = {name:sum(any(re.search(pat,v) for v in r.values()) for r in rows) for name,pat in PRIVACY_PATTERNS.items()}
    if any(scans.values()):
        raise ValueError("Potential PII/secret detected; review privately, no text output.")
    historical = {}
    for src in SOURCES:
        p = args.repo / src
        raw = p.read_bytes()
        old = list(map(json.loads, raw.decode("utf-8").splitlines())) if p.suffix == ".jsonl" else list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))
        norms = {normalized(r["text"]) for r in old}
        ts = [tokens(r["text"]) for r in old]
        exact = sum(normalized(r["text"]) in norms for r in rows)
        mx, near = 0.0, 0
        for row in rows:
            a = tokens(row["text"])
            for t in ts:
                j = jaccard(a, t)
                mx = max(mx, j)
                near += j >= .8
        historical[src] = {"n":len(old), "sha256":digest(raw), "exact_normalized_rows":exact,"near_masked_pairs_ge_0_8":near,"max_masked_jaccard":mx}
        if exact or near:
            raise ValueError("Unexpected overlap with historical sources; audit without exposing text")
    payloads = {"kalimat-manusia-120.csv":original, "human_dev.csv":csv_bytes(dev), "human_val.csv":csv_bytes(val)}
    report = {
        "source_sha256":EXPECTED, "source_bytes":len(original), "n":len(rows), "counts":counts,
        "old_labels":dict(collections.Counter(r["label_original"] for r in rows)),
        "label_corrections":changes, "unique_normalized_texts":len({normalized(r["text"]) for r in rows}),
        "unique_families":len({r["family_id"] for r in rows}),
        "cross_split_families":0,"cross_split_exact":0,"cross_split_near_masked":0,"max_cross_split_jaccard":max(cross),
        "privacy_patterns_count_per_field":scans,
        "privacy_note":"Pattern checks only; owner authorized public fictional scenarios. No raw validation text emitted.",
        "historical_overlap":historical,
        "files":{name:{"sha256":digest(data),"bytes":len(data)} for name,data in payloads.items()},
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, data in payloads.items():
        dst = args.output_dir / name
        if dst.exists() and dst.read_bytes()!=data:
            raise ValueError("Refuse overwriting mismatched data")
        dst.write_bytes(data)
    (args.output_dir / "human_import_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report,sort_keys=True))

if __name__ == "__main__":
    main()

