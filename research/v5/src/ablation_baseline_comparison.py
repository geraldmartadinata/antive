"""Paired baseline layer comparison for M2; read-only predictions, no model training."""
from __future__ import annotations
from . import train as core
from .ablation import _checkpoint_predictions
from .ablation_metrics import paired_report
import argparse,csv,io,json
from pathlib import Path
import math

BASELINE="65cabdb553c9c162741453dcf3ae2f29c1e6fa25"

def fixed_fold(folder,system,part,plan_hash,rows_by_id,gate):
    marker=json.loads((folder/"complete.json").read_bytes())
    expected={"outer_eval.jsonl","grid.json"}
    if set(marker["files"])!=expected or any(core.digest((folder/name).read_bytes())!=digest for name,digest in marker["files"].items()):
        raise ValueError(f"Corrupt fixed baseline {folder}")
    identity=marker["identity"]
    if any(identity.get(k)!=gate[k] for k in ("gate1_commit","corpus_sha256","protocol_sha256")) or identity["baseline_commit"]!=BASELINE or identity["system"]!=system or identity["fold"]!=part["fold"] or identity["plan_sha256"]!=plan_hash:
        raise ValueError(f"Baseline identity mismatch {folder}")
    values=[json.loads(line) for line in (folder/"outer_eval.jsonl").read_text(encoding="utf-8").splitlines()]
    actual=[v["id"] for v in values]
    if len(actual)!=len(part["eval_ids"]) or set(actual)!=set(part["eval_ids"]):raise ValueError("Baseline OOF ids mismatch")
    guard={};logits=[]
    for v in values:
        r=rows_by_id[v["id"]]
        if (v["gold"]!=r["label"] or v["family_id"]!=r["family_id"] or v["labels"]!=list(core.LABELS) or
           v["system"]!=system or v["phase"]!="outer_eval" or v["outer_fold"]!=part["fold"] or
           v["fold_plan_sha256"]!=plan_hash or v["train_group_sha256"]!=part["train_group_sha256"] or v["heldout_group_sha256"]!=part["heldout_group_sha256"]):
            raise ValueError("Baseline OOF provenance mismatch")
        if v["prediction"] not in core.LABELS:raise ValueError("Bad baseline label")
        guard[r["id"]]=v["prediction"]
        if system=="B0":
            if v["logits"] is not None:raise ValueError("Invented rules logits")
        else:
            if len(v["logits"])!=3 or not all(math.isfinite(x) for x in v["logits"]):raise ValueError("Invalid V4 raw logits")
            logits.append(v["logits"])
    raw=None if system=="B0" else {rid:core.LABELS[int(k)] for rid,k in zip(actual,core.argmax(logits),strict=True)}
    return guard,raw

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=Path("research/v5/data/intent_corpus.csv"))
    p.add_argument("--oof",type=Path,default=Path("research/v5/results/oof"))
    p.add_argument("--ablation",type=Path,default=Path("research/v5/results/ablation"))
    p.add_argument("--figures",type=Path,default=Path("research/v5/figures"))
    p.add_argument("--gate1-commit",required=True);p.add_argument("--corpus-sha256",required=True);p.add_argument("--protocol-sha256",required=True)
    a=p.parse_args();gate=core.check_gate(a.gate1_commit,a.input,a.corpus_sha256,a.protocol_sha256)
    rows=[r for r in core.load_rows(a.input) if r["split"]=="train"]
    by_id={r["id"]:r for r in rows};plan=core.make_fold_plan(rows)
    plan_hash=core.digest(core.json_bytes(plan))
    if (a.oof/"fold_plan.json").read_bytes()!=core.json_bytes(plan):raise ValueError("Different baseline plan bytes")
    preds={k:{} for k in ("B0_rules","B1_V4_raw","B1_V4_guard","B2_raw","L1_raw","L2_raw","L3_raw")}
    def merge(key,mapping):
        if set(preds[key])&set(mapping):raise ValueError("Overlapping outer fold ids")
        preds[key].update(mapping)
    for part in plan["outer"]:
        fold=part["fold"]
        for system in ("B0","B1"):
            guard,raw=fixed_fold(a.oof/system/f"outer_{fold}",system,part,plan_hash,by_id,gate)
            merge("B0_rules" if system=="B0" else "B1_V4_guard",guard)
            if raw is not None:merge("B1_V4_raw",raw)
        for system in ("B2","L1","L2","L3"):
            folder=(a.oof if system in ("B2","L1") else a.ablation)/system/f"outer_{fold}"
            result=_checkpoint_predictions(folder,system,plan,part,by_id,gate)
            if result is None:raise ValueError(f"Missing fold {folder}")
            merge(system+"_raw",result[0])
    report=paired_report(rows,preds,reference="B0_rules")
    stages={"B0_rules":"rules_only","B1_V4_raw":"raw_argmax","B1_V4_guard":"historical_v4_threshold_and_gate","B2_raw":"raw_argmax","L1_raw":"raw_argmax","L2_raw":"raw_argmax","L3_raw":"raw_argmax"}
    report.update({"set_name":"v5_train_grouped_oof","phase":"classification_layers_not_http","stage_by_system":stages,"gate":gate,"base_plan_sha256":plan_hash,
                   "interpretation":"Comparison over identical 1500 synthetic authored rows and 300 families; B0 is rules-only and model outputs are raw unless stated. Not calibrated or full HTTP; cannot infer behavioral improvement."})
    core.atomic_json(a.ablation/"baseline_layer_comparison.json",report)
    fields=("system","stage","n","families","macro_f1","ci95_low","ci95_high","delta_vs_rules","delta_ci_low","delta_ci_high","false_expense","nonexpense_n","false_expense_rate","false_rate_ci_low","false_rate_ci_high")
    buf=io.StringIO(newline="");w=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n");w.writeheader()
    for name,system in report["systems"].items():
        f=system["metrics"]["macro_f1"];d=system["delta_vs_reference"]["macro_f1"];rate=system["metrics"]["false_expense_rate"]
        w.writerow(dict(system=name,stage=stages[name],n=report["n"],families=report["n_families"],macro_f1=f["estimate"],ci95_low=f["ci95"][0],ci95_high=f["ci95"][1],delta_vs_rules=d["estimate"],delta_ci_low=d["ci95"][0],delta_ci_high=d["ci95"][1],false_expense=system["metrics"]["false_expense_count"]["estimate"],nonexpense_n=sum(r["label"]!="expense" for r in rows),false_expense_rate=rate["estimate"],false_rate_ci_low=rate["ci95"][0],false_rate_ci_high=rate["ci95"][1]))
    core.atomic_bytes(a.figures/"baseline_layers.csv",buf.getvalue().encode())
    print(buf.getvalue())
if __name__=="__main__":main()
