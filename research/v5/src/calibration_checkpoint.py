"""Reproduce calibrated development fold artifacts from one verified raw checkpoint.

Run after Gate 1 only. Input is a completed development OOF directory restored
from its published archive, never the owner's locked set.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from research.v5.src import calibration

ROOT=Path(__file__).resolve().parents[3]
REQUIRED={"inner_oof.jsonl","outer_eval.jsonl","grid.json","model_raw.json","background_raw.json"}
GATE_CORPUS="research/v5/data/intent_corpus.csv"
GATE_PROTOCOL="docs/ai/EVAL_PROTOCOL.md"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_checkpoint(source,plan,system,fold):
    marker=source/"complete.json"
    value=json.loads(marker.read_bytes())
    identity,files=value.get("identity"),value.get("files")
    if not isinstance(identity,dict) or not isinstance(files,dict) or set(files)!=REQUIRED:
        raise ValueError("Expected a completed raw development model fold")
    if identity.get("system")!=system or identity.get("fold")!=fold or not re.fullmatch(r"[A-Za-z0-9_-]+",system):
        raise ValueError("Checkpoint identity mismatch")
    for path,checksum in files.items():
        if not isinstance(checksum,str) or not re.fullmatch("[0-9a-f]{64}",checksum) or digest(source/path)!=checksum:
            raise ValueError("Raw checkpoint member hash mismatch")
    if identity.get("plan_sha256")!=digest(plan):
        raise ValueError("Fold plan hash mismatch")
    gate=identity.get("gate1_commit")
    if not isinstance(gate,str) or not re.fullmatch("[0-9a-f]{40}",gate):
        raise ValueError("Missing exact Gate1 commit")
    subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",gate,"HEAD"],check=True)
    for field,path in (("corpus_sha256",GATE_CORPUS),("protocol_sha256",GATE_PROTOCOL)):
        raw=subprocess.check_output(["git","-C",str(ROOT),"show",f"{gate}:{path}"])
        if identity.get(field)!=sha256(raw).hexdigest() or digest(ROOT/path)!=identity[field]:
            raise ValueError("Gate1 frozen corpus/protocol mismatch")
    return value


def run(source,plan,system,fold,output_dir,artifact_dir):
    verified=verify_checkpoint(source,plan,system,fold)
    prefix=output_dir/system/f"outer_{fold}"
    result=prefix.with_suffix(".json")
    calibration.main(["--plan",str(plan),"--inner-oof",str(source/"inner_oof.jsonl"),
                      "--outer-eval",str(source/"outer_eval.jsonl"),"--outer-fold",str(fold),
                      "--output",str(result)])
    report=json.loads(result.read_bytes())
    selected=report["threshold_fit_inner_only"]["selected"]
    thresholds={k:selected[k] for k in ("purchase","expense")}
    t=report["temperature_fit_inner_only"]["temperature"]
    export=calibration.export_scaled_artifact(source/"model_raw.json",source/"background_raw.json",
                                              artifact_dir/system/f"outer_{fold}",t,thresholds)
    if verified!=verify_checkpoint(source,plan,system,fold) or (
            report["input_sha256"]["inner_oof"]!=verified["files"]["inner_oof.jsonl"]
            or report["input_sha256"]["outer_eval"]!=verified["files"]["outer_eval.jsonl"]
            or export["raw_model_sha256"]!=verified["files"]["model_raw.json"]
            or export["raw_background_sha256"]!=verified["files"]["background_raw.json"]):
        raise ValueError("Raw source mutated during fold calibration")
    evidence={"system":system,"outer_fold":fold,"source_checkpoint_sha256":digest(source/"complete.json"),
              "raw_identity":verified["identity"],"raw_files":verified["files"],
              "calibration_report_sha256":digest(result),"calibration_script_sha256":digest(Path(calibration.__file__)),
              "checkpoint_script_sha256":digest(Path(__file__)),**export,
              "reproduce":["python","-m","research.v5.src.calibration_checkpoint","--source","<restored raw fold>",
                           "--plan","<restored fold_plan.json>","--system",system,"--fold",str(fold),
                           "--output-dir","<calibration output>","--artifact-dir","<temporary scaled artifact root>"],
              "note":"Scaled outer-fold artifacts can be deterministically reconstructed. Raw training archive and calibration report remain source of truth; this is development-only, not locked evaluation or a release candidate."}
    metadata=prefix.with_suffix(".export.json")
    data=(json.dumps(evidence,indent=2,allow_nan=False)+"\n").encode("utf-8")
    if metadata.exists() and metadata.read_bytes()!=data:
        raise ValueError("Existing export metadata differs")
    if not metadata.exists():
        calibration.atomic_bytes(metadata,data)
    raw=report["outer_eval_hard"]["raw"]
    threshold=report["outer_eval_hard"]["threshold"]
    return {"system":system,"fold":fold,"T":t,"thresholds":thresholds,
            "raw_f1":raw["macro_f1"],"raw_false_expense":[raw["false_expense"],raw["gold_non_expense"]],
            "threshold_f1":threshold["macro_f1"],"threshold_false_expense":[threshold["false_expense"],threshold["gold_non_expense"]],
            "nll_before":report["outer_eval_probability"]["before"]["nll"],
            "nll_after":report["outer_eval_probability"]["after"]["nll"],
            "artifact":{"model_sha256":export["scaled_model_sha256"],"background_sha256":export["scaled_background_sha256"],
                        "scaled_root":str(artifact_dir/system/f"outer_{fold}")}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",required=True,type=Path);p.add_argument("--plan",required=True,type=Path)
    p.add_argument("--system",required=True);p.add_argument("--fold",required=True,type=int)
    p.add_argument("--output-dir",required=True,type=Path);p.add_argument("--artifact-dir",required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.source,a.plan,a.system,a.fold,a.output_dir,a.artifact_dir),ensure_ascii=False))


if __name__=="__main__":
    main()
