"""Grouped V4c OOF replay on approved NEW TRAINING rows only.

A1's prefit selection_plan.csv gives held-family membership. Each fold's exact
tracked evaluator manifest pins coefficients, SHAP background and source.
Run native V4fix/E0 and candidate original/accept/clarify through POST /api/parse.
The optional direct parity pass replays cached selected thresholds on all held-new
rows; no human_val access or fit, no use as final locked evidence.
"""
from __future__ import annotations
import argparse
from collections import Counter
import csv
from contextlib import ExitStack
import io
import json
from pathlib import Path
import re
import sys

from research.v4c import evaluate_locked as e

FIELDS=("id","family_id","gold","source","fold","p_clarify","p_expense","p_purchase",
        "http_accept","http_clarify","e0_http","http_original")
HUMAN_DEV="research/v4c/data/human_dev.csv"
SOURCES=("human_dev","colloquial_train")
BASE_THRESHOLDS={"expense":.55,"purchase":.70}


def csv_rows(root,relative,expected=None):
    path=e.artifact_path(root,relative)
    raw=path.read_bytes()
    from hashlib import sha256
    digest=sha256(raw).hexdigest()
    if expected is not None and digest!=expected:
        raise ValueError("Pinned OOF input changed")
    with io.StringIO(raw.decode("utf-8-sig"),newline="") as stream:
        rows=list(csv.DictReader(stream))
    return rows,digest


def members(root,plan,dev_hash,colloquial_path,colloquial_hash):
    if not colloquial_path.startswith("research/v4c/data/") or Path(colloquial_path).name!="colloquial_train.csv":
        raise ValueError("Only approved colloquial_train.csv permitted")
    if not re.fullmatch("research/v4c/[A-Za-z0-9_./-]*selection_plan.csv",plan):
        raise ValueError("Only the prefit selection plan accepted")
    # Never accept a caller-supplied human_val path or load the full 120.
    dev,_=csv_rows(root,HUMAN_DEV,dev_hash)
    colloq,_=csv_rows(root,colloquial_path,colloquial_hash)
    rows,plan_hash=csv_rows(root,plan)
    by_key={}
    for source,dataset in zip(SOURCES,(dev,colloq),strict=True):
        for r in dataset:
            key=(source,r["id"])
            if key in by_key or r.get("split","") not in ("",source):
                raise ValueError("Unexpected source membership")
            if r["label"] not in e.LABELS or not r["text"].strip() or not r["family_id"]:
                raise ValueError("Invalid training row")
            by_key[key]=r
    if len(dev)!=60 or len(colloq)<600 or len({r["family_id"] for r in colloq})<200 or min(Counter(r["label"] for r in colloq).values())<200:
        raise ValueError("Training source set coverage mismatch")
    grouped={}
    families={}
    seen=set()
    for r in rows:
        key=(r["source"],r["id"])
        if key not in by_key or key in seen or int(r["fold"]) not in range(1,6):
            raise ValueError("Unexpected or repeated selection row")
        src=by_key[key]
        if r["gold"]!=src["label"] or r["family_id"] not in (src["family_id"],"new:"+src["family_id"]):
            raise ValueError("Plan/source mismatch")
        seen.add(key)
        fold=int(r["fold"])
        if families.setdefault(r["family_id"],fold)!=fold:
            raise ValueError("Family leakage across validation folds")
        grouped.setdefault(fold,[]).append({"id":r["id"],"family_id":r["family_id"],"source":r["source"],
                    "gold":r["gold"],"fold":fold,"case":{"id":r["id"],"text":src["text"],
                    "label":r["gold"],"family_id":r["family_id"],"slice":"oof","split":r["source"],
                    "slots":dict.fromkeys(e.SLOT_NAMES)}})
    if seen!=set(by_key) or set(grouped)!=set(range(1,6)):
        raise ValueError("OOF plan must cover each approved new row exactly once")
    return grouped,plan_hash


def native_decision(p,thresholds):
    if p is None:
        return "bypass"
    j=max(range(3),key=p.__getitem__)
    label=e.MODEL_LABELS[j]
    return label if label!="clarify" and p[j]>=thresholds[label] else "clarify"


def mode_result(candidate,cases,evaluator,manifest,mode,thresholds=None):
    return e.run_system(candidate,"v4c",cases,evaluator,manifest=manifest,day=e.DAY,
                        mode=mode,want_probs=True,thresholds=thresholds)["rows"]


def aligned(a,b):
    if len(a)!=len(b) or any((x["id"],x["gold"],x["family_id"])!=(y["id"],y["gold"],y["family_id"])
                             for x,y in zip(a,b,strict=True)):
        raise ValueError("Inconsistent OOF result identities")


def check_replay(row,p,accepted,rejected,thresholds):
    chosen=native_decision(p,thresholds)
    predicted=rejected if chosen=="clarify" else accepted
    if chosen=="bypass":
        if accepted!=rejected:
            raise ValueError("Bypass changed across thresholds")
        predicted=accepted
    if row["stages"]["http"]!=predicted:
        raise ArithmeticError("Counterfactual full HTTP replay not exact")
    return predicted


def replay_fold(candidate,fix,group,evaluator,manifest):
    info=e.checked_manifest(candidate,manifest)
    model=json.loads((candidate/info["model_path"]).read_bytes())
    if model["thresholds"]!=BASE_THRESHOLDS:
        raise ValueError("OOF replay requires native original V4 thresholds")
    cases=[r["case"] for r in group]
    base=e.run_system(fix,"v4fix",cases,evaluator,day=e.DAY)["rows"]
    orig=mode_result(candidate,cases,evaluator,manifest,"native")
    accept=mode_result(candidate,cases,evaluator,manifest,"accept")
    reject=mode_result(candidate,cases,evaluator,manifest,"clarify")
    for other in (base,accept,reject):
        aligned(orig,other)
    out=[]
    for g,b,o,a,c in zip(group,base,orig,accept,reject,strict=True):
        p=o["probabilities"]
        if p!=a["probabilities"] or p!=c["probabilities"]:
            raise ArithmeticError("Threshold override changed model probabilities")
        if p is not None:
            if (len(p)!=3 or not all(0<=x<=1 for x in p) or abs(sum(p)-1)>1e-10
                    or o["stages"]["raw"]!=e.MODEL_LABELS[max(range(3),key=p.__getitem__)]):
                raise ArithmeticError("OOF probability or native argmax mismatch")
        accepting=a["stages"]["http"]
        rejecting=c["stages"]["http"]
        check_replay(o,p,accepting,rejecting,BASE_THRESHOLDS)
        out.append({k:g[k] for k in ("id","family_id","gold","source","fold")}|
                    dict(zip(("p_clarify","p_expense","p_purchase"),p or ["","",""],strict=True))|
                    {"http_accept":accepting,"http_clarify":rejecting,"e0_http":b["stages"]["http"],
                     "http_original":o["stages"]["http"]})
    return out,info["manifest_sha256"]


def write_csv(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def open_replay(path):
    with path.open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    if not rows or set(rows[0])!=set(FIELDS):
        raise ValueError("Unexpected replay table schema")
    return rows


def verify_direct(candidate,group,evaluator,manifest,replay,thresholds):
    result=mode_result(candidate,[r["case"] for r in group],evaluator,manifest,"threshold",thresholds)
    rows={(r["source"],r["id"]):r for r in replay}
    for g,d in zip(group,result,strict=True):
        r=rows[(g["source"],g["id"])]
        if r["gold"]!=g["gold"] or r["family_id"]!=g["family_id"] or int(r["fold"])!=g["fold"]:
            raise ValueError("Cached replay membership differs")
        parsed=[r[k] for k in ("p_clarify","p_expense","p_purchase")]
        probs=None if parsed==["","",""] else list(map(float,parsed))
        if probs!=d["probabilities"]:
            raise ArithmeticError("Direct model probabilities differ from cache")
        check_replay(d,probs,r["http_accept"],r["http_clarify"],thresholds)
    return len(group)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent-experiment",required=True,choices=("E1","E2"))
    p.add_argument("--candidate-sha",required=True)
    p.add_argument("--v4fix-sha",required=True)
    p.add_argument("--protocol-sha256",required=True)
    p.add_argument("--human-dev-sha256",required=True)
    p.add_argument("--colloquial-sha256",required=True)
    p.add_argument("--colloquial",default="research/v4c/data/colloquial_train.csv")
    p.add_argument("--plan",required=True)
    p.add_argument("--manifest-pattern",required=True,help="Tracked relative manifest path with {fold}")
    p.add_argument("--output-dir",type=Path,required=True)
    p.add_argument("--fold",type=int,choices=range(1,6))
    p.add_argument("--combine",action="store_true",help="Verify existing fold CSVs/metadata and combine")
    p.add_argument("--expense-threshold",type=float)
    p.add_argument("--purchase-threshold",type=float)
    p.add_argument("--replay-table",type=Path)
    a=p.parse_args(argv)
    direct=a.replay_table is not None
    if (direct!=(a.expense_threshold is not None and a.purchase_threshold is not None)
            or direct and (a.combine or any(not 0<=v<=1 for v in (a.expense_threshold,a.purchase_threshold)))):
        p.error("Direct replay requires table and both valid thresholds; not --combine")
    try:
        with ExitStack() as stack:
            evaluator_sha=e.git(e.ROOT,"rev-parse","HEAD")
            snap=stack.enter_context(e.detached_checkout(e.ROOT,evaluator_sha))
            for rel in ("research/v4c/evaluate_locked.py","research/v4c/oof_http.py"):
                if e.digest(snap/rel)!=e.digest(e.ROOT/rel):
                    raise ValueError("Evaluator not exact committed source")
            evaluator=snap/"research/v4c/evaluate_locked.py"
            candidate=stack.enter_context(e.detached_checkout(e.ROOT,e.fixed_sha(a.candidate_sha)))
            fix=stack.enter_context(e.detached_checkout(e.ROOT,e.fixed_sha(a.v4fix_sha)))
            e.baseline_artifacts(fix,"v4fix")
            if e.digest(candidate/e.PROTOCOL)!=a.protocol_sha256 or a.human_dev_sha256 not in (candidate/e.PROTOCOL).read_text():
                raise ValueError("Frozen protocol/data pin mismatch")
            grouped,plan_hash=members(candidate,a.plan,a.human_dev_sha256,a.colloquial,a.colloquial_sha256)
            meta={"protocol_sha256":a.protocol_sha256,"fold_plan_sha256":plan_hash,
                  "human_dev_sha256":a.human_dev_sha256,"colloquial_sha256":a.colloquial_sha256,
                  "parent_experiment":a.parent_experiment,"stage":"group_oof_http_replay","temperature":1,
                  "candidate_sha":a.candidate_sha,"v4fix_sha":a.v4fix_sha,
                  "evaluator_sha256":e.digest(evaluator),"oof_evaluator_sha256":e.digest(snap/"research/v4c/oof_http.py"),
                  "evaluation_day":e.DAY.isoformat()}
            a.output_dir.mkdir(parents=True,exist_ok=True)
            folds=[a.fold] if a.fold else list(range(1,6))
            if a.combine:
                rows=[]
                for fold,group in sorted(grouped.items()):
                    path=a.output_dir/f"fold-{fold}.csv"
                    receipt=json.loads((a.output_dir/f"fold-{fold}.json").read_bytes())
                    if (any(receipt.get(k)!=v for k,v in meta.items()) or receipt["predictions_sha256"]!=e.digest(path)
                            or receipt["manifest_sha256"]!=e.checked_manifest(candidate,a.manifest_pattern.format(fold=fold))["manifest_sha256"]):
                        raise ValueError("Fold checkpoint hash/provenance mismatch")
                    batch=open_replay(path)
                    wanted={(r["source"],r["id"],r["family_id"],r["gold"],str(r["fold"])) for r in group}
                    seen={(r["source"],r["id"],r["family_id"],r["gold"],r["fold"]) for r in batch}
                    if wanted!=seen or len(batch)!=len(group):
                        raise ValueError("Fold checkpoint duplicate or missing row")
                    rows.extend(batch)
                output=a.output_dir/"predictions.csv"
                write_csv(output,rows)
                e.atomic_write(a.output_dir/"provenance.json",{**meta,"n":len(rows),
                    "predictions_sha256":e.digest(output)})
            else:
                direct_total=0
                table=open_replay(a.replay_table) if direct else None
                if direct and len(table)!=sum(map(len,grouped.values())):
                    raise ValueError("Direct replay table must cover entire prefit plan")
                for fold in folds:
                    manifest=a.manifest_pattern.format(fold=fold)
                    group=grouped[fold]
                    info=e.checked_manifest(candidate,manifest)
                    if direct:
                        thresholds={"expense":a.expense_threshold,"purchase":a.purchase_threshold}
                        n=verify_direct(candidate,group,evaluator,manifest,table,thresholds)
                        direct_total+=n
                        e.atomic_write(a.output_dir/f"direct-fold-{fold}.json",{**meta,"fold":fold,"n":n,
                            "matching":n,"thresholds":thresholds,"manifest_sha256":info["manifest_sha256"],
                            "predictions_sha256":e.digest(a.replay_table)})
                    else:
                        out,manifest_hash=replay_fold(candidate,fix,group,evaluator,manifest)
                        path=a.output_dir/f"fold-{fold}.csv"
                        write_csv(path,out)
                        e.atomic_write(a.output_dir/f"fold-{fold}.json",{**meta,"fold":fold,"n":len(out),
                            "manifest_sha256":manifest_hash,"predictions_sha256":e.digest(path)})
                if direct and not a.fold:
                    e.atomic_write(a.output_dir/"direct-summary.json",{**meta,"n":direct_total,
                        "matching":direct_total,"thresholds":thresholds,"predictions_sha256":e.digest(a.replay_table)})
    except Exception as exc:
        p.exit(1,f"OOF evaluation stopped: {type(exc).__name__}; no human_val was read.\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
