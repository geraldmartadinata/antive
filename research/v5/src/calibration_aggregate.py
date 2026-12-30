"""Pool all five outer-evaluation folds; no refit or parameter selection.

Uses exact raw OOF and calibration checkpoints. Every development family appears
once in pooled evaluation; per-fold T/threshold stays fixed. Reports pre-guard
metrics; real HTTP guard/draft metrics are separate A5 evidence.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from research.v5.src import calibration as cal
from research.v5.src.calibration_checkpoint import verify_checkpoint
from research.v5.src.eval_metrics import LABELS, POS, COST, REPLICATES, SEED, summarize, paired_delta, interval, vectors, wilson


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_fold(raw_root,cal_root,plan_path,plan,k,system):
    source=raw_root/system/f"outer_{k}"
    verified=verify_checkpoint(source,plan_path,system,k)
    prefix=cal_root/system/f"outer_{k}"
    path=prefix.with_suffix(".json")
    export_path=prefix.with_suffix(".export.json")
    report=json.loads(path.read_bytes())
    export=json.loads(export_path.read_bytes())
    if (export["calibration_report_sha256"]!=digest(path) or export["raw_files"]!=verified["files"]
            or report["input_sha256"]["outer_eval"]!=verified["files"]["outer_eval.jsonl"]
            or report["input_sha256"]["inner_oof"]!=verified["files"]["inner_oof.jsonl"]
            or report["fold_plan_sha256"]!=verified["identity"]["plan_sha256"]
            or report["outer_fold"]!=k or report["system"]!=system):
        raise ValueError("Calibration/raw source hashes or identity mismatch")
    t=report["temperature_fit_inner_only"]["temperature"]
    thresholds={key:report["threshold_fit_inner_only"]["selected"][key] for key in ("purchase","expense")}
    if t!=export["temperature"] or thresholds!=export["thresholds"]:
        raise ValueError("Exported T/threshold mismatch")
    raw_hash,raw=cal.load_oof(source/"outer_eval.jsonl")
    if raw_hash!=verified["files"]["outer_eval.jsonl"]:
        raise ValueError("Raw OOF digest changed")
    part=next(p for p in plan["outer"] if p["fold"]==k)
    ids=set(part["eval_ids"])
    predictions={r["id"]:r for r in report["outer_eval_predictions"]}
    if set(predictions)!=ids or len(predictions)!=len(report["outer_eval_predictions"]):
        raise ValueError("Calibration output OOF coverage invalid")
    seen=set();rows=[]
    for row in raw:
        case_id=row["id"]
        if (case_id not in ids or case_id in seen or row["family_id"]!=plan["id_family"].get(case_id)
                or row["family_id"] not in part["eval_families"] or row["phase"]!="outer_eval"
                or row["outer_fold"]!=k or row["inner_fold"] is not None or row["system"]!=system
                or row["fold_plan_sha256"]!=report["fold_plan_sha256"]
                or row["heldout_group_sha256"]!=part["heldout_group_sha256"]
                or row["train_group_sha256"]!=part["train_group_sha256"]):
            raise ValueError("Outer OOF member provenance mismatch")
        seen.add(case_id)
        logits=cal.check_logits(row["logits"],tuple(row["labels"]))
        probs=cal.probabilities(logits,t)
        before=cal.probabilities(logits)
        expected={"raw":cal.choose_argmax(before),"calibrated_raw":cal.choose_argmax(probs),
                  "threshold":cal.threshold_prediction(probs,thresholds["purchase"],thresholds["expense"])}
        previous=predictions[case_id]
        if (previous["gold"]!=row["gold"] or previous["family_id"]!=row["family_id"] or previous["stages"]!=expected
                or max(abs(a-b) for a,b in zip(previous["raw_probabilities"],before,strict=True))>1e-12
                or max(abs(a-b) for a,b in zip(previous["calibrated_probabilities"],probs,strict=True))>1e-12):
            raise ValueError("Recomputed probabilities/threshold do not match archived fold")
        rows.append({"id":case_id,"family_id":row["family_id"],"gold":row["gold"],"logits":logits,"temperature":t,
                     "purchase":thresholds["purchase"],"expense":thresholds["expense"],"fold":k,
                     "stages":expected,"calibrated_probabilities":probs})
    if seen!=ids:
        raise ValueError("Raw OOF incomplete")
    raw_metrics=report["outer_eval_hard"]["raw"]
    gated=report["outer_eval_hard"]["threshold"]
    return rows,{"fold":k,"n":len(rows),"families":len(part["eval_families"]),"temperature":t,"thresholds":thresholds,
                 "raw_macro_f1":raw_metrics["macro_f1"],"threshold_macro_f1":gated["macro_f1"],
                 "raw_false_expense":raw_metrics["false_expense"],"threshold_false_expense":gated["false_expense"],
                 "gold_non_expense":gated["gold_non_expense"],
                 "nll_before":report["outer_eval_probability"]["before"]["nll"],
                 "nll_after":report["outer_eval_probability"]["after"]["nll"],
                 "calibration_sha256":digest(path),"export_sha256":digest(export_path),
                 "raw_outer_sha256":raw_hash,"raw_complete_sha256":digest(source/"complete.json")}


def paired_variable(rows,replicates=REPLICATES,seed=SEED):
    """Pooled probability sufficient statistics + paired family resampling.
    
    Temperature and thresholds vary by outer fold; family belongs to one fold.
    """
    families=defaultdict(list)
    for row in rows:
        families[row["family_id"]].append(row)
    if not families:
        raise ValueError("No families")
    stats=[]
    for family in sorted(families):
        group=families[family]
        parameters={(r["fold"],r["temperature"],r["purchase"],r["expense"]) for r in group}
        if len(parameters)!=1:
            raise ValueError("Family appears with different fold parameters")
        _,t,p,e=next(iter(parameters))
        stats.append(cal._dense_counts_for_group(group,t,p,e))
    width=len(stats[0][0])
    def add_pair(dest,pair):
        for target,source in zip(dest,pair,strict=True):
            for i,v in enumerate(source):
                target[i]+=v
    aggregated=[[0.]*width for _ in range(2)]
    for pair in stats:
        add_pair(aggregated,pair)
    before,after=map(cal._summary_with_hard,aggregated)
    p_before,p_after=[cal.probability_summary(a[:3+3*cal.BINS]) for a in aggregated]
    series=defaultdict(list);rng=Random(seed)
    def delta(a,b):return a-b if a is not None and b is not None else None
    for _ in range(replicates):
        sample=[[0.]*width for _ in range(2)]
        for _ in stats:
            add_pair(sample,rng.choice(stats))
        a,b=map(cal._summary_with_hard,sample)
        for key in a:
            series[(key,"before")].append(a[key]);series[(key,"after")].append(b[key])
            series[(key,"delta")].append(delta(b[key],a[key]))
    intervals={key:{"before":before[key],"before_ci95":interval(series[key,"before"]),
                    "after":after[key],"after_ci95":interval(series[key,"after"]),
                    "delta_after_minus_before":delta(after[key],before[key]),"paired_delta_ci95":interval(series[key,"delta"])}
                for key in before}
    return {"n_rows":len(rows),"n_families":len(families),"bootstrap_replicates":replicates,"seed":seed,
            "probability":{"before":p_before,"after":p_after},"paired_metrics":intervals}


def pooled_risk_grid(rows):
    """Same descriptive threshold sweep on per-fold calibrated probabilities."""
    grid=[]
    for p in cal.THRESHOLDS:
        for e in cal.THRESHOLDS:
            m=[0]*9
            for row in rows:
                label=cal.threshold_prediction(row["calibrated_probabilities"],p,e)
                m[3*POS[row["gold"]]+POS[label]]+=1
            v=vectors(m)
            n=sum(m);nonexpense=sum(m[:3])+sum(m[6:]);fe=m[1]+m[7]
            covered=sum(m[j] for j in (0,1,3,4,6,7));wrong_covered=sum(m[j] for j in (1,3,6,7))
            grid.append({"purchase":p,"expense":e,"n":n,"cost_total":sum(m[i*3+j]*COST[i][j] for i in range(3) for j in range(3)),
                         "mean_cost":v["mean_cost"],"macro_f1":v["macro_f1"],"coverage":v["coverage"],
                         "risk":v["selective_risk"],"false_expense":fe,"gold_non_expense":nonexpense,
                         "false_expense_rate":fe/nonexpense if nonexpense else None,"false_expense_ci95_wilson":wilson(fe,nonexpense),
                         "coverage_ci95_wilson":wilson(covered,n),"risk_ci95_wilson":wilson(wrong_covered,covered)})
    return grid


def aggregate_system(raw_root,cal_root,plan_path,plan,system,replicates=REPLICATES):
    all_rows=[];folds=[]
    for k in range(1,6):
        rows,meta=read_fold(raw_root,cal_root,plan_path,plan,k,system)
        all_rows.extend(rows);folds.append(meta)
    if len(all_rows)!=len(plan["id_family"]) or {r["id"] for r in all_rows}!=set(plan["id_family"]):
        raise ValueError("Pooled evaluation does not cover full train exactly once")
    if len({r["id"] for r in all_rows})!=len(all_rows):
        raise ValueError("Pooled evaluation duplicates")
    all_rows.sort(key=lambda row:row["id"])
    report={"system":system,"n":len(all_rows),"n_families":len(set(r["family_id"] for r in all_rows)),
            "fold_plan_sha256":digest(plan_path),"folds":folds,
            "hard_pre_guard":{stage:summarize(all_rows,stage,replicates) for stage in ("raw","calibrated_raw","threshold")},
            "calibration":paired_variable(all_rows,replicates),
            "risk_coverage_grid_descriptive":pooled_risk_grid(all_rows),
            "note":"All five outer evaluation folds. Per-fold T/threshold originated from inner OOF, never pooled/outer tuning. Pooled ECE uses pooled bin counts, not average of per-fold ECES. Synthetic development, not HTTP or locked evidence."}
    return report,all_rows


def compare_systems(a,b,stage,replicates=REPLICATES):
    aa=[{**row,"stages":{"http":row["stages"][stage]}} for row in a]
    bb=[{**row,"stages":{"http":row["stages"][stage]}} for row in b]
    return paired_delta(aa,bb,replicates)


def write_exact(path,data):
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("Existing aggregate differs; preserve old evidence in separate path")
    else:
        cal.atomic_bytes(path,data)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",required=True,type=Path)
    p.add_argument("--a1-root",required=True,type=Path)
    p.add_argument("--a2-root",required=True,type=Path)
    p.add_argument("--calibration-root",required=True,type=Path)
    p.add_argument("--systems",default="B2,L1,L2,L3")
    p.add_argument("--output-dir",required=True,type=Path)
    args=p.parse_args()
    plan=json.loads(args.plan.read_bytes());cal.validate_plan(plan)
    systems=args.systems.split(",")
    if len(set(systems))!=len(systems) or any(s not in ("B2","L1","L2","L3") for s in systems):
        raise ValueError("Invalid systems")
    gathered={}
    for s in systems:
        raw_root=args.a1_root if s in ("B2","L1") else args.a2_root
        report,rows=aggregate_system(raw_root,args.calibration_root,args.plan,plan,s)
        gathered[s]=rows
        prob=report["calibration"]["probability"]
        output=args.output_dir/f"aggregate_{s}.json"
        reliability=cal.reliability_csv(prob["before"],prob["after"]).encode()
        risk=cal.risk_coverage_csv(report["risk_coverage_grid_descriptive"]).encode()
        report["csv_sha256"]={"reliability":sha256(reliability).hexdigest(),"risk_coverage":sha256(risk).hexdigest()}
        report["script_sha256"]=digest(Path(__file__))
        write_exact(output.with_suffix(".reliability.csv"),reliability)
        write_exact(output.with_suffix(".risk_coverage.csv"),risk)
        write_exact(output,(json.dumps(report,indent=2,allow_nan=False)+"\n").encode())
        print(json.dumps({"system":s,"n":report["n"],"families":report["n_families"],
                          "raw":{k:report["hard_pre_guard"]["raw"][k] for k in ("macro_f1","false_expense")},
                          "threshold":{k:report["hard_pre_guard"]["threshold"][k] for k in ("macro_f1","false_expense")},
                          "nll":report["calibration"]["paired_metrics"]["nll"],"ece":report["calibration"]["paired_metrics"]["ece"]}))
    if set(systems)=={"B2","L1","L2","L3"}:
        comparisons={}
        for older,newer in (("B2","L1"),("L1","L2"),("L1","L3")):
            comparisons[f"{newer}_minus_{older}"]={stage:compare_systems(gathered[older],gathered[newer],stage) for stage in ("raw","threshold")}
        write_exact(args.output_dir/"paired_systems.json",(json.dumps({
            "schema":1,"fold_plan_sha256":digest(args.plan),"comparisons":comparisons,
            "note":"Paired 95% bootstrap per family; compared pre-guard raw and calibrated threshold stages, not HTTP or locked."},
            indent=2,allow_nan=False)+"\n").encode())


if __name__=="__main__":
    main()
