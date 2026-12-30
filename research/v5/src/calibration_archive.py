"""Deterministic calibration result archive, with byte-verified restore.

Compatible in layout spirit with raw ablation_checkpoint, but only permits the
four completed calibration output files. Scaled outer model bytes are reproduced
from the raw archive plus export metadata, not duplicated.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from research.v5.src.calibration import atomic_bytes

MAX_BYTES=50_000_000
SUFFIXES=(".json",".export.json",".reliability.csv",".risk_coverage.csv")
ROOT=Path("research/v5/results/calibration")


def digest(raw):
    return sha256(raw).hexdigest()


def member_names(system,fold):
    if not isinstance(system,str) or not re.fullmatch("[A-Za-z0-9_-]+",system) or type(fold) is not int or not 1<=fold<=5:
        raise ValueError("Unsafe system or fold")
    return [f"{system}/outer_{fold}{suffix}" for suffix in SUFFIXES]


def summary(report):
    fit=report["temperature_fit_inner_only"]
    selected=report["threshold_fit_inner_only"]["selected"]
    raw=report["outer_eval_hard"]["raw"]
    threshold=report["outer_eval_hard"]["threshold"]
    p=report["outer_eval_probability"]
    return {"system":report["system"],"outer_fold":report["outer_fold"],"n_inner_oof":report["n_inner_oof"],
            "n_outer_eval":report["n_outer_eval"],"temperature":fit["temperature"],
            "thresholds":{k:selected[k] for k in ("purchase","expense")},
            "raw":{"macro_f1":raw["macro_f1"],"correct":raw["correct"],"false_expense":raw["false_expense"],
                   "non_expense":raw["gold_non_expense"]},
            "threshold":{"macro_f1":threshold["macro_f1"],"correct":threshold["correct"],
                         "false_expense":threshold["false_expense"],"non_expense":threshold["gold_non_expense"]},
            "nll_before":p["before"]["nll"],"nll_after":p["after"]["nll"],
            "brier_before":p["before"]["brier"],"brier_after":p["after"]["brier"],
            "ece_before":p["before"]["ece"],"ece_after":p["after"]["ece"]}


def pack(root,system,fold):
    names=member_names(system,fold)
    files={}
    for name in names:
        path=root/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_BYTES:
            raise ValueError("Incomplete or unsafe calibration output")
        files[name]=path.read_bytes()
    report=json.loads(files[names[0]])
    export=json.loads(files[names[1]])
    if report["system"]!=system or report["outer_fold"]!=fold or export["system"]!=system or export["outer_fold"]!=fold:
        raise ValueError("Calibration identity mismatch")
    if export["calibration_report_sha256"]!=digest(files[names[0]]) or report["csv_sha256"]!={
            "reliability":digest(files[names[2]]),"risk_coverage":digest(files[names[3]])}:
        raise ValueError("Calibration report/member digest mismatch")
    out=io.BytesIO()
    with ZipFile(out,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name in sorted(files):
            info=ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.compress_type=ZIP_DEFLATED
            info.external_attr=0o100644<<16
            z.writestr(info,files[name],compress_type=ZIP_DEFLATED,compresslevel=9)
    raw=out.getvalue()
    filename=f"{system}-outer_{fold}.zip"
    manifest={"schema":1,"kind":"calibration_fold","system":system,"fold":fold,"archive":filename,
              "archive_sha256":digest(raw),"archive_bytes":len(raw),
              "members":{name:{"bytes":len(files[name]),"sha256":digest(files[name])} for name in sorted(files)},
              "summary":summary(report),"scaled_model_sha256":export["scaled_model_sha256"],
              "scaled_background_sha256":export["scaled_background_sha256"]}
    path=root/"checkpoints"/filename
    mp=path.with_suffix(".manifest.json")
    mbytes=(json.dumps(manifest,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode()
    if len(raw)>MAX_BYTES:
        raise ValueError("Calibration archive above size cap")
    for p,b in ((path,raw),(mp,mbytes)):
        if p.exists() and p.read_bytes()!=b:
            raise ValueError("Existing archive checkpoint differs")
    for p,b in ((path,raw),(mp,mbytes)):
        if not p.exists():
            atomic_bytes(p,b)
    return manifest


def restore(root,manifest_path):
    manifest=json.loads(manifest_path.read_bytes())
    if manifest.get("schema")!=1 or manifest.get("kind")!="calibration_fold":
        raise ValueError("Wrong archive schema")
    names=member_names(manifest["system"],manifest["fold"])
    filename=f"{manifest['system']}-outer_{manifest['fold']}.zip"
    if manifest.get("archive")!=filename or set(manifest.get("members",{}))!=set(names):
        raise ValueError("Archive path/members mismatch")
    path=manifest_path.parent/filename
    if path.is_symlink() or path.stat().st_size>MAX_BYTES:
        raise ValueError("Unsafe archive")
    blob=path.read_bytes()
    if len(blob)!=manifest["archive_bytes"] or digest(blob)!=manifest["archive_sha256"]:
        raise ValueError("Archive digest mismatch")
    restored={}
    with ZipFile(io.BytesIO(blob)) as z:
        infos=z.infolist()
        if len(infos)!=len(names) or {i.filename for i in infos}!=set(names):
            raise ValueError("Extra, missing or duplicate member")
        for info in infos:
            expected=manifest["members"][info.filename]
            if info.is_dir() or info.file_size!=expected["bytes"] or not 0<=info.file_size<=MAX_BYTES:
                raise ValueError("Member size/type mismatch")
            raw=z.read(info)
            if digest(raw)!=expected["sha256"]:
                raise ValueError("Member digest mismatch")
            restored[info.filename]=raw
    report=json.loads(restored[names[0]])
    export=json.loads(restored[names[1]])
    if (summary(report)!=manifest["summary"] or export["calibration_report_sha256"]!=digest(restored[names[0]])
            or report["csv_sha256"]!={"reliability":digest(restored[names[2]]),"risk_coverage":digest(restored[names[3]])}
            or export["scaled_model_sha256"]!=manifest["scaled_model_sha256"]
            or export["scaled_background_sha256"]!=manifest["scaled_background_sha256"]):
        raise ValueError("Calibration archive summary/metadata mismatch")
    for name,raw in restored.items():
        dest=root/name
        if not dest.resolve().is_relative_to(root.resolve()) or dest.is_symlink():
            raise ValueError("Unsafe restore destination")
        if dest.exists() and dest.read_bytes()!=raw:
            raise ValueError("Existing restored calibration output differs")
    for name,raw in restored.items():
        if not (root/name).exists():
            atomic_bytes(root/name,raw)
    return manifest["summary"]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default=ROOT,type=Path)
    sub=p.add_subparsers(dest="action",required=True)
    pack_p=sub.add_parser("pack");pack_p.add_argument("--system",required=True);pack_p.add_argument("--fold",required=True,type=int)
    sub.add_parser("restore-all")
    args=p.parse_args()
    if args.action=="pack":
        result=pack(args.root,args.system,args.fold)
    else:
        manifests=sorted((args.root/"checkpoints").glob("*.manifest.json"))
        result=[restore(args.root,m) for m in manifests]
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main()
