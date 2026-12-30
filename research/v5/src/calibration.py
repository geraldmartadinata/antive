"""Pre-registered Antive V5 post-processing, for group OOF outputs only.

No classifier fit, network I/O, or locked-set reader here. Inputs are synthetic
development logits with explicit fold provenance, not the locked CSV.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
from copy import deepcopy
import csv
from hashlib import sha256
import io
import json
from math import exp, fsum, isfinite, log, sqrt
from pathlib import Path
import platform
import re
import subprocess
import tempfile
from random import Random

from research.v5.src.eval_metrics import LABELS, POS, COST, REPLICATES, SEED, interval, summarize, vectors, wilson

TIE_ORDER = ("clarify", "purchase", "expense")
THRESHOLDS = tuple(i / 100 for i in range(50, 96, 5))
BINS = 10
LOG_T_BOUNDS = (-4., 4.)
REQUIRED_OOF = {"id", "family_id", "gold", "logits", "labels", "system", "outer_fold", "inner_fold", "phase",
                "config_id", "fold_plan_sha256", "train_group_sha256", "heldout_group_sha256"}


def check_logits(values, labels=LABELS):
    if len(labels) != 3 or set(labels) != set(LABELS) or len(values) != 3:
        raise ValueError("Expected exactly the three unique label columns")
    if any(isinstance(x, bool) or not isinstance(x, (float,int)) or not isfinite(x) for x in values):
        raise ValueError("Nonfinite or nonnumeric logit")
    return tuple(float(values[labels.index(label)]) for label in LABELS)


def log_probabilities(logits, temperature=1.):
    """Subtract max before temperature division; stable log-softmax."""
    if not isinstance(temperature,(float,int)) or isinstance(temperature,bool) or not isfinite(temperature) or temperature <= 0:
        raise ValueError("Temperature must be positive finite")
    logits = check_logits(logits)
    maximum = max(logits)
    scaled = tuple((x-maximum)/temperature for x in logits)
    norm = log(fsum(exp(x) for x in scaled))
    return tuple(x-norm for x in scaled)


def probabilities(logits, temperature=1.):
    return tuple(exp(v) for v in log_probabilities(logits, temperature))


def choose_argmax(probs):
    if len(probs) != len(LABELS) or any(not isfinite(x) or not 0 <= x <= 1 for x in probs) or abs(fsum(probs)-1)>1e-9:
        raise ValueError("Invalid class probabilities")
    largest = max(probs)
    return next(label for label in TIE_ORDER if probs[POS[label]] == largest)


def threshold_prediction(probs, purchase, expense):
    if any(not isfinite(x) or not 0 <= x <= 1 for x in (purchase, expense)):
        raise ValueError("Invalid threshold")
    label = choose_argmax(probs)
    cutoff = {"purchase":purchase, "expense":expense}.get(label)
    return "clarify" if cutoff is not None and probs[POS[label]] < cutoff else label


def nll(rows, temperature):
    if not rows:
        raise ValueError("Empty development logits")
    result = -fsum(log_probabilities(row["logits"],temperature)[POS[row["gold"]]] for row in rows)/len(rows)
    if not isfinite(result):
        raise ValueError("Nonfinite negative log-likelihood")
    return result


def temperature_fit(rows):
    """Minimize NLL over preregistered log(T) bounds using golden-section search.

    Optimizes only the supplied inner OOF logits. Endpoints and T=1 included.
    Fails closed on invalid/absent labels. Pure scalar optimization; no classifier fit.
    """
    if not rows or set(row["gold"] for row in rows) != set(LABELS):
        raise ValueError("Temperature fitting requires all three gold classes")
    a, b = LOG_T_BOUNDS
    ratio = (sqrt(5.)-1.)/2.
    c, d = b-ratio*(b-a), a+ratio*(b-a)
    def loss(x):
        return nll(rows,exp(x))
    fc,fd = loss(c),loss(d)
    initial = [(-4.,loss(-4.)),(0.,loss(0.)),(4.,loss(4.))]
    iterations=0
    while b-a > 1e-8 and iterations < 160:
        if fc <= fd:
            b,d,fd=d,c,fc
            c=b-ratio*(b-a)
            fc=loss(c)
        else:
            a,c,fc=c,d,fd
            d=a+ratio*(b-a)
            fd=loss(d)
        iterations+=1
    if b-a > 1e-8:
        raise ArithmeticError("Temperature optimizer did not converge")
    middle=(a+b)/2
    candidates=initial+[(c,fc),(d,fd),(middle,loss(middle))]
    minimum=min(y for _,y in candidates)
    # Equivalent numerical minima within 1e-12 NLL pick T closest to one.
    x,score=min((pair for pair in candidates if pair[1] <= minimum+1e-12),key=lambda pair:(abs(pair[0]),pair[1],pair[0]))
    return {"temperature":exp(x),"log_temperature":x,"n":len(rows),
            "nll_at_one":initial[1][1],"fit_nll":score,
            "bounds":list(LOG_T_BOUNDS),"iterations":iterations,"optimizer":"golden_section",
            "boundary":abs(x-LOG_T_BOUNDS[0])<1e-7 or abs(x-LOG_T_BOUNDS[1])<1e-7}


def forecast_row(row, temperature):
    lp=log_probabilities(row["logits"],temperature)
    probs=tuple(exp(v) for v in lp)
    actual=POS[row["gold"]]
    predicted=choose_argmax(probs)
    confidence=max(probs)
    # Equal-width bins; 1.0 is in the last, never an extra bin.
    index=min(BINS-1,int(confidence*BINS))
    brier=fsum((p-(1 if j==actual else 0))**2 for j,p in enumerate(probs))
    return {"nll":-lp[actual],"brier":brier,"probabilities":probs,"predicted":predicted,
            "confidence":confidence,"bin":index,"correct":int(predicted==row["gold"])}


def probability_aggregate(rows, temperature):
    # Vector: n, sum NLL, sum Brier, then [n, sum confidence, sum correct] for each bin.
    aggregation=[0.]*(3+3*BINS)
    for row in rows:
        scored=forecast_row(row,temperature)
        aggregation[0]+=1
        aggregation[1]+=scored["nll"]
        aggregation[2]+=scored["brier"]
        p=3+3*scored["bin"]
        aggregation[p]+=1
        aggregation[p+1]+=scored["confidence"]
        aggregation[p+2]+=scored["correct"]
    return aggregation


def probability_summary(a):
    n=int(a[0])
    bins=[]
    ece=0.
    for i in range(BINS):
        count=int(a[3+3*i])
        conf=a[4+3*i]/count if count else None
        acc=a[5+3*i]/count if count else None
        bins.append({"bin":i,"lower":i/BINS,"upper":(i+1)/BINS,"upper_inclusive":i==BINS-1,
                     "n":count,"mean_confidence":conf,"empirical_accuracy":acc})
        if count:
            ece += count/n*abs(conf-acc)
    result={"n":n,"nll":a[1]/n if n else None,"brier":a[2]/n if n else None,
            "ece":ece if n else None,"reliability":bins}
    if n and any(not isfinite(result[k]) for k in ("nll","brier","ece")):
        raise ValueError("Nonfinite probability metric")
    return result


def probability_metrics(rows, temperature=1.):
    return probability_summary(probability_aggregate(rows,temperature))


def _dense_counts_for_group(rows, temperature, purchase, expense):
    """Attach pre/post hard confusion matrix to probability sufficient statistics."""
    def hard(t,p,e,use_threshold):
        out=[0]*9
        for row in rows:
            probs=probabilities(row["logits"],t)
            label=threshold_prediction(probs,p,e) if use_threshold else choose_argmax(probs)
            out[3*POS[row["gold"]]+POS[label]]+=1
        return out
    return (probability_aggregate(rows,1.)+hard(1.,purchase,expense,False),
            probability_aggregate(rows,temperature)+hard(temperature,purchase,expense,True))


def _summary_with_hard(vec):
    width=3+3*BINS
    p=probability_summary(vec[:width])
    h=vectors(vec[width:])
    return {**{k:p[k] for k in ("nll","brier","ece")},**{k:h[k] for k in ("mean_cost","coverage","selective_risk","macro_f1")}}


def paired_group_metrics(rows, temperature, purchase, expense, replicates=REPLICATES, seed=SEED):
    """Same family resampling for before/after probability and hard metrics."""
    if not rows or replicates < 1:
        raise ValueError("Paired group bootstrap needs development rows and replicates")
    if any(not row.get("family_id") for row in rows):
        raise ValueError("Family IDs required for group bootstrap")
    groups=defaultdict(list)
    for row in rows:
        groups[row["family_id"]].append(row)
    stats=[_dense_counts_for_group(groups[key],temperature,purchase,expense) for key in sorted(groups)]
    width=len(stats[0][0])
    def add_pair(dest,pair):
        for target,source in zip(dest,pair,strict=True):
            for i,v in enumerate(source):
                target[i]+=v
    aggregate=[[0.]*width for _ in range(2)]
    for pair in stats:
        add_pair(aggregate,pair)
    before,after=map(_summary_with_hard,aggregate)
    series=defaultdict(list)
    rng=Random(seed)
    def difference(a,b):
        return a-b if a is not None and b is not None else None
    for _ in range(replicates):
        sample=[[0.]*width for _ in range(2)]
        for _ in stats:
            add_pair(sample,rng.choice(stats))
        a,b=map(_summary_with_hard,sample)
        for key in a:
            series[(key,"before")].append(a[key])
            series[(key,"after")].append(b[key])
            series[(key,"delta")].append(difference(b[key],a[key]))
    return {"n_rows":len(rows),"n_families":len(groups),"replicates":replicates,"seed":seed,
            "metrics":{key:{"before":before[key],"before_ci95":interval(series[key,"before"]),
                            "after":after[key],"after_ci95":interval(series[key,"after"]),
                            "delta_after_minus_before":difference(after[key],before[key]),
                            "paired_delta_ci95":interval(series[key,"delta"])} for key in before}}


def threshold_grid(rows, temperature):
    if not rows or set(row["gold"] for row in rows)!=set(LABELS):
        raise ValueError("Threshold selection requires all classes")
    scored=[(row["gold"],probabilities(row["logits"],temperature)) for row in rows]
    candidates=[]
    for purchase in THRESHOLDS:
        for expense in THRESHOLDS:
            m=[0]*9
            for gold,probs in scored:
                label=threshold_prediction(probs,purchase,expense)
                m[3*POS[gold]+POS[label]]+=1
            v=vectors(m)
            n=sum(m)
            nonexpense=sum(m[:3])+sum(m[6:])
            cost_total=sum(m[3*i+j]*COST[i][j] for i in range(3) for j in range(3))
            candidates.append({"purchase":purchase,"expense":expense,"n":n,
                               "cost_total":cost_total,"mean_cost":v["mean_cost"],"macro_f1":v["macro_f1"],
                               "coverage":v["coverage"],"risk":v["selective_risk"],
                               "false_expense":m[1]+m[7],"gold_non_expense":nonexpense,
                               "false_expense_rate":(m[1]+m[7])/nonexpense if nonexpense else None,
                               "false_expense_ci95_wilson":wilson(m[1]+m[7],nonexpense),
                               "coverage_ci95_wilson":wilson(sum(m[j] for j in (0,1,3,4,6,7)),n),
                               "risk_ci95_wilson":wilson(sum(m[j] for j in (1,3,6,7)),sum(m[j] for j in (0,1,3,4,6,7)))})
    return candidates


def select_thresholds(rows, temperature):
    grid=threshold_grid(rows,temperature)
    selected=min(grid,key=lambda item:(item["cost_total"],-item["macro_f1"],-item["expense"],-item["purchase"]))
    return {"selected":selected, "grid":grid, "tie_order":list(TIE_ORDER)}


def risk_coverage_csv(grid):
    fields=["purchase","expense","n","cost_total","mean_cost","macro_f1","coverage","risk",
            "false_expense","gold_non_expense","false_expense_rate",
            "false_expense_ci95_wilson","coverage_ci95_wilson","risk_ci95_wilson"]
    with io.StringIO(newline="") as out:
        writer=csv.DictWriter(out,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows({key:row[key] for key in fields} for row in grid)
        return out.getvalue()


def reliability_csv(before,after):
    fields=["version","bin","lower","upper","upper_inclusive","n","mean_confidence","empirical_accuracy"]
    with io.StringIO(newline="") as out:
        writer=csv.DictWriter(out,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        for name,summary in (("before",before),("after",after)):
            for row in summary["reliability"]:
                writer.writerow({"version":name,**row})
        return out.getvalue()


def hash_groups(values):
    names=list(values)
    if not names or any(not isinstance(v,str) or not v or "\n" in v or "\r" in v for v in names) or len(set(names))!=len(names):
        raise ValueError("Group list must have unique, nonempty single-line IDs")
    return sha256(("\n".join(sorted(names))+"\n").encode("utf-8")).hexdigest()


def _unique_values(values,field):
    if not isinstance(values,list) or not values or any(not isinstance(x,str) or not x for x in values) or len(set(values))!=len(values):
        raise ValueError(f"Invalid fold plan {field}")
    return set(values)


def partition(fold):
    train_ids=_unique_values(fold["train_ids"],"train_ids")
    eval_ids=_unique_values(fold["eval_ids"],"eval_ids")
    train_families=_unique_values(fold["train_families"],"train_families")
    eval_families=_unique_values(fold["eval_families"],"eval_families")
    if train_ids & eval_ids or train_families & eval_families:
        raise ValueError("Fold plan overlap")
    if (hash_groups(fold["train_families"])!=fold["train_group_sha256"]
            or hash_groups(fold["eval_families"])!=fold["heldout_group_sha256"]):
        raise ValueError("Fold group digest mismatch")
    return train_ids,eval_ids,train_families,eval_families


def validate_plan(plan):
    if plan.get("schema")!=1 or plan.get("seed")!=SEED or not isinstance(plan.get("outer"),list) or len(plan["outer"])!=5:
        raise ValueError("Expected fixed 5x3 fold plan schema 1 seed 1216")
    id_family=plan.get("id_family")
    if not isinstance(id_family,dict) or not id_family or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v for k,v in id_family.items()):
        raise ValueError("Fold plan requires exact id_family mapping")
    outer_by_id={fold["fold"]:fold for fold in plan["outer"]}
    if set(outer_by_id)!=set(range(1,6)) or len(outer_by_id)!=5:
        raise ValueError("Expected five unique outer fold IDs")
    all_ids=all_groups=None
    eval_seen=set()
    group_seen=set()
    reviewed={}
    for k,fold in outer_by_id.items():
        train_ids,eval_ids,train_groups,eval_groups=partition(fold)
        ids,groups=train_ids|eval_ids,train_groups|eval_groups
        if ids!=set(id_family) or {id_family[i] for i in train_ids}!=train_groups or {id_family[i] for i in eval_ids}!=eval_groups:
            raise ValueError("Outer IDs and mapped families disagree")
        if all_ids is None:
            all_ids,all_groups=ids,groups
        if ids!=all_ids or groups!=all_groups or eval_seen&eval_ids or group_seen&eval_groups:
            raise ValueError("Outer partitions do not form an exact disjoint OOF plan")
        eval_seen|=eval_ids;group_seen|=eval_groups
        inner=fold.get("inner")
        if not isinstance(inner,list) or len(inner)!=3 or {f["fold"] for f in inner}!=set(range(1,4)):
            raise ValueError("Expected three unique inner folds")
        seen=set();seen_groups=set();inner_reviewed={}
        for f in inner:
            it,iv,igt,igv=partition(f)
            if it|iv!=train_ids or igt|igv!=train_groups or seen&iv or seen_groups&igv:
                raise ValueError("Inner partitions do not exactly cover outer train")
            if {id_family[i] for i in it}!=igt or {id_family[i] for i in iv}!=igv:
                raise ValueError("Inner IDs and mapped families disagree")
            seen|=iv;seen_groups|=igv
            inner_reviewed[f["fold"]]=(f,iv,igv)
        if seen!=train_ids or seen_groups!=train_groups:
            raise ValueError("Inner evaluation coverage incomplete")
        reviewed[k]=(fold,train_ids,eval_ids,train_groups,eval_groups,inner_reviewed)
    if eval_seen!=all_ids or group_seen!=all_groups:
        raise ValueError("Outer evaluation coverage incomplete")
    return reviewed


def validate_fold_rows(inner_rows,outer_rows,plan,outer_fold,plan_sha256):
    """Check actual membership, not merely the recorded source digests."""
    reviewed=validate_plan(plan)
    if outer_fold not in reviewed or not isinstance(plan_sha256,str) or not re.fullmatch("[0-9a-f]{64}",plan_sha256):
        raise ValueError("Unknown outer fold or invalid plan hash")
    fold,train_ids,eval_ids,train_groups,eval_groups,inners=reviewed[outer_fold]
    config_ids=set();system_ids=set()
    def validate(rows, phase):
        seen=set();clean=[];seen_groups=set()
        for row in rows:
            if not isinstance(row,dict) or not REQUIRED_OOF<=set(row):
                raise ValueError("Missing OOF provenance columns")
            if row["phase"]!=phase or row["outer_fold"]!=outer_fold or row["fold_plan_sha256"]!=plan_sha256:
                raise ValueError("OOF phase/fold/plan mismatch")
            if row["gold"] not in LABELS or not isinstance(row["config_id"],str) or not row["config_id"] or not isinstance(row["system"],str) or not row["system"]:
                raise ValueError("Invalid OOF gold or config/system")
            system_ids.add(row["system"]);config_ids.add(row["config_id"])
            if phase=="inner_oof":
                if row["inner_fold"] not in inners:
                    raise ValueError("Unknown inner fold")
                part,ids,groups=inners[row["inner_fold"]]
            else:
                if row["inner_fold"] is not None:
                    raise ValueError("Outer eval cannot claim inner fold")
                part,ids,groups=fold,eval_ids,eval_groups
            if (row["id"] not in ids or row["family_id"] not in groups or row["family_id"]!=plan["id_family"].get(row["id"]) or row["id"] in seen
                    or row["train_group_sha256"]!=part["train_group_sha256"]
                    or row["heldout_group_sha256"]!=part["heldout_group_sha256"]):
                raise ValueError("OOF membership/duplicate or fold digest mismatch")
            seen.add(row["id"]);seen_groups.add(row["family_id"])
            clean.append({"id":row["id"],"family_id":row["family_id"],"gold":row["gold"],
                          "logits":check_logits(row["logits"],tuple(row["labels"]))})
        expected= train_ids if phase=="inner_oof" else eval_ids
        expected_groups=train_groups if phase=="inner_oof" else eval_groups
        if seen!=expected or seen_groups!=expected_groups or set(x["gold"] for x in clean)!=set(LABELS):
            raise ValueError("OOF coverage or class missing")
        return sorted(clean,key=lambda item:item["id"])
    i=validate(inner_rows,"inner_oof")
    o=validate(outer_rows,"outer_eval")
    if len(config_ids)!=1 or len(system_ids)!=1:
        raise ValueError("OOF must use one selected config and system")
    return i,o,next(iter(config_ids)),next(iter(system_ids))


def calibrate_fold(inner_rows,outer_rows,plan,outer_fold,plan_sha256,replicates=REPLICATES):
    """Calibrate inner OOF only; independently assess untouched outer predictions."""
    inner,outer,config,system=validate_fold_rows(inner_rows,outer_rows,plan,outer_fold,plan_sha256)
    # These two fit steps receive *only* inner rows.
    fit=temperature_fit(inner)
    temperature=fit["temperature"]
    policy=select_thresholds(inner,temperature)
    purchase,expense=(policy["selected"][k] for k in ("purchase","expense"))
    before=probability_metrics(outer)
    after=probability_metrics(outer,temperature)
    predictions=[]
    for row in outer:
        raw_probs=probabilities(row["logits"])
        probs=probabilities(row["logits"],temperature)
        predictions.append({"id":row["id"],"family_id":row["family_id"],"gold":row["gold"],
                            "raw_probabilities":raw_probs,"calibrated_probabilities":probs,
                            "stages":{"raw":choose_argmax(raw_probs),
                                      "calibrated_raw":choose_argmax(probs),
                                      "threshold":threshold_prediction(probs,purchase,expense)}})
    return {"schema":1,"system":system,"config_id":config,"outer_fold":outer_fold,
            "fold_plan_sha256":plan_sha256,"n_inner_oof":len(inner),"n_outer_eval":len(outer),
            "temperature_fit_inner_only":fit,"threshold_fit_inner_only":policy,
            "outer_eval_probability":{"before":before,"after":after},
            "outer_eval_paired_group_ci":paired_group_metrics(outer,temperature,purchase,expense,replicates),
            "outer_eval_hard":{stage:summarize(predictions,stage,replicates) for stage in ("raw","calibrated_raw","threshold")},
            "outer_eval_predictions":predictions,
            "outer_eval_risk_coverage":threshold_grid(outer,temperature),
            "note":"Outer risk/coverage curve is descriptive; it did not choose T/thresholds."}


def validate_final_oof(rows,plan,plan_sha256):
    """Full-train five-fold crossfit, used only after candidate architecture selected."""
    if plan.get("schema")!=1 or plan.get("seed")!=SEED or not isinstance(plan.get("folds"),list) or len(plan["folds"])!=5:
        raise ValueError("Expected final five-fold plan")
    id_family=plan.get("id_family")
    if not isinstance(id_family,dict) or not id_family or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v for k,v in id_family.items()):
        raise ValueError("Final plan requires id_family mapping")
    indexed={p["fold"]:p for p in plan["folds"]}
    if set(indexed)!=set(range(1,6)) or not re.fullmatch("[0-9a-f]{64}",plan_sha256):
        raise ValueError("Invalid final fold IDs/plan hash")
    seen=set();seen_groups=set();parts={}
    for k,fold in indexed.items():
        ti,vi,tg,vg=partition(fold)
        if (ti|vi!=set(id_family) or {id_family[i] for i in ti}!=tg or {id_family[i] for i in vi}!=vg
                or seen&vi or seen_groups&vg):
            raise ValueError("Final plan overlapping/incomplete")
        seen|=vi;seen_groups|=vg
        parts[k]=(fold,vi,vg)
    if seen!=set(id_family) or seen_groups!=set(id_family.values()):
        raise ValueError("Final plan held-out coverage incomplete")
    seen=set();configs=set();systems=set();clean=[]
    for row in rows:
        if (not REQUIRED_OOF<=set(row) or row["phase"]!="final_oof" or row["outer_fold"] is not None
                or row["fold_plan_sha256"]!=plan_sha256 or row["inner_fold"] not in parts or row["gold"] not in LABELS
                or not isinstance(row["config_id"],str) or not row["config_id"]
                or not isinstance(row["system"],str) or not row["system"]):
            raise ValueError("Invalid final OOF schema/phase")
        p,ids,groups=parts[row["inner_fold"]]
        if (row["id"] not in ids or row["id"] in seen or row["family_id"] not in groups
                or row["family_id"]!=id_family[row["id"]]
                or row["train_group_sha256"]!=p["train_group_sha256"]
                or row["heldout_group_sha256"]!=p["heldout_group_sha256"]):
            raise ValueError("Final OOF membership or digest invalid")
        seen.add(row["id"]);configs.add(row["config_id"]);systems.add(row["system"])
        clean.append({"id":row["id"],"family_id":row["family_id"],"gold":row["gold"],
                      "logits":check_logits(row["logits"],tuple(row["labels"]))})
    if seen!=set(id_family) or len(configs)!=1 or len(systems)!=1 or set(r["gold"] for r in clean)!=set(LABELS):
        raise ValueError("Final OOF coverage/config/class invalid")
    return sorted(clean,key=lambda row:row["id"]),next(iter(configs)),next(iter(systems))


def calibrate_final(rows,plan,plan_sha256):
    clean,config,system=validate_final_oof(rows,plan,plan_sha256)
    fit=temperature_fit(clean)
    t=fit["temperature"]
    selection=select_thresholds(clean,t)
    return {"schema":1,"system":system,"config_id":config,"outer_fold":None,
            "fold_plan_sha256":plan_sha256,"n_final_oof":len(clean),
            "temperature_fit_final_oof":fit,"threshold_fit_final_oof":selection,
            "final_oof_probability_training_only":{"before":probability_metrics(clean),"after":probability_metrics(clean,t)},
            "final_oof_risk_coverage_training_only":selection["grid"],
            "note":"Parameters fit using full-train crossfit; metrics here are training/tuning diagnostics, not independent evidence."}


def scale_portable_artifact(raw,temperature,thresholds):
    """Fold T into linear logits (and therefore linear SHAP contributions)."""
    if not isfinite(temperature) or temperature<=0:
        raise ValueError("Temperature must be positive finite")
    artifact=deepcopy(raw)
    labels=artifact.get("labels")
    if artifact.get("schema")!="antive-id-v4.0" or tuple(labels or [])!=("clarify","expense","purchase"):
        raise ValueError("Portable model schema or labels do not match V5 runtime")
    if artifact.get("calibration",{}).get("original_logits_scaled"):
        raise ValueError("Refuse repeated temperature scaling")
    check_logits(artifact["intercept"],tuple(labels))
    if len(artifact["blocks"])!=5 or set(thresholds)!={"expense","purchase"} or any(t not in THRESHOLDS for t in thresholds.values()):
        raise ValueError("Expected five linear blocks and preregistered thresholds")
    artifact["intercept"]=[x/temperature for x in artifact["intercept"]]
    if not any(isinstance(block,dict) and block.get("vocab") for block in artifact["blocks"]):
        raise ValueError("Portable model needs at least one feature")
    for block in artifact["blocks"]:
        if not isinstance(block,dict) or not isinstance(block.get("vocab"),dict):
            raise ValueError("Invalid portable vocab")
        for token,values in block["vocab"].items():
            if len(values)!=4 or not isfinite(values[0]) or values[0]<=0:
                raise ValueError("Invalid portable IDF/coefficient")
            check_logits(values[1:],tuple(labels))
            block["vocab"][token]=[values[0],*(v/temperature for v in values[1:])]
    artifact["thresholds"]=dict(thresholds)
    artifact["calibration"]={"temperature":temperature,"original_logits_scaled":True,"exact_tie_order":list(TIE_ORDER)}
    return artifact


def rebind_background(raw_background, raw_model_sha, scaled_model_sha, scaled_artifact):
    """Feature means remain unchanged when only the linear logits are scaled."""
    if raw_background.get("model_sha256")!=raw_model_sha or not re.fullmatch("[0-9a-f]{64}",scaled_model_sha):
        raise ValueError("Background/model digest mismatch")
    if type(raw_background.get("n")) is not int or raw_background["n"]<=0:
        raise ValueError("Background training population missing")
    means=raw_background.get("means")
    if not isinstance(means,list) or len(means)!=5:
        raise ValueError("Expected five aligned background blocks")
    for block,values in zip(scaled_artifact["blocks"],means,strict=True):
        if not isinstance(values,list) or len(values)!=len(block["vocab"]) or any(
                isinstance(x,bool) or not isinstance(x,(int,float)) or not isfinite(x) or not 0<=x<=1 for x in values):
            raise ValueError("Invalid background means/shape")
    rebound=deepcopy(raw_background)
    # Historical background schema has only feature means. Never blindly keep a stale logit field.
    if any(k in rebound for k in ("expected_logits","expected_logit","base_values","expected_margin")):
        raise ValueError("Unexpected logit-derived background fields; recompute explicitly")
    rebound["model_sha256"]=scaled_model_sha
    return rebound


def _json_bytes(obj):
    return (json.dumps(obj,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n").encode("utf-8")


def atomic_bytes(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    f=tempfile.NamedTemporaryFile(mode="wb",dir=path.parent,prefix=".antive-cal-",delete=False)
    temp=Path(f.name)
    try:
        with f:
            f.write(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def export_scaled_artifact(raw_model_path,raw_background_path,output_dir,temperature,thresholds):
    """Pure post-processing of already fitted linear artefacts, called only after G1."""
    model_hash,raw=load_json_bytes(raw_model_path)
    background_hash,bg=load_json_bytes(raw_background_path)
    model=scale_portable_artifact(raw,temperature,thresholds)
    model_bytes=_json_bytes(model)
    scaled_hash=sha256(model_bytes).hexdigest()
    background=rebind_background(bg,model_hash,scaled_hash,model)
    background_bytes=_json_bytes(background)
    metadata={"raw_model_sha256":model_hash,"raw_background_sha256":background_hash,
              "scaled_model_sha256":scaled_hash,"scaled_background_sha256":sha256(background_bytes).hexdigest(),
              "temperature":temperature,"thresholds":dict(thresholds),"model_bytes":len(model_bytes),
              "background_bytes":len(background_bytes)}
    files={Path(output_dir)/"model_v5.json":model_bytes,Path(output_dir)/"background_v5.json":background_bytes,
           Path(output_dir)/"calibration_export.json":_json_bytes(metadata)}
    # Never overwrite a different experiment; exact checkpoint is idempotent.
    for path,expected in files.items():
        if path.exists() and path.read_bytes()!=expected:
            raise ValueError("Output directory contains different artifact")
        if path.resolve() in (raw_model_path.resolve(),raw_background_path.resolve()):
            raise ValueError("Never overwrite raw model or background")
    for path,expected in files.items():
        if not path.exists():
            atomic_bytes(path,expected)
    return metadata


def load_json_bytes(path):
    raw=path.read_bytes()
    return sha256(raw).hexdigest(),json.loads(raw)


def load_oof(path):
    raw=path.read_bytes()
    return sha256(raw).hexdigest(),[json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--plan",type=Path,required=True)
    cli.add_argument("--inner-oof",type=Path)
    cli.add_argument("--outer-eval",type=Path)
    cli.add_argument("--outer-fold",type=int)
    cli.add_argument("--final-oof",type=Path,help="Full-train OOF after candidate architecture has been selected")
    cli.add_argument("--output",type=Path,required=True)
    args=cli.parse_args(argv)
    # Gate is enforced by coordinator; the module deliberately expects only group-fold
    # provenance JSONL and refuses the locked CSV schema. No actual fit runs before G1.
    if args.final_oof:
        if any(x is not None for x in (args.inner_oof,args.outer_eval,args.outer_fold)):
            cli.error("Choose final OOF or outer fold mode")
    elif any(x is None for x in (args.inner_oof,args.outer_eval,args.outer_fold)):
        cli.error("Outer mode needs inner-oof, outer-eval and outer-fold")
    plan_hash,plan=load_json_bytes(args.plan)
    if args.final_oof:
        final_hash,final=load_oof(args.final_oof)
        hashes={"fold_plan":plan_hash,"final_oof":final_hash}
        input_paths=(args.plan,args.final_oof)
    else:
        inner_hash,inner=load_oof(args.inner_oof)
        outer_hash,outer=load_oof(args.outer_eval)
        hashes={"fold_plan":plan_hash,"inner_oof":inner_hash,"outer_eval":outer_hash}
        input_paths=(args.plan,args.inner_oof,args.outer_eval)
    script_hash=sha256(Path(__file__).read_bytes()).hexdigest()
    metrics_hash=sha256(Path(__file__).with_name("eval_metrics.py").read_bytes()).hexdigest()
    path=args.output
    reliability_path=path.with_suffix(".reliability.csv")
    risk_path=path.with_suffix(".risk_coverage.csv")
    if {p.resolve() for p in input_paths} & {p.resolve() for p in (path,reliability_path,risk_path)}:
        raise ValueError("Output must not overwrite OOF inputs")
    if path.exists():
        old=json.loads(path.read_bytes())
        if (old.get("input_sha256")!=hashes or old.get("script_sha256")!=script_hash
                or old.get("metrics_script_sha256")!=metrics_hash or old.get("outer_fold")!=args.outer_fold):
            raise ValueError("Different calibration checkpoint exists; use another path")
        for dest,key in ((reliability_path,"reliability"),(risk_path,"risk_coverage")):
            if not dest.is_file() or sha256(dest.read_bytes()).hexdigest()!=old.get("csv_sha256",{}).get(key):
                raise ValueError("Completed checkpoint CSV missing or modified")
        return  # Exact same verified checkpoint already complete.
    if args.final_oof:
        result=calibrate_final(final,plan,plan_hash)
    else:
        result=calibrate_fold(inner,outer,plan,args.outer_fold,plan_hash)
    result["input_sha256"]=hashes
    result["script_sha256"]=script_hash
    result["metrics_script_sha256"]=metrics_hash
    result["environment"]={"python":platform.python_version(),"implementation":"stdlib"}
    result["source_commit"]=subprocess.check_output(["git","-C",str(Path(__file__).resolve().parents[3]),
                                                     "rev-parse","HEAD"],text=True).strip()
    probability_result=result["final_oof_probability_training_only" if args.final_oof else "outer_eval_probability"]
    reliability=reliability_csv(probability_result["before"],probability_result["after"]).encode("utf-8")
    risk=risk_coverage_csv(result["final_oof_risk_coverage_training_only" if args.final_oof else "outer_eval_risk_coverage"]).encode("utf-8")
    result["csv_sha256"]={"reliability":sha256(reliability).hexdigest(),"risk_coverage":sha256(risk).hexdigest()}
    # Save CSVs first. JSON is the completion marker; a partial interrupted run has no marker.
    atomic_bytes(reliability_path,reliability)
    atomic_bytes(risk_path,risk)
    atomic_bytes(path,(json.dumps(result,indent=2,allow_nan=False)+"\n").encode("utf-8"))


if __name__=="__main__":
    main()
