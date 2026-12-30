"""A5 held-new OOF replay with private training inputs and portable artifacts.

The candidate is an exact *local-only* git commit (model+reference+runtime
manifests; no human text). Source membership is independently hash-pinned and
read from the training-only root. Private row diagnostics and scores remain in
owner-only local files; publish only aggregate receipts. This wrapper preserves
the pre-registered decision rules and reuses the exact E0 benchmark labels.
"""
from __future__ import annotations
import argparse
from contextlib import ExitStack
import csv
import io
import json
import os
from pathlib import Path

from research.v4c import evaluate_locked as e
from research.v4c import oof_http as o
from research.v4c.evaluate_development import private_dir
from research.v5.src.eval_metrics import summarize

FIELDS=o.FIELDS
IDENTITY=("id","family_id","gold","source","fold")


def load_table(path,expected,fields):
    if e.digest(path)!=expected:
        raise ValueError("Private table hash mismatch")
    with path.open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=tuple(fields):
            raise ValueError("Private table schema mismatch")
        rows=list(reader)
    if not rows:
        raise ValueError("Empty private table")
    return rows


def identity(row):
    return tuple(str(row[k]) for k in IDENTITY)


def validate_table(rows,group):
    got={identity(r) for r in rows}
    want={identity(r) for r in group}
    if len(got)!=len(rows) or got!=want:
        raise ValueError("Duplicate/missing private plan membership")


def private_csv(path,rows):
    stream=io.StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8",newline="") as f:
        f.write(stream.getvalue())
        f.flush()
        os.fsync(f.fileno())


def replay(candidate,group,evaluator,manifest,e0_rows):
    info=e.checked_manifest(candidate,manifest)
    model=json.loads((candidate/info["model_path"]).read_bytes())
    if model["thresholds"]!=o.BASE_THRESHOLDS:
        raise ValueError("Native OOF thresholds differ from original V4")
    cases=[r["case"] for r in group]
    orig=o.mode_result(candidate,cases,evaluator,manifest,"native")
    accept=o.mode_result(candidate,cases,evaluator,manifest,"accept")
    reject=o.mode_result(candidate,cases,evaluator,manifest,"clarify")
    for other in (accept,reject):
        o.aligned(orig,other)
    lookup={identity(r):r["e0_http"] for r in e0_rows}
    rows=[]
    for g,orig_row,a,c in zip(group,orig,accept,reject,strict=True):
        if (g["id"],g["gold"],g["family_id"])!=(orig_row["id"],orig_row["gold"],orig_row["family_id"]):
            raise ValueError("Held-fold identity mismatch")
        p=orig_row["probabilities"]
        if p!=a["probabilities"] or p!=c["probabilities"]:
            raise ArithmeticError("Threshold changed candidate probabilities")
        if p is not None and (len(p)!=3 or not all(0<=x<=1 for x in p) or abs(sum(p)-1)>1e-10
                             or orig_row["stages"]["raw"]!=e.MODEL_LABELS[max(range(3),key=p.__getitem__)]):
            raise ArithmeticError("OOF probability or argmax mismatch")
        accepted,rejected=a["stages"]["http"],c["stages"]["http"]
        o.check_replay(orig_row,p,accepted,rejected,o.BASE_THRESHOLDS)
        baseline=lookup[identity(g)]
        if baseline not in e.LABELS:
            raise ValueError("Invalid E0 label")
        rows.append({k:g[k] for k in IDENTITY}|
                    dict(zip(("p_clarify","p_expense","p_purchase"),p or ["","",""],strict=True))|
                    {"http_accept":accepted,"http_clarify":rejected,"e0_http":baseline,
                     "http_original":orig_row["stages"]["http"]})
    scored=[r for r in orig if r["model_scored"]]
    return rows,info["manifest_sha256"],{"n_model_scored":len(scored),
           "present":sum(r["shap_present"] for r in scored),
           "additivity_ok":sum(r["shap_additivity_ok"] for r in scored),
           "final_label_matches":sum(r["shap_label_matches"] for r in scored)}


def summarize_table(rows):
    def records(field):
        return [{"id":r["source"]+":"+r["id"],"family_id":r["family_id"],"gold":r["gold"],
                 "stages":{"http":r[field]}} for r in rows]
    a,b=records("e0_http"),records("http_original")
    return {"E0":e.prop_intervals(summarize(a,"http")),"candidate":e.prop_intervals(summarize(b,"http")),
            "paired":e.compare(a,b)}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent-experiment",required=True,choices=("E1","E2"))
    p.add_argument("--training-root",type=Path,required=True)
    p.add_argument("--plan",required=True)
    p.add_argument("--plan-sha256",required=True)
    p.add_argument("--human-dev-sha256",required=True)
    p.add_argument("--colloquial-sha256",required=True)
    p.add_argument("--v4fix-sha",required=True)
    p.add_argument("--protocol-sha256",required=True)
    p.add_argument("--e0-table",type=Path,required=True)
    p.add_argument("--e0-sha256",required=True)
    p.add_argument("--private-dir",type=Path,required=True)
    p.add_argument("--aggregate-output",type=Path,required=True)
    p.add_argument("--candidate-sha")
    p.add_argument("--manifest")
    p.add_argument("--fold",type=int,choices=range(1,6))
    p.add_argument("--combine",action="store_true")
    p.add_argument("--direct-expense",type=float)
    p.add_argument("--direct-purchase",type=float)
    p.add_argument("--replay-table",type=Path)
    p.add_argument("--replay-sha256")
    a=p.parse_args(argv)
    direct=a.replay_table is not None
    if a.aggregate_output.exists():
        p.error("Choose new aggregate output")
    if a.combine and any(v is not None for v in (a.fold,a.candidate_sha,a.manifest,a.replay_table)):
        p.error("Combine only reads five verified private fold checkpoints")
    if not a.combine and (a.fold is None or not a.candidate_sha or not a.manifest):
        p.error("Full candidate SHA, manifest and fold required")
    if direct and (not a.replay_sha256 or a.direct_expense is None or a.direct_purchase is None
                   or not all(0<=v<=1 for v in (a.direct_expense,a.direct_purchase))):
        p.error("Direct parity requires replay hash and both selected thresholds")
    try:
        output=private_dir(a.private_dir)
        with ExitStack() as stack:
            sha=e.git(e.ROOT,"rev-parse","HEAD")
            source=stack.enter_context(e.detached_checkout(e.ROOT,sha))
            for path in ("research/v4c/private_oof.py","research/v4c/oof_http.py","research/v4c/evaluate_locked.py"):
                if e.digest(source/path)!=e.digest(e.ROOT/path):
                    raise ValueError("Working evaluator differs from exact commit")
            protocol=source/e.PROTOCOL
            if e.digest(protocol)!=a.protocol_sha256 or a.human_dev_sha256 not in protocol.read_text():
                raise ValueError("Protocol/source pins mismatch")
            grouped,plan_hash=o.members(a.training_root.resolve(),a.plan,a.human_dev_sha256,
                                       "research/v4c/data/colloquial_train.csv",a.colloquial_sha256)
            if plan_hash!=a.plan_sha256:
                raise ValueError("Selection plan pin mismatch")
            full=[r for k in sorted(grouped) for r in grouped[k]]
            e0=load_table(a.e0_table,a.e0_sha256,(*IDENTITY,"e0_http"))
            validate_table(e0,full)
            meta={"schema":1,"parent_experiment":a.parent_experiment,"temperature":1,
                  "stage":"group_oof_http_replay","protocol_sha256":a.protocol_sha256,
                  "fold_plan_sha256":plan_hash,"human_dev_sha256":a.human_dev_sha256,
                  "colloquial_sha256":a.colloquial_sha256,"v4fix_sha":a.v4fix_sha,
                  "e0_predictions_sha256":a.e0_sha256,"evaluation_day":e.DAY.isoformat(),
                  "evaluator_sha256":e.digest(source/"research/v4c/evaluate_locked.py"),
                  "private_evaluator_sha256":e.digest(source/"research/v4c/private_oof.py")}
            if a.combine:
                rows=[]; manifests=[]; shap=[]
                for fold,group in sorted(grouped.items()):
                    receipt=json.loads((output/f"fold-{fold}.aggregate.json").read_bytes())
                    if any(receipt.get(k)!=v for k,v in meta.items()):
                        raise ValueError("Fold provenance differs; no combine")
                    batch=load_table(output/f"fold-{fold}.private.csv",receipt["predictions_sha256"],FIELDS)
                    validate_table(batch,group)
                    rows.extend(batch)
                    manifests.append({k:receipt[k] for k in ("fold","candidate_sha","manifest_sha256","predictions_sha256")})
                    shap.append(receipt["shap"])
                validate_table(rows,full)
                private_csv(output/"predictions.csv",rows)
                report={**meta,"n":len(rows),"families":len({r["family_id"] for r in rows}),
                        "predictions_sha256":e.digest(output/"predictions.csv"),"fold_receipts":manifests,
                        "shap":{k:sum(x[k] for x in shap) for k in shap[0]},
                        **summarize_table(rows),"privacy":"training-only private row diagnostics excluded"}
                e.atomic_write(output/"provenance.json",report)
                e.atomic_write(a.aggregate_output,report)
            else:
                root=stack.enter_context(e.detached_checkout(e.ROOT,e.fixed_sha(a.candidate_sha)))
                candidate=e.checked_manifest(root,a.manifest)
                group=grouped[a.fold]
                if direct:
                    table=load_table(a.replay_table,a.replay_sha256,FIELDS)
                    validate_table(table,full)
                    thresholds={"expense":a.direct_expense,"purchase":a.direct_purchase}
                    n=o.verify_direct(root,group,source/"research/v4c/evaluate_locked.py",
                                      a.manifest,table,thresholds)
                    report={**meta,"fold":a.fold,"n":n,"matching":n,"thresholds":thresholds,
                            "candidate_sha":a.candidate_sha,"manifest_sha256":candidate["manifest_sha256"],
                            "predictions_sha256":a.replay_sha256,"stage":"group_oof_direct_threshold_parity"}
                    e.atomic_write(a.aggregate_output,report)
                else:
                    rows,m,shap=replay(root,group,source/"research/v4c/evaluate_locked.py",a.manifest,e0)
                    path=output/f"fold-{a.fold}.private.csv"
                    private_csv(path,rows)
                    report={**meta,"fold":a.fold,"n":len(rows),"candidate_sha":a.candidate_sha,
                            "manifest_sha256":m,"predictions_sha256":e.digest(path),"shap":shap,
                            **summarize_table(rows),"privacy":"aggregate only; private table not committed"}
                    e.atomic_write(output/f"fold-{a.fold}.aggregate.json",report)
                    e.atomic_write(a.aggregate_output,report)
    except Exception as exc:
        p.exit(1,f"Private OOF stopped: {type(exc).__name__}; human_val not accessed.\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
