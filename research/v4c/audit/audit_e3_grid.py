"""Check aggregate E3 threshold grid only (no per-row tuning replay or val)."""
import argparse,json,hashlib,gzip
from fractions import Fraction
from pathlib import Path

def stats(cm):
    if len(cm)!=9 or not all(type(n) is int and n>=0 for n in cm):
        raise ValueError("Expected flattened 3x3 confusion")
    r=[sum(cm[i*3:i*3+3]) for i in range(3)];c=[sum(cm[i::3]) for i in range(3)]
    t=[cm[i] for i in (0,4,8)];n=sum(r)
    if min(r)<=0: raise ValueError("Missing class")
    return dict(n=n,correct=sum(t),expense_correct=t[1],gold_expense=r[1],false_expense=cm[1]+cm[7],
                gold_non_expense=r[0]+r[2],macro_f1=sum(Fraction(2*t[i],r[i]+c[i]) for i in range(3))/3,
                recall={l:t[i]/r[i] for i,l in enumerate(("clarify","expense","purchase"))})

def audit(j):
    if j["label_order"]!=["clarify","expense","purchase"]: raise ValueError("Unexpected label ordering")
    expected={(i/20,k/20) for i in range(21) for k in range(21)}
    got={(x["thresholds"]["expense"],x["thresholds"]["purchase"]) for x in j["grid"]}
    checks={"grid_complete":len(j["grid"])==441 and got==expected,"n_expected":j["e0"]["n"]==707}
    base=stats(j["e0"]["confusion"]);limit=base["false_expense"]
    entries=[];cell_errors=0
    for cell in j["grid"]:
        m=stats(cell["confusion"]);feasible=m["false_expense"]<=limit
        check=all(cell[k]==m[k] for k in ["n","correct","expense_correct","gold_expense","false_expense","gold_non_expense"])
        check=check and abs(cell["macro_f1"]-float(m["macro_f1"]))<1e-12 and cell["recall"]==m["recall"] and cell["feasible"]==feasible and m["n"]==base["n"] and m["gold_expense"]==base["gold_expense"]
        cell_errors+=not check
        t=cell["thresholds"]
        rank=(m["expense_correct"],m["macro_f1"],t["expense"],t["purchase"])
        if feasible:entries.append((rank,cell))
    chosen=max(entries,key=lambda x:x[0])[1] if entries else None
    checks.update({"baseline_fe":j["e0"]["false_expense"]==limit,"all_cells_exact":cell_errors==0,"feasible_count":len(entries)==j["feasible_count"],"selected_rank_exact":chosen==j["selected"],"original_threshold_present":j["original_thresholds"]=={"expense":.55,"purchase":.7}})
    return {"checks":checks,"grid_n":len(j["grid"]),"feasible_n":len(entries),"baseline_fe":limit,"selection":None if chosen is None else {"thresholds":chosen["thresholds"],"false_expense":chosen["false_expense"],"macro_f1":chosen["macro_f1"],"expense_recall":chosen["recall"]["expense"]},"passed":all(checks.values())}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("report",type=Path);a=p.parse_args()
    stored=a.report.read_bytes();raw=gzip.decompress(stored) if a.report.suffix==".gz" else stored;r=audit(json.loads(raw));r["input_sha256"]=hashlib.sha256(raw).hexdigest();r["stored_sha256"]=hashlib.sha256(stored).hexdigest();print(json.dumps(r,indent=2));raise SystemExit(0 if r["passed"] else 1)
