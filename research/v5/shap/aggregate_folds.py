"""Pool five G1 open HTTP folds and compute paired family bootstrap vs B1."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

from research.v5.shap import audit_fold as fold
from research.v5.src import calibration as cal, eval_metrics as em


def load_complete(fold_root,corpus,plan_path):
    if fold.digest(corpus)!=fold.G1_CORPUS_SHA:
        raise ValueError("Not the G1 fictional corpus; no locked evaluation.")
    with Path(corpus).open(encoding="utf-8",newline="") as stream:
        corpus_rows=[r for r in csv.DictReader(stream) if r["split"]=="train"]
    gold={r["id"]:(r["family_id"],r["label"],r["slice"]) for r in corpus_rows}
    if len(gold)!=1500 or len({g[0] for g in gold.values()})!=300:
        raise ValueError("Expected exact G1 train families and rows.")
    plan=fold.load_json(plan_path);reviewed=cal.validate_plan(plan);plan_sha=fold.digest(plan_path)
    if plan["id_family"]!={i:r[0] for i,r in gold.items()}:
        raise ValueError("Plan/corpus family membership mismatch.")
    by_system={};report_sha={};candidate_app=set()
    for system in fold.SYSTEMS:
        seen=set();rows=[];report_sha[system]={}
        for k in range(1,6):
            path=Path(fold_root)/system/f"outer_{k}.json";marker=path.with_suffix(".sha256")
            if not (path.is_file() and marker.is_file() and marker.read_text().strip()==fold.digest(path)):
                raise ValueError(f"Missing or tampered fold checkpoint {system}/{k}.")
            q=fold.load_json(path);identity=q["identity"];part_rows=q["rows"]
            if (identity["system"]!=system or identity["fold"]!=k or identity["plan_sha256"]!=plan_sha
                    or identity["corpus_sha256"]!=fold.G1_CORPUS_SHA):
                raise ValueError("Fold report identity mismatch.")
            ids={r["id"] for r in part_rows}
            if ids!=reviewed[k][2] or seen&ids or len(ids)!=len(part_rows):
                raise ValueError("Exact held-out membership or duplicate row failure.")
            for r in part_rows:
                if (r["family_id"],r["gold"],r["slice"])!=gold[r["id"]]:
                    raise ValueError("Fold row differs from frozen corpus.")
            seen|=ids;rows+=part_rows;report_sha[system][str(k)]=fold.digest(path)
            if system=="B1":
                if identity.get("baseline_commit")!=fold.V4_SHA:raise ValueError("Incorrect V4 baseline.")
            else:
                candidate_app.add(identity["source_commit"])
        if seen!=set(gold):raise ValueError("Missing pooled held-out rows.")
        by_system[system]=sorted(rows,key=lambda r:r["id"])
    if len(candidate_app)!=1:raise ValueError("Candidate app source commits differ across folds.")
    return by_system,report_sha,next(iter(candidate_app))


def paired_http(baseline,candidate,replicates=5000):
    if [(r["id"],r["gold"],r["family_id"]) for r in baseline]!=[(r["id"],r["gold"],r["family_id"]) for r in candidate]:
        raise ValueError("Paired HTTP rows differ in identity.")
    paired=[{**a,"_candidate":b} for a,b in zip(baseline,candidate,strict=True)]
    strata=[[em.matrix(group,"http")+em.matrix([r["_candidate"] for r in group],"http")
             for group in groups] for groups in em.buckets(paired)]
    def values(m):
        v=em.vectors(m);n=m[0]+m[1]+m[2]+m[6]+m[7]+m[8]
        return {k:v[k] for k in ("macro_f1","accuracy","mean_cost","purchase_recall","expense_recall","clarify_recall")} | {
            "false_expense_rate":(m[1]+m[7])/n if n else None}
    def diff(a,b):return {k:(b[k]-a[k] if a[k] is not None and b[k] is not None else None) for k in a}
    before=values(em.matrix(baseline,"http"));after=values(em.matrix(candidate,"http"));point=diff(before,after)
    series=defaultdict(list)
    for sample in em.sample_matrices(strata,replicates):
        for key,value in diff(values(sample[:9]),values(sample[9:])).items():series[key].append(value)
    return {"n":len(baseline),"families":len({r["family_id"] for r in baseline}),
            "replicates":replicates,"seed":em.SEED,"unit":"family_id",
            "metrics":{k:{"B1":before[k],"candidate":after[k],"candidate_minus_B1":point[k],
                          "paired_ci95":em.interval(series[k])} for k in point}}


def report(by_system,report_sha,app_commit,replicates=5000):
    pooled={system:em.summarize(rows,"http",replicates) for system,rows in by_system.items()}
    compared={system:paired_http(by_system["B1"],by_system[system],replicates)
              for system in fold.SYSTEMS if system!="B1"}
    ordering=sorted((s for s in fold.SYSTEMS if s!="B1"),
                    key=lambda s:(pooled[s]["false_expense"],pooled[s]["mean_cost"],-pooled[s]["macro_f1"],s))
    return {"scope":"G1 open five-fold development only, not locked evaluation",
            "app_commit":app_commit,"baseline_commit":fold.V4_SHA,
            "fold_sha256":report_sha,"pooled_http":pooled,"paired_vs_B1":compared,
            "development_order_by_false_expense_cost_f1":ordering,
            "selection_note":"Architecture ordering only; coordinator determines final C, full train and freeze; release gate independent."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("fold-root","corpus","plan","output"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    by_system,source,app_commit=load_complete(a.fold_root,a.corpus,a.plan)
    identity={"corpus_sha256":fold.digest(a.corpus),"plan_sha256":fold.digest(a.plan),
              "fold_sha256":source,"script_sha256":fold.digest(__file__),"metrics_sha256":fold.digest(em.__file__)}
    marker=a.output.with_suffix(".sha256")
    if a.output.exists() or marker.exists():
        if not (a.output.is_file() and marker.is_file() and marker.read_text().strip()==fold.digest(a.output)
                and fold.load_json(a.output)["identity"]==identity):
            raise ValueError("Pooled checkpoint differs; no overwrite.")
        print("Verified pooled checkpoint");return
    result=report(by_system,source,app_commit)
    fold.save_checkpoint(a.output,identity,result)
    print(json.dumps({s:{"f1":m["macro_f1"],"false_expense":m["false_expense"],"mean_cost":m["mean_cost"],
                        "paired_f1_delta":result["paired_vs_B1"].get(s,{}).get("metrics",{}).get("macro_f1")}
                      for s,m in result["pooled_http"].items()},indent=2))

if __name__=="__main__":main()
