"""Paired development comparison from exact restored raw/calibrated checkpoints.

No tuning, training or architecture selection. Baseline rule/guard stages are
explicitly distinguished from raw and calibrated pre-guard model stages.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
from research.v5.src import calibration as cal
from research.v5.src.calibration_aggregate import read_fold, compare_systems, write_exact
from research.v5.src.eval_metrics import LABELS, summarize


def baseline(root,system,plan,plan_hash):
    rows=[];sources=[]
    for fold in plan["outer"]:
        k=fold["fold"];path=root/system/f"outer_{k}"
        complete=json.loads((path/"complete.json").read_bytes())
        identity=complete["identity"]
        if identity["system"]!=system or identity["fold"]!=k or identity["plan_sha256"]!=plan_hash:
            raise ValueError("Baseline checkpoint identity mismatch")
        raw_hash,items=cal.load_oof(path/"outer_eval.jsonl")
        if raw_hash!=complete["files"]["outer_eval.jsonl"]:
            raise ValueError("Baseline OOF hash mismatch")
        ids=set(fold["eval_ids"]);seen=set()
        for item in items:
            i=item["id"]
            if (i in seen or i not in ids or item["family_id"]!=plan["id_family"].get(i)
                    or item["outer_fold"]!=k or item["inner_fold"] is not None or item["phase"]!="outer_eval"
                    or item["system"]!=system or item["fold_plan_sha256"]!=plan_hash
                    or item["train_group_sha256"]!=fold["train_group_sha256"]
                    or item["heldout_group_sha256"]!=fold["heldout_group_sha256"]
                    or item["gold"] not in LABELS or item["prediction"] not in LABELS):
                raise ValueError("Baseline OOF coverage/provenance mismatch")
            seen.add(i)
            if system=="B0":
                stages={"raw":item["prediction"]} # rules-only B0, not a probability model.
            else:
                logits=item["logits"];labels=item["labels"]
                cal.check_logits(logits,tuple(labels))
                # Historic V4 ties follow its original class column order.
                raw=labels[max(range(3),key=lambda j:logits[j])]
                if item.get("threshold_prediction") not in LABELS:
                    raise ValueError("B1 threshold trace unavailable")
                stages={"raw":raw,"threshold":item["threshold_prediction"],"v4_guard":item["prediction"]}
            rows.append({"id":i,"family_id":item["family_id"],"gold":item["gold"],"stages":stages})
        if seen!=ids:
            raise ValueError("Baseline OOF incomplete")
        sources.append({"fold":k,"outer_sha256":raw_hash,"complete_sha256":sha256((path/"complete.json").read_bytes()).hexdigest()})
    rows.sort(key=lambda r:r["id"])
    if len(rows)!=len(plan["id_family"]) or {r["id"] for r in rows}!=set(plan["id_family"]):
        raise ValueError("Baseline pooled rows do not fully cover plan")
    return rows,sources


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",required=True,type=Path)
    p.add_argument("--a1-root",required=True,type=Path);p.add_argument("--a2-root",required=True,type=Path)
    p.add_argument("--calibration-root",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    raw=args.plan.read_bytes();plan=json.loads(raw);cal.validate_plan(plan)
    plan_hash=sha256(raw).hexdigest()
    data={};sources={}
    for s in ("B0","B1"):
        data[s],sources[s]=baseline(args.a1_root,s,plan,plan_hash)
    for s in ("B2","L1","L2","L3"):
        root=args.a1_root if s in ("B2","L1") else args.a2_root
        folds=[read_fold(root,args.calibration_root,args.plan,plan,k,s) for k in range(1,6)]
        data[s]=sorted([r for rows,_ in folds for r in rows],key=lambda row:row["id"])
        sources[s]=[meta for _,meta in folds]
    comparisons={}
    # Compare identical stage meanings. B0 is rules-only, no probability/threshold.
    for old,new,stages in (("B0","L1",("raw",)),("B0","B2",("raw",)),
                           ("B1","L1",("raw","threshold")),("B2","L1",("raw","threshold")),
                           ("L1","L2",("raw","threshold")),("L1","L3",("raw","threshold"))):
        comparisons[f"{new}_minus_{old}"]={stage:compare_systems(data[old],data[new],stage) for stage in stages}
    result={"schema":1,"fold_plan_sha256":plan_hash,"sources":sources,
            "baseline_development":{"B0_rules_only":summarize(data["B0"],"raw"),
                                    "B1_raw":summarize(data["B1"],"raw"),"B1_threshold":summarize(data["B1"],"threshold"),
                                    "B1_v4_guard":summarize(data["B1"],"v4_guard")},
            "comparisons":comparisons,"script_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
            "note":"Same 1500 development rows / 300 held-out families, paired 5000 family draws. B0 raw label is rules only; B1 raw/threshold/guard explicit. Candidate stages are pre-guard. Not pooled HTTP, not locked, no architecture selected."}
    write_exact(args.output,(json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(json.dumps({"baseline":{k:{"macro_f1":v["macro_f1"],"false_expense":v["false_expense"]} for k,v in result["baseline_development"].items()},
                      "paired_macro_f1":{k:{s:v["macro_f1"] for s,v in t.items()} for k,t in comparisons.items()}},ensure_ascii=False))


if __name__=="__main__":
    main()
