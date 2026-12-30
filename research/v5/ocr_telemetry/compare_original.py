"""Exact deterministic field comparison to frozen M4 synthetic checkpoint."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

BASE_SHA="e08488d54f9222923e8b4a84eed01b9eb6dd676307ecad134057275661ec5013"
BASE_SOURCE="2fdf6de7926132f1877850054c7eee6bfebdcb6145b5a033ddae3ec5c20afd12"
MANIFEST_SHA="c5432f920138d77ccc9565b747128d0c35d7e13ed7a4bbb762f97d7cf6f3a9d6"
STABLE_FIELDS=("id","angle","sha256","gold","estimate_degrees","lines","before","after",
               "before_status","after_status")


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def load(path):
    raw=[json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]
    meta,rows=raw[0],raw[1:]
    assert len(rows)==280 and len({(r["id"],r["angle"]) for r in rows})==280
    assert all(set(r)==set(STABLE_FIELDS)|{"ocr_seconds"} for r in rows)
    return meta,sorted(({k:r[k] for k in STABLE_FIELDS} for r in rows),key=lambda r:(r["id"],r["angle"]))


def canonical(rows):
    return sha256(json.dumps(rows,sort_keys=True,separators=(",",":"),ensure_ascii=False,
                              allow_nan=False).encode()).hexdigest()


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--original",type=Path,required=True)
    p.add_argument("--replay",type=Path,required=True)
    p.add_argument("--patched-source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    assert digest(a.original)==BASE_SHA
    bm,br=load(a.original)
    cm,cr=load(a.replay)
    assert bm["source_sha256"]==BASE_SOURCE and bm["dataset_sha256"]==MANIFEST_SHA
    assert cm["source_sha256"]==digest(a.patched_source) and cm["source_sha256"]!=BASE_SOURCE
    assert {k:v for k,v in bm.items() if k!="source_sha256"}=={k:v for k,v in cm.items() if k!="source_sha256"}
    mismatches=[]
    for old,new in zip(br,cr,strict=True):
        assert (old["id"],old["angle"],old["sha256"],old["gold"])==(new["id"],new["angle"],new["sha256"],new["gold"])
        changed=[k for k in STABLE_FIELDS if old[k]!=new[k]]
        if changed:
            mismatches.append({"synthetic_id":old["id"],"angle":old["angle"],"fields":changed})
    counts={str(a):dict(Counter(r["after_status"] for r in cr if r["angle"]==a)) for a in sorted({r["angle"] for r in cr})}
    report={"scope":"M4 280 fictional images, baseline stable checkpoint fields; no real receipts",
        "baseline_checkpoint_sha256":digest(a.original),"replay_checkpoint_sha256":digest(a.replay),
        "baseline_source_sha256":bm["source_sha256"],"patched_source_sha256":cm["source_sha256"],
        "same_models_versions_threads_manifest":True,"fixture_manifest_sha256":MANIFEST_SHA,
        "stable_fields":STABLE_FIELDS,"excluded_only":"ocr_seconds (timing); source_sha256 intentionally changes in header",
        "n":280,"exact_rows":280-len(mismatches),"mismatch_rows":len(mismatches),
        "baseline_canonical_sha256":canonical(br),"replay_canonical_sha256":canonical(cr),
        "synthetic_mismatches":mismatches,"after_by_angle":counts,
        "same_price_before_after":sum(r["before"]==s["before"] and r["after"]==s["after"] for r,s in zip(br,cr,strict=True)),
        "after_correct":sum(r["after_status"]=="correct" for r in cr),
        "baseline_output_scope":"Archived fixture checkpoint has prices/statuses, line counts and angle estimates; no full OCR text/item or box arrays stored, so equality applies to all saved stable fields only.",
        "exact":not mismatches}
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(0 if report["exact"] else 1)


if __name__=="__main__":
    main()
