"""A5-only protocol frozen E0–E3 evaluation; not final locked evidence.

Four public source sets are replayed first. Then an exclusive one-shot receipt
is created BEFORE the human_val snapshot is read. E0 inference diagnostics stay
in a private local cache, never GitHub; E1–E3 reuse the exact E0 cache for paired
metrics, so E0 is not rescored on human_val. This is a workflow guard for one
coordinator-controlled receipt directory, not a distributed lock.
"""
from __future__ import annotations
import argparse
from collections import Counter
from contextlib import ExitStack
from datetime import date
import json
import os
from pathlib import Path
import sys

from research.v4c import evaluate_locked as e
from research.v5.src.eval_metrics import summarize

HUMAN_DAY = e.DAY
LEGACY_DAY = date(2026,12,26)
EXPERIMENTS = ("E0","E1","E2","E3")
DATASETS = (*e.LEGACY_SETS,"human_val")


def private_new(path,value):
    """Exclusive file with owner-only permissions; preserves prior evidence."""
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as stream:
        json.dump(value,stream,allow_nan=False,separators=(",",":"))
        stream.flush()
        os.fsync(stream.fileno())


def private_dir(path):
    path=path.resolve()
    if path.is_relative_to(e.ROOT.resolve()):
        raise ValueError("Private receipt/cache directory must be outside repository")
    path.mkdir(parents=True,exist_ok=True,mode=0o700)
    if path.stat().st_mode & 0o077:
        raise ValueError("Receipt directory must be owner-only (chmod 700)")
    return path


def old_cases(snapshot):
    """Immutable legacy labels; slots were not annotated in these four sets."""
    for name,rows in e.load_legacy(snapshot).items():
        yield name,[{"id":r["id"],"text":r["text"],"label":r["gold"],
                    "family_id":r["family_id"],"slice":"legacy","split":"",
                    "slots":dict.fromkeys(e.SLOT_NAMES)} for r in rows]


def summary(result):
    rows=result["rows"]
    scored=[r for r in rows if r["model_scored"]]
    return {**{k:v for k,v in result.items() if k!="rows"},
            "metrics":{"http":e.prop_intervals(summarize(rows,"http"))},
            "slots":{k:e.slot_totals(rows,k) for k in e.SLOT_NAMES},
            "shap":{"n_model_scored":len(scored),"present":sum(r["shap_present"] for r in scored),
                    "additivity_ok":sum(r["shap_additivity_ok"] for r in scored),
                    "final_label_matches":sum(r["shap_label_matches"] for r in scored)}}


def candidate_gates(sets):
    if set(sets)!=set(DATASETS):
        raise ValueError("Five development sets required")
    checks={}
    for name,s in sets.items():
        candidate,baseline=s["candidate"],s["E0"]
        a,b=baseline["metrics"]["http"],candidate["metrics"]["http"]
        if a["gold_non_expense"]!=b["gold_non_expense"]:
            raise ValueError("Baseline/candidate cohort differs")
        checks[name]={"false_expense_no_increase":b["false_expense"]<=a["false_expense"],
                      **e.operational(candidate)}
        if name=="human_val":
            d=s["paired"]
            checks[name].update(expense_recall_up_10pp=d["expense_recall"]["delta"]>=.10-1e-12,
                macro_f1_higher=d["macro_f1"]["delta"]>0,
                no_recall_drop_over_5pp=all(d[f"{label}_recall"]["delta"]>=-.05-1e-12 for label in e.LABELS))
        else:
            checks[name]["macro_f1_drop_at_most_2pp"]=b["macro_f1"]>=a["macro_f1"]-.02-1e-12
    return {"checks":checks,"all_numeric_gates_pass":all(all(c.values()) for c in checks.values()),
            "remaining":["Independent clean clone artifact/open-regression audit and owner locked evaluation",
                         "Human validation run is A5-only; do not repeat it for A6."]}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment",choices=EXPERIMENTS,required=True)
    parser.add_argument("--v4fix-sha",required=True)
    parser.add_argument("--v4c-sha")
    parser.add_argument("--manifest",default=e.MANIFEST)
    parser.add_argument("--protocol-sha256",required=True)
    parser.add_argument("--human-val-sha256",required=True)
    parser.add_argument("--human-val-file",type=Path,help="A5 private exact split if not publicly integrated")
    parser.add_argument("--receipt-dir",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args(argv)
    if args.output.exists():
        parser.error("Choose a new output; previous evidence cannot be overwritten")
    if args.experiment!="E0" and not args.v4c_sha:
        parser.error("Candidate full SHA required for E1–E3")
    if args.experiment=="E0" and args.v4c_sha:
        parser.error("E0 is unchanged V4 weights on exact v4fix")
    try:
        receipts=private_dir(args.receipt_dir)
        started=receipts/f"{args.experiment}.started.json"
        complete=receipts/f"{args.experiment}.complete.json"
        cache_path=receipts/"E0-private-cache.json"
        if started.exists() or complete.exists():
            raise ValueError("Experiment receipt already exists")
        with ExitStack() as stack:
            evaluator_sha=e.git(e.ROOT,"rev-parse","HEAD")
            snap=stack.enter_context(e.detached_checkout(e.ROOT,evaluator_sha))
            for rel in ("research/v4c/evaluate_locked.py","research/v4c/evaluate_development.py",
                        "research/v4c/runtime.py"):
                if e.digest(snap/rel)!=e.digest(e.ROOT/rel):
                    raise ValueError("Evaluator source differs from exact commit")
            protocol=snap/e.PROTOCOL
            if e.digest(protocol)!=args.protocol_sha256 or args.human_val_sha256 not in protocol.read_text():
                raise ValueError("Protocol or validation pin mismatch")
            system="v4fix" if args.experiment=="E0" else "v4c"
            roots=e.prepare_systems(stack,[system],args.v4fix_sha,args.v4c_sha,args.manifest)
            candidate=roots[system]
            metadata={"experiment":args.experiment,"evaluator_commit":evaluator_sha,
                      "evaluator_sha256":e.digest(snap/"research/v4c/evaluate_locked.py"),
                      "development_evaluator_sha256":e.digest(snap/"research/v4c/evaluate_development.py"),
                      "protocol_sha256":args.protocol_sha256,"human_val_sha256":args.human_val_sha256,
                      "v4fix_sha":e.fixed_sha(args.v4fix_sha),"candidate_sha":e.git(candidate,"rev-parse","HEAD"),
                      "candidate_manifest":None if system=="v4fix" else e.checked_manifest(candidate,args.manifest)["manifest_sha256"],
                      "input_hashes":{k:v[1] for k,v in e.LEGACY_SETS.items()}|{"human_val":args.human_val_sha256},
                      "evaluation_dates":{"legacy":LEGACY_DAY.isoformat(),"human_val":HUMAN_DAY.isoformat()}}
            if args.experiment=="E0":
                baseline=None
            else:
                base_receipt=json.loads((receipts/"E0.complete.json").read_bytes())
                if e.digest(cache_path)!=base_receipt["private_cache_sha256"]:
                    raise ValueError("E0 private cache fingerprint mismatch")
                baseline=json.loads(cache_path.read_bytes())
                required=("v4fix_sha","human_val_sha256","protocol_sha256","input_hashes","evaluation_dates")
                if any(baseline["metadata"][k]!=metadata[k] for k in required):
                    raise ValueError("E0 and candidate use different protocol/data/baseline")
            human_path=args.human_val_file.resolve() if args.human_val_file else snap/e.HUMAN_VAL
            if not human_path.is_file():
                raise ValueError("Pinned validation file unavailable")
            results={}
            # Commit/runtimes checked above; public regressions exercise
            # inference before consuming the one-shot human_val receipt.
            for name,cases in old_cases(snap):
                results[name]=e.run_system(candidate,system,cases,snap/"research/v4c/evaluate_locked.py",
                                            manifest=args.manifest,day=LEGACY_DAY)
            private_new(started,metadata)
            # Only A5 executes this code; never print or archive case contents.
            input_hash,cases=e.read_snapshot(human_path)
            labels=Counter(c["label"] for c in cases)
            if (input_hash!=args.human_val_sha256 or len(cases)!=60 or labels!={"purchase":19,"expense":18,"clarify":23}
                    or len({c["family_id"] for c in cases})!=60
                    or any(c["split"]!="human_val" for c in cases)):
                raise ValueError("Validation snapshot membership/hash mismatch")
            cases=[{**c,"family_id":None} for c in cases] # protocol: gold-stratified row bootstrap
            results["human_val"]=e.run_system(candidate,system,cases,snap/"research/v4c/evaluate_locked.py",
                                               manifest=args.manifest,day=HUMAN_DAY)
            set_reports={}
            for name,result in results.items():
                current=summary(result)
                if baseline is None:
                    set_reports[name]={"E0":current}
                else:
                    base=baseline["sets"][name]
                    set_reports[name]={"E0":summary(base),"candidate":current,
                                       "paired":e.compare(base["rows"],result["rows"])}
            report={"schema":1,**metadata,"scope":"development validation, not independent final evidence",
                    "sets":set_reports,"gates":{"status":"baseline"} if baseline is None else candidate_gates(set_reports),
                    "privacy":"aggregate only; private E0 inference diagnostics never pushed",
                    "label_policy":"Legacy gold unchanged even where historical label guide conflicts. "
                                   "Human_val uses owner's corrected labels; one author, n=60."}
            receipt={**metadata}
            if baseline is None:
                private_new(cache_path,{"metadata":metadata,"sets":results})
                receipt["private_cache_sha256"]=e.digest(cache_path)
            e.atomic_write(args.output,report)
            receipt["aggregate_sha256"]=e.digest(args.output)
            private_new(complete,receipt)
    except Exception as exc:
        parser.exit(1,f"Development stopped: {type(exc).__name__}; inspect receipt status without reading validation cases.\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
