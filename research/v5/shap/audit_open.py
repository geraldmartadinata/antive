"""Reproduce open-150 SHAP trace checks through actual read-only HTTP draft."""
import argparse
import csv
from datetime import date
from hashlib import sha256
from pathlib import Path
import json
from fastapi.testclient import TestClient
from app import app
from research.fx_replay_reference import frozen_v4_fx


def evaluate():
    source = Path(__file__).resolve().parents[3] / "research/intent-examples.csv"
    with source.open() as stream:
        cases = [row for row in csv.DictReader(stream) if row["split"] == "test"]
    rows = []
    with frozen_v4_fx(date(2026, 12, 26)), TestClient(app) as client:
        for case in cases:
            r = client.post("/api/parse", json={"text": case["text"], "today": "2026-12-26"})
            r.raise_for_status()
            out = r.json()
            draft = out["draft"]
            sh = draft["shap"]
            assert draft["transaction_written"] is False and draft["requires_confirmation"] is True
            assert out["intent"] == draft["intent"]
            if sh is None:
                assert draft["model"] is None
                rows.append({"id": case["id"], "final": out["intent"], "bypassed": True})
            else:
                dec = sh["decision"]
                rows.append({"id": case["id"], "final": out["intent"], "bypassed": False,
                             "old_u2_panel": dec["u2_intent"], "new_panel": dec["final_intent"],
                             "margin_additive_error": sh["contrast"]["additive_error"]})
    seen = [row for row in rows if not row["bypassed"]]
    return {"n": len(rows), "n_explained": len(seen), "n_bypassed": len(rows)-len(seen),
            "old_u2_proxy_mismatch": sum(row["old_u2_panel"] != row["final"] for row in seen),
            "new_mismatch": sum(row["new_panel"] != row["final"] for row in seen),
            "max_additive_error": max(row["margin_additive_error"] for row in seen),
            "source_sha256": sha256(source.read_bytes()).hexdigest(), "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(evaluate(), indent=2, sort_keys=True)+"\n"
    if args.output:
        args.output.write_text(report)
    else:
        print(report, end="")
