"""Exact V4fix E0 full-HTTP baseline on the prefit held-new training plan.

Reads ONLY the authorized human_dev and colloquial_train inputs via the
frozen selection plan. No human_val path, no fit, no locked evaluation.
Private per-row decisions stay outside Git; the public result is aggregate.
"""
import argparse
from contextlib import ExitStack
import csv
import io
import os
from pathlib import Path

from research.v4c import evaluate_locked as e
from research.v4c.evaluate_development import private_dir,summary
from research.v4c.oof_http import members

FIELDS=("id","family_id","gold","source","fold","e0_http")


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--training-root",type=Path,required=True)
    p.add_argument("--plan",required=True)
    p.add_argument("--plan-sha256",required=True)
    p.add_argument("--human-dev-sha256",required=True)
    p.add_argument("--colloquial-sha256",required=True)
    p.add_argument("--v4fix-sha",required=True)
    p.add_argument("--protocol-sha256",required=True)
    p.add_argument("--private-output",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(argv)
    if a.output.exists() or a.private_output.exists():
        p.error("Choose new outputs; existing evidence must not be overwritten")
    try:
        private_dir(a.private_output.parent)
        with ExitStack() as stack:
            sha=e.git(e.ROOT,"rev-parse","HEAD")
            source=stack.enter_context(e.detached_checkout(e.ROOT,sha))
            for path in ("research/v4c/e0_oof.py","research/v4c/evaluate_locked.py","research/v4c/oof_http.py"):
                if e.digest(source/path)!=e.digest(e.ROOT/path):
                    raise ValueError("Evaluation source differs from exact commit")
            protocol=source/e.PROTOCOL
            if e.digest(protocol)!=a.protocol_sha256 or a.human_dev_sha256 not in protocol.read_text():
                raise ValueError("Protocol/source pins differ")
            groups,plan_hash=members(a.training_root.resolve(),a.plan,a.human_dev_sha256,
                                      "research/v4c/data/colloquial_train.csv",a.colloquial_sha256)
            if plan_hash!=a.plan_sha256:
                raise ValueError("Selection plan hash mismatch")
            group=[r for fold in sorted(groups) for r in groups[fold]]
            fix=stack.enter_context(e.detached_checkout(e.ROOT,e.fixed_sha(a.v4fix_sha)))
            e.baseline_artifacts(fix,"v4fix")
            result=e.run_system(fix,"v4fix",[r["case"] for r in group],
                                source/"research/v4c/evaluate_locked.py",day=e.DAY)
            rows=[]
            for g,r in zip(group,result["rows"],strict=True):
                if (g["id"],g["gold"],g["family_id"])!=(r["id"],r["gold"],r["family_id"]):
                    raise ValueError("Result alignment differs")
                rows.append({k:g[k] for k in FIELDS if k!="e0_http"}|{"e0_http":r["stages"]["http"]})
            stream=io.StringIO(newline="")
            writer=csv.DictWriter(stream,fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
            fd=os.open(a.private_output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w",encoding="utf-8",newline="") as f:
                f.write(stream.getvalue())
                f.flush()
                os.fsync(f.fileno())
            report={"schema":1,"scope":"grouped held-new development-training baseline, not human_val",
                    "stage":"E0_selection_HTTP","protocol_sha256":a.protocol_sha256,
                    "fold_plan_sha256":plan_hash,"human_dev_sha256":a.human_dev_sha256,
                    "colloquial_sha256":a.colloquial_sha256,
                    "evaluator_commit":sha,"evaluator_sha256":e.digest(source/"research/v4c/evaluate_locked.py"),
                    "selection_evaluator_sha256":e.digest(source/"research/v4c/e0_oof.py"),
                    "v4fix_sha":a.v4fix_sha,"n":len(rows),
                    "families":len(set(r["family_id"] for r in rows)),
                    "fold_counts":{str(k):len(v) for k,v in sorted(groups.items())},
                    "e0_predictions_sha256":e.digest(a.private_output),
                    "aggregate":summary(result),"privacy":"aggregate only; no human_val or per-row data published"}
        e.atomic_write(a.output,report)
    except Exception as exc:
        p.exit(1,f"E0 selection benchmark stopped: {type(exc).__name__}; no human_val read.\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
