"""Build and validate the AI-authored V4c colloquial corpus (no human_val text output).

Each line in the scenario source is a phenomenon and a purchase/expense/clarify
contrast; derived lines specify the source human_dev family and label. No
validation text is used to author examples. Only deterministic duplicate
quarantine, field-level pattern scans and aggregate invariants access val.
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
import sys

from import_human import PRIVACY_PATTERNS, SOURCES, normalized, tokens, jaccard

LABELS = ("purchase", "expense", "clarify")
DEV_SHA = "5edac08e83d4fb96f165e3d20c5139ee61d1f73d35b35bae09e8f13379af04ee"
VAL_SHA = "74a2305b4c113720d4ce7ca0148b7f226257735baaf7fa6aeff47ee2808fe045"
OUT_FIELDS = ["id", "text", "label", "family_id", "source", "author_type", "phenomenon", "derived_from_family_id"]
MAX_NEAR = .8

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read_csv(path, expected=None):
    raw=path.read_bytes()
    if expected and sha(raw)!=expected:
        raise ValueError("Pinned corpus hash mismatch")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"),newline="")))

def records(path, derived_path, dev):
    result=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        fields=[x.strip() for x in line.split("|")]
        # Stable family IDs are explicit, not inferred from filtered line order.
        if len(fields)!=5 or not fields[0].startswith("v4c_synth_") or not all(fields):
            raise ValueError("Malformed scenario PSV")
        fam, phenotype, *texts=fields
        result.append((fam,[dict(id=f"{fam}_{lab}",text=t,label=lab,family_id=fam,
             source="ai_scenario",author_type="synthetic_ai",phenomenon=phenotype,derived_from_family_id="")
             for lab,t in zip(LABELS,texts,strict=True)]))
    for line in derived_path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        fields=[x.strip() for x in line.split("|")]
        fam, lab, phen, *texts=fields
        if len(fields)<4 or fam not in dev or dev[fam]["label"]!=lab or not all(fields):
            raise ValueError("Invalid human_dev family linkage")
        result.append((fam,[dict(id=f"{fam}_ai_{i+1}",text=t,label=lab,family_id=fam,
             source="ai_from_human_dev",author_type="synthetic_ai",phenomenon=phen,derived_from_family_id=fam)
             for i,t in enumerate(texts)]))
    if len({fam for fam,_ in result})!=len(result):
        raise ValueError("Repeated family in source")
    return result

def tags(rows):
    return [(r.get("family_id",""),normalized(r["text"]),tokens(r["text"])) for r in rows]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=pathlib.Path,default=pathlib.Path("."))
    p.add_argument("--data",type=pathlib.Path,required=True)
    p.add_argument("--output",type=pathlib.Path,required=True)
    p.add_argument("--scenarios",type=pathlib.Path,required=True)
    p.add_argument("--derived",type=pathlib.Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.repo.resolve()))
    from antive.ai.ml.antive_intent.v3.intent import normalized as v4_normalized
    dev_rows=read_csv(a.data/"human_dev.csv",DEV_SHA)
    val_rows=read_csv(a.data/"human_val.csv",VAL_SHA)
    assert len(dev_rows)==len(val_rows)==60
    assert {r["family_id"] for r in dev_rows}.isdisjoint(r["family_id"] for r in val_rows)
    dev={r["family_id"]:r for r in dev_rows}
    val_tags=tags(val_rows)
    val_norm={v4_normalized(r["text"]) for r in val_rows}
    dev_tags=tags(dev_rows)
    dev_norm={v4_normalized(r["text"]) for r in dev_rows}
    # Val membership only used mechanically for exclusion, no logged text/ID/pair.
    history=[]
    historical_norm=set()
    historical_meta={}
    for name in SOURCES:
        src=a.repo/name
        raw=src.read_bytes()
        rows=list(map(json.loads,raw.decode().splitlines())) if name.endswith(".jsonl") else read_csv(src)
        history.extend(tags(rows))
        historical_norm.update(v4_normalized(r["text"]) for r in rows)
        historical_meta[name]={"n":len(rows),"sha256":sha(raw)}
    draft=records(a.scenarios,a.derived,dev)
    # Process directly-derived families first, then generated contrast families
    # sorted by stable ID. This prevents a later synthetic scene splitting a
    # family that already contains an original human_dev example.
    draft.sort(key=lambda p:(p[0] not in dev,p[0]))
    kept=[]
    kept_tags=dev_tags.copy()
    kept_norm=dev_norm.copy()
    rejects=collections.Counter()
    stats=collections.Counter()
    max_val,max_historical,max_cross=0.,0.,0.
    for fam, rows in draft:
        reason=None
        local_norm=set()
        local_v4=set()
        for row in rows:
            raw=row["text"]
            nt=normalized(raw); vt=v4_normalized(raw); tk=tokens(raw)
            if any(re.search(pat,v) for pat in PRIVACY_PATTERNS.values() for v in row.values()):
                reason="privacy"
                break
            if not nt or nt in local_norm or vt in local_v4 or vt in kept_norm:
                reason="training_exact_norm"
                break
            # Dependency on val is strictly a predetermined exclusion gate.
            if vt in val_norm or any(nt==norm or jaccard(tk,toks)>=MAX_NEAR for _,norm,toks in val_tags):
                reason="validation_duplicate_exclusion"
                break
            if vt in historical_norm or any(nt==norm or jaccard(tk,toks)>=MAX_NEAR for _,norm,toks in history):
                reason="historical_overlap"
                break
            if any(nt==norm or (other_fam!=fam and jaccard(tk,toks)>=MAX_NEAR)
                   for other_fam,norm,toks in kept_tags):
                reason="cross_family_overlap"
                break
            local_norm.add(nt); local_v4.add(vt)
        if reason:
            rejects[reason]+=1
            continue
        kept.extend(rows)
        kept_tags.extend(tags(rows))
        kept_norm.update(local_v4)
    for row in kept:
        fam=row["family_id"]
        tk=tokens(row["text"])
        max_val=max(max_val,max(jaccard(tk,t) for _,_,t in val_tags))
        max_historical=max(max_historical,max(jaccard(tk,t) for _,_,t in history))
        max_cross=max(max_cross,max(jaccard(tk,t) for f,_,t in kept_tags if f!=fam))
        stats[row["phenomenon"]]+=1
    counts=collections.Counter(r["label"] for r in kept)
    assert len(kept)>=600 and all(counts[l]>=200 for l in LABELS)
    assert len({r["family_id"] for r in kept})>=200
    assert len({r["id"] for r in kept})==len(kept)
    assert len({v4_normalized(r["text"]) for r in dev_rows+kept})==len(dev_rows+kept)
    assert max_val<MAX_NEAR and max_historical<MAX_NEAR and max_cross<MAX_NEAR
    # No derived family may exist outside the imported human_dev.
    assert all(r["family_id"]==r["derived_from_family_id"] and dev[r["family_id"]]["label"]==r["label"]
        for r in kept if r["source"]=="ai_from_human_dev")
    a.output.mkdir(parents=True,exist_ok=True)
    buf=io.StringIO(newline="")
    w=csv.DictWriter(buf,fieldnames=OUT_FIELDS,lineterminator="\n")
    w.writeheader();w.writerows(kept)
    payload=buf.getvalue().encode()
    (a.output/"colloquial_train.csv").write_bytes(payload)
    # Export only accepted authored examples, never val-related rejected drafts.
    accepted={r["family_id"] for r in kept}
    for src,dest in [(a.scenarios,"colloquial_scenarios.psv"),(a.derived,"colloquial_derived.psv")]:
        text="\n".join(line for line in src.read_text(encoding="utf-8").splitlines()
          if line.strip() and line.split("|",1)[0] in accepted)+"\n"
        (a.output/dest).write_text(text,encoding="utf-8")
    report={
      "n_ai":len(kept),"n_human_dev":len(dev_rows),"fit_new_rows":len(kept)+len(dev_rows),
      "n_ai_by_label":dict(counts),"n_ai_families":len(accepted),
      "n_combined_new_families":len(accepted|dev.keys()),
      "direct_human_dev_families":len(accepted&dev.keys()),
      "n_ai_by_source":dict(collections.Counter(r["source"] for r in kept)),
      "n_ai_by_phenomenon":dict(stats),"draft_families":len(draft),
      "draft_rows":sum(len(rows) for _,rows in draft),"quarantined_families_by_reason":dict(rejects),
      "source_draft_hashes":{"scenario":sha(a.scenarios.read_bytes()),"derived":sha(a.derived.read_bytes())},
      "max_masked_jaccard_val":max_val,"max_masked_jaccard_historical":max_historical,"max_masked_jaccard_cross_new":max_cross,
      "exact_train_duplicates_v4_norm":0,"cross_family_near_ge_0_8":0,
      "val_overlap_exact_or_near_ge_0_8":0,"historical_overlap_exact_or_near_ge_0_8":0,
      "privacy_field_matches":0,"historical_sources":historical_meta,
      "human_dev_sha256":DEV_SHA,"human_val_sha256":VAL_SHA,
      "csv_sha256":sha(payload),"csv_bytes":len(payload),
      "owner_human_data_note":"120 kalimat uji yang ditulis manusia; data pengembangan, bukan holdout. Hanya human_dev untuk belajar; human_val digunakan untuk exclusion mekanis ini tanpa mencetak teks dan untuk satu penilaian per eksperimen oleh A5.",
      "limitation":"Sumber simulasi tunggal dan desain AI; overlap Jaccard hanyalah pemeriksaan heuristik, bukan bukti independensi semantik.",
    }
    (a.output/"colloquial_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,sort_keys=True))

if __name__=="__main__":
    main()
