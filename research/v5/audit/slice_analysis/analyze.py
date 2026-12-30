"""Descriptive stage/slice audit of hash-verified frozen G1 outer-fold HTTP rows.

Only the known public synthetic training corpus is permitted by the CLI.
Never read or select on owner/Claude locked data. Hash-backed partial output
is explicit and cannot be mistaken for a complete OOF development report.
"""
from __future__ import annotations
import argparse
import csv
from collections import Counter, defaultdict, deque
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
CORPUS_SHA="dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878"
PLAN_SHA="5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f"
SYSTEMS=("B1","B2","L1","L2","L3")
LABELS=("clarify","expense","purchase")
STAGES=("raw","threshold","v4_guard","u1","u2","u3","extract","draft","http")
SCOPE="open G1 outer held-out families; development only"

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def load_corpus(path):
    """Do not accept arbitrary data by guessed columns; exact allowlisted G1."""
    if digest(path)!=CORPUS_SHA:
        raise ValueError("Expected the public, frozen G1 synthetic corpus hash; locked or unknown data refused.")
    with path.open(encoding="utf-8",newline="") as f: rows=list(csv.DictReader(f))
    if len(rows)!=1650 or len({r["id"] for r in rows})!=1650 or any(r["author_type"]!="synthetic_ai" for r in rows):
        raise ValueError("Frozen corpus metadata invalid.")
    train={r["id"]:{"id":r["id"],"family_id":r["family_id"],"gold":r["label"],"slice":r["slice"],"sub_reason":r["sub_reason"]} for r in rows if r["split"]=="train"}
    if len(train)!=1500 or len({r["family_id"] for r in train.values()})!=300:raise ValueError("Frozen train counts invalid.")
    return train

def load_fold(path,system,fold,corpus,*,expected_corpus=CORPUS_SHA,expected_plan=PLAN_SHA):
    marker=path.with_suffix(".sha256")
    if not path.is_file() or not marker.is_file():
        raise FileNotFoundError(f"Uncommitted or absent fold: {path.name}")
    h=digest(path)
    if marker.read_text().strip()!=h:raise ValueError(f"Fold digest mismatch: {system}/{path.name}")
    doc=json.loads(path.read_text())
    identity=doc["identity"]
    if (doc.get("scope")!=SCOPE or identity.get("system")!=system or identity.get("fold")!=fold
            or identity.get("corpus_sha256")!=expected_corpus or identity.get("plan_sha256")!=expected_plan):
        raise ValueError("Unexpected fold identity; do not join different data/plan.")
    rows=doc["rows"]
    if identity.get("n_eval")!=len(rows) or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Fold row count or distinct IDs inconsistent.")
    families=set()
    result=[]
    for r in rows:
        ref=corpus.get(r["id"])
        if ref is None or any(r[k]!=ref[k] for k in ("family_id","gold","slice")):
            raise ValueError("Unknown ID or mismatched gold/slice/family.")
        stages=r["stages"]
        if set(stages)!=set(STAGES) or stages["http"] not in LABELS or any(v is not None and v not in LABELS for v in stages.values()):
            raise ValueError("Trace stage vocabulary invalid.")
        # Quality faults are audit findings, not corrupt metadata. Preserve
        # them even for the known old V4 panel; do not drop affected rows.
        families.add(ref["family_id"])
        result.append({**r,"fold":fold,"sub_reason":ref.get("sub_reason","")})
    if len(families)!=identity.get("n_eval_families"):
        raise ValueError("Fold family count inconsistent.")
    return result,h,identity

def combine_system(directory,system,corpus,allow_partial=False):
    result=[];fold_info=[];seen_ids=set();seen_families=set();missing=[]
    for fold in range(1,6):
        p=directory/system/f"outer_{fold}.json"
        try: rows,h,ident=load_fold(p,system,fold,corpus)
        except FileNotFoundError:
            if not allow_partial:raise
            missing.append(fold);continue
        ids={r["id"] for r in rows};families={r["family_id"] for r in rows}
        if seen_ids & ids or seen_families & families:raise ValueError("ID or family crosses outer-fold boundaries.")
        seen_ids.update(ids);seen_families.update(families)
        result.extend(rows);fold_info.append({"fold":fold,"sha256":h,"n":len(rows),"n_eval_families":len(families),
                                             "config_id":ident.get("config_id"),"source_commit":ident.get("source_commit"),
                                             "calibration_report_sha256":(ident.get("calibration") or {}).get("report_sha256")})
    if not result:raise ValueError(f"No valid outer-fold rows for {system}.")
    if not missing and seen_ids!=set(corpus):raise ValueError("Full outer-fold data does not exactly partition the frozen train set.")
    if not allow_partial and (len(seen_ids)!=1500 or len(seen_families)!=300):raise ValueError("Incomplete OOF analysis.")
    return sorted(result,key=lambda r:r["id"]),{"missing_folds":missing,"folds":fold_info,"n":len(result),"n_families":len(seen_families)}

def wilson(k,n):
    if not n:return None
    z=1.959963984540054;p=k/n;c=(p+z*z/(2*n))/(1+z*z/n)
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [max(0,c-h),min(1,c+h)]

def stage_metrics(rows,stage):
    seen=[r for r in rows if r["stages"][stage] is not None];n=len(seen)
    matrix=[[sum(r["gold"]==g and r["stages"][stage]==p for r in seen) for p in LABELS] for g in LABELS]
    tp=[matrix[i][i] for i in range(3)];actual=[sum(row) for row in matrix]
    predicted=[sum(matrix[i][j] for i in range(3)) for j in range(3)]
    fs=[2*tp[i]/(actual[i]+predicted[i]) if actual[i]+predicted[i] else None for i in range(3)]
    # For the same frozen three-class task, absent support+pred denominator contributes 0 to macro F1.
    macro=sum(v or 0. for v in fs)/3 if n else None
    nonexpense=n-actual[1];fp=predicted[1]-tp[1]
    return {"n_eligible":len(rows),"n_observed":n,"missing":len(rows)-n,"correct":sum(tp),
            "accuracy":sum(tp)/n if n else None,"accuracy_ci95_descriptive":wilson(sum(tp),n),
            "macro_f1_three_classes":macro,"class_support":dict(zip(LABELS,actual,strict=True)),
            "class_recall":{l:tp[i]/actual[i] if actual[i] else None for i,l in enumerate(LABELS)},
            "false_expense":fp,"nonexpense_n":nonexpense,"false_expense_ci95_descriptive":wilson(fp,nonexpense),"confusion":matrix}

def transitions(rows):
    result={}
    for before,after in zip(STAGES,STAGES[1:]):
        both=[r for r in rows if r["stages"][before] is not None and r["stages"][after] is not None]
        def kind(r):
            a=r["stages"][before];b=r["stages"][after];g=r["gold"]
            if a==b:return "unchanged"
            if a==g:return "correct_to_wrong"
            if b==g:return "wrong_to_correct"
            return "wrong_to_other_wrong"
        counts=Counter(kind(r) for r in both)
        result[f"{before}->{after}"]={"n_paired":len(both),"n_not_paired":len(rows)-len(both),
                                     **{k:counts[k] for k in ("unchanged","correct_to_wrong","wrong_to_correct","wrong_to_other_wrong")}}
    return result

def provenance(row):
    """Observed last departure from gold, not a causal explanation."""
    if row["stages"]["http"]==row["gold"]:return None
    values=[(k,row["stages"][k]) for k in STAGES if row["stages"][k] is not None]
    first=values[0][0];origin=first if first=="raw" else "model_bypassed"
    for (before,a),(after,b) in zip(values,values[1:]):
        if a==row["gold"] and b!=row["gold"]:
            origin=after if STAGES.index(after)==STAGES.index(before)+1 else f"{before}->{after}_missing_stage"
    return origin

def detailed_error(r):
    changes=[]
    for before,after in zip(STAGES,STAGES[1:]):
        a=r["stages"][before];b=r["stages"][after]
        if a is not None and b is not None and a!=b:
            changes.append({"transition":f"{before}->{after}","from":a,"to":b,
                            "correct_to_wrong":a==r["gold"] and b!=r["gold"],
                            "wrong_to_correct":a!=r["gold"] and b==r["gold"]})
    return {"id":r["id"],"family_id":r["family_id"],"fold":r["fold"],"slice":r["slice"],
            "gold":r["gold"],"http":r["stages"]["http"],"sub_reason":r.get("sub_reason",""),
            "origin_stage":provenance(r),"upstream_error_stage":r.get("error_stage"),"stages":r["stages"],
            "rule_codes":r.get("rule_codes",{}),"fx_status":r.get("fx_status"),
            "false_expense":r["stages"]["http"]=="expense" and r["gold"]!="expense",
            "transitions":changes}
def stratified_review(errors,limit=50):
    """Include false-expense first; cycle stage/slice strata for coverage."""
    all_errors=sorted(errors,key=lambda x:x["id"])
    chosen=[r for r in all_errors if r["false_expense"]]
    chosen_ids={r["id"] for r in chosen}
    groups=defaultdict(deque)
    for r in all_errors:
        if r["id"] not in chosen_ids:groups[(r["origin_stage"],r["slice"])].append(r)
    while len(chosen)<min(limit,len(errors)) and any(groups.values()):
        for k in sorted(groups):
            if groups[k] and len(chosen)<min(limit,len(errors)):chosen.append(groups[k].popleft())
    return chosen # can exceed 50 if >50 dangerous false-expense rows

def analyze(rows):
    errors=[detailed_error(r) for r in rows if r["stages"]["http"]!=r["gold"]]
    by_slice=defaultdict(list)
    for row in rows:by_slice[row["slice"]].append(row)
    by_label=defaultdict(list)
    for row in rows:by_label[row["gold"]].append(row)
    group_counts=Counter((e["slice"],e["origin_stage"],e["gold"],e["http"]) for e in errors)
    parity=[r for r in rows if isinstance(r.get("oof_compare"),dict)]
    parity_summary={"n":len(parity),"raw_mismatch_ids":[r["id"] for r in parity if r["oof_compare"].get("raw_match") is False],
                    "threshold_mismatch_ids":[r["id"] for r in parity if r["oof_compare"].get("threshold_match") is False],
                    "max_confidence_delta":max((r["oof_compare"]["confidence_delta"] for r in parity if isinstance(r["oof_compare"].get("confidence_delta"),(int,float))),default=None)}
    panels=[r for r in rows if r.get("shap_present")]
    scored=[r for r in rows if r.get("model_scored")]
    shap={"n_scored":len(scored),"n_present":len(panels),
          "final_mismatch_ids":[r["id"] for r in panels if not r.get("shap_final_matches_http")],
          "additivity_failure_ids":[r["id"] for r in panels if not r.get("shap_additivity_ok")],
          "scored_but_absent_ids":[r["id"] for r in scored if not r.get("shap_present")],
          "unscored_but_present_ids":[r["id"] for r in panels if not r.get("model_scored")]}
    return {"n":len(rows),"n_families":len({r["family_id"] for r in rows}),"shap_quality":shap,"reported_oof_parity":parity_summary,
            "stage_metrics":{s:stage_metrics(rows,s) for s in STAGES},"transitions":transitions(rows),
            "slice_stage_metrics":{k:{s:stage_metrics(rs,s) for s in STAGES} for k,rs in sorted(by_slice.items())},
            "slice_transitions":{k:transitions(rs) for k,rs in sorted(by_slice.items())},
            "gold_label_stages":{k:{s:stage_metrics(rs,s) for s in STAGES} for k,rs in sorted(by_label.items())},
            "error_count":len(errors),"error_by_origin":dict(Counter(e["origin_stage"] for e in errors)),
            "error_groups":[{"slice":k[0],"origin_stage":k[1],"gold":k[2],"http":k[3],"n":v} for k,v in sorted(group_counts.items())],
            "errors":errors,"review_sample":stratified_review(errors)}

def paired(a,b):
    x={r["id"]:r for r in a};y={r["id"]:r for r in b};ids=sorted(x.keys()&y.keys())
    if any(x[i]["fold"]!=y[i]["fold"] or x[i]["gold"]!=y[i]["gold"] or x[i]["family_id"]!=y[i]["family_id"] for i in ids):
        raise ValueError("Paired systems do not use the same fold assignment and gold metadata.")
    good_to_bad=[];bad_to_good=[];false_new=[];false_removed=[]
    for i in ids:
        v=x[i]["stages"]["http"];w=y[i]["stages"]["http"];g=x[i]["gold"]
        if v==g and w!=g:good_to_bad.append(i)
        if v!=g and w==g:bad_to_good.append(i)
        if g!="expense" and v!="expense" and w=="expense":false_new.append(i)
        if g!="expense" and v=="expense" and w!="expense":false_removed.append(i)
    return {"n_paired":len(ids),"left_unpaired":len(x)-len(ids),"right_unpaired":len(y)-len(ids),
            "baseline_correct_to_candidate_wrong":good_to_bad,"baseline_wrong_to_candidate_correct":bad_to_good,
            "new_wrong_expense":false_new,"removed_wrong_expense":false_removed,
            "stage_metrics_common_left":{s:stage_metrics([x[i] for i in ids],s) for s in STAGES},
            "stage_metrics_common_right":{s:stage_metrics([y[i] for i in ids],s) for s in STAGES}}

def independent_upstream_check(rows,system,identity,oof_dir=None,calibration_dir=None):
    """Optional independent A1/A3 parity cross-check; no raw user text read."""
    by_fold=defaultdict(list)
    for r in rows:by_fold[r["fold"]].append(r)
    result=[]
    for fold,rs in sorted(by_fold.items()):
        if system=="B1" and oof_dir:
            p=oof_dir/system/f"outer_{fold}"/"outer_eval.jsonl"
            prior=[json.loads(line) for line in p.read_text().splitlines() if line.strip()]
            if any(r["system"]!=system or r["outer_fold"]!=fold or r["phase"]!="outer_eval" or r["fold_plan_sha256"]!=PLAN_SHA for r in prior):
                raise ValueError("A1 source fold identity mismatch.")
            def stages(r):
                return {"raw":r["labels"][max(range(len(r["labels"])),key=lambda i:r["logits"][i])],
                        "threshold":r["threshold_prediction"],"v4_guard":r["prediction"]}
        elif system!="B1" and calibration_dir:
            p=calibration_dir/system/f"outer_{fold}.json"
            doc=json.loads(p.read_text())
            expected=next(x for x in identity["folds"] if x["fold"]==fold)["calibration_report_sha256"]
            if (doc["system"]!=system or doc["outer_fold"]!=fold or doc["fold_plan_sha256"]!=PLAN_SHA
                    or digest(p)!=expected or doc["input_sha256"]["fold_plan"]!=PLAN_SHA):
                raise ValueError("A3 source identity or A5-pinned report hash mismatch.")
            prior=doc["outer_eval_predictions"]
            def stages(r):return {"raw":r["stages"]["calibrated_raw"],"threshold":r["stages"]["threshold"]}
        else:continue
        indexed={r["id"]:r for r in prior}
        if len(indexed)!=len(prior) or set(indexed)!={r["id"] for r in rs}:
            raise ValueError("Independent stage ID coverage mismatch.")
        diffs=defaultdict(list);missing=defaultdict(list);checked=Counter()
        for r in rs:
            prev=indexed[r["id"]]
            if (prev["gold"],prev["family_id"])!=(r["gold"],r["family_id"]):raise ValueError("Independent stage gold/family mismatch.")
            for stage,v in stages(prev).items():
                if r["stages"][stage] is None:missing[stage].append(r["id"]);continue
                checked[stage]+=1
                if r["stages"][stage]!=v:diffs[stage].append(r["id"])
        result.append({"fold":fold,"n":len(rs),"source_sha256":digest(p),"checked":dict(checked),"mismatch_ids":dict(diffs),"missing_model_stage_ids":dict(missing)})
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,default=ROOT/"research/v5/data/intent_corpus.csv")
    p.add_argument("--folds-dir",required=True,type=Path);p.add_argument("--systems",default="B1,B2,L1,L2,L3")
    p.add_argument("--allow-partial",action="store_true");p.add_argument("--output-dir",required=True,type=Path)
    p.add_argument("--oof-dir",type=Path,help="Optional A1 B1 outer checkpoint rows")
    p.add_argument("--calibration-dir",type=Path,help="Optional A3 frozen per-fold calibration reports")
    args=p.parse_args();names=args.systems.split(",")
    if len(set(names))!=len(names) or any(v not in SYSTEMS for v in names):p.error("Unknown or duplicate system")
    corpus=load_corpus(args.corpus);data={};ident={};result={}
    for name in names:
        data[name],ident[name]=combine_system(args.folds_dir,name,corpus,args.allow_partial)
        result[name]=analyze(data[name])
        result[name]["independent_upstream_parity"]=independent_upstream_check(data[name],name,ident[name],args.oof_dir,args.calibration_dir)
    output={"scope":SCOPE,"partial":any(v["missing_folds"] for v in ident.values()),
            "corpus_sha256":CORPUS_SHA,"plan_sha256":PLAN_SHA,"system_identity":ident,
            "note":"Last departure from gold is a trace association, not causal. Wilson row intervals are descriptive; synthetic grouped data not independent. Missing model stages excluded; HTTP denominator is all verified rows.",
            "systems":{name:{k:v for k,v in r.items() if k not in ("errors","review_sample")} for name,r in result.items()},
            "paired_vs_B1":{name:paired(data["B1"],data[name]) for name in names if name!="B1"} if "B1" in data else {}}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    def write(name,payload):(args.output_dir/name).write_text(json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':'))+"\n",encoding="utf-8")
    write("summary.json",output)
    for name,r in result.items():
        write(f"{name}_errors.json",{"system":name,"all_errors":r["errors"],"review_sample":r["review_sample"],"source":ident[name]})
        print(name,r["n"],"errors",r["error_count"],"review sample",len(r["review_sample"]),"partial",bool(ident[name]["missing_folds"]))
if __name__=="__main__":main()
