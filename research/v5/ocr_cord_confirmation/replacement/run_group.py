"""Run exactly one next group from verified remote prefix, status-only journal."""
from __future__ import annotations
import argparse,fcntl,json,os,time
from pathlib import Path
from .checkpoint import BASE,R3,VERSIONS,ORDER,relpath,keys,validate,published_prefix,git,sha
from .verify_source import verify_source
from ..common import CONDITIONS,gold_total,transform
from ..dataset import file_sha,digest
from ..evaluate import environment,runtime_identity,make_client,call,smoke,append,FATAL_ERRORS
from ..run_confirmation import read_plan,source_rows,verify_namespace,save_once
EXPECTED_SELECTION="bfa8c0de71809390d4d685c950adb5e7b427ec15b6338a13e3b8646e4aeef044"
OCR_SHA={"baseline":"2fdf6de7926132f1877850054c7eee6bfebdcb6145b5a033ddae3ec5c20afd12","candidate":"2065c051ddf4134bb27720f594f5b9fdb9dff106b4a2c4105b8cd72a48007680"}
PROTOCOL="00a2e98921ef2b795f5f7880d01fc1397b321494"
def verify_auth(path,archive):
    a=json.loads(path.read_text())
    want={"decision":"OWNER_APPROVED_ONE_REPLACEMENT","original_protocol_commit":PROTOCOL,
          "source_archive_commit":archive,"baseline_commit":BASE,"candidate_commit":R3,
          "baseline_ocr_sha256":OCR_SHA["baseline"],"candidate_ocr_sha256":OCR_SHA["candidate"]}
    if a!=want:raise ValueError("Missing exact replacement authorization")
def next_group(prefix,role,group):
    if len(prefix)>=24 or ORDER[len(prefix)]!=(role,group):raise ValueError("Not next unpublished group")
def complete_local(target,role,group):
    final=target/"group.jsonl"
    if (target/"FATAL.json").exists():raise ValueError("Fatal group failure; stop, no restart")
    partial=target/"partial.jsonl"
    source=final if final.exists() else partial if partial.exists() and len(partial.read_bytes().splitlines())==125 else None
    if source is None:return None
    raw=source.read_bytes();rows=validate(raw,role,group)
    starts=target/"started.jsonl"
    if not starts.is_file():raise ValueError("Complete group lacks exact start journal")
    observed=[json.loads(line) for line in starts.read_bytes().splitlines()]
    expected=[{k:r[k] for k in ("sample_ordinal","condition","image_sha256")} for r in rows]
    if observed!=expected:raise ValueError("Complete group attempt journal mismatch")
    if source==partial:os.replace(partial,final)
    return final
def prepare_attempt(target,role,group,remote,recovery=None):
    if (target/"STARTED.json").exists():
        if recovery is None:raise ValueError("Incomplete prior attempt needs recorded outage authorization")
        note=json.loads(recovery.read_text())
        if note.get("decision")!="RESUME_INCOMPLETE_GROUP" or note.get("role")!=role or note.get("group")!=group or note.get("remote_commit")!=remote or not note.get("outage"):
            raise ValueError("Wrong recovery authorization")
        abandoned=target/"abandoned"/str(time.time_ns())
        abandoned.mkdir(mode=0o700,parents=True)
        for n in ("STARTED.json","partial.jsonl","started.jsonl"):
            p=target/n
            if p.exists():os.replace(p,abandoned/n)
        save_once(abandoned/"OUTAGE.json",note)
    elif recovery is not None:
        note=json.loads(recovery.read_text())
        if note.get("decision")!="RESUME_INCOMPLETE_GROUP" or note.get("role")!=role or note.get("group")!=group or note.get("remote_commit")!=remote or not note.get("outage"):
            raise ValueError("Wrong recovery authorization")
        save_once(target/"RECOVERY.json",note)
    save_once(target/"STARTED.json",{"role":role,"group":group,"remote_commit":remote})
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("source-archive","remote-commit"):p.add_argument("--"+k,required=True)
    for k in ("repo","runtime-root","private-root","data-dir","validation","test","authorization"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--role",choices=VERSIONS,required=True);p.add_argument("--group",type=int,required=True);p.add_argument("--recovery-note",type=Path)
    a=p.parse_args()
    if os.environ.get("ORT_DISABLE_TELEMETRY")!="1":raise ValueError("No telemetry optout")
    verify_namespace();verify_auth(a.authorization,a.source_archive);verify_source(a.repo,a.source_archive,a.remote_commit)
    prefix=published_prefix(a.repo,a.remote_commit);next_group(prefix,a.role,a.group)
    root=a.private_root.resolve()
    from .checkpoint import ROOT
    if root.is_relative_to(ROOT) or root.is_relative_to(a.runtime_root.resolve()):raise ValueError("Private output in repo")
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    target=root/a.role/f"group-{a.group:02d}"
    with (root/"worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        target.mkdir(parents=True,mode=0o700,exist_ok=True)
        final=complete_local(target,a.role,a.group)
        if final is not None:
            print(json.dumps({"role":a.role,"group":a.group,"completed_units":125,"sha256":file_sha(final),"status":"publish_existing"}));return
        identity=runtime_identity(a.runtime_root.resolve(),a.role,VERSIONS[a.role])
        if identity["ocr_sha256"]!=OCR_SHA[a.role]:raise ValueError("Runtime OCR SHA drift")
        if a.role=="candidate" and git(a.runtime_root,"rev-parse","HEAD^{tree}").decode().strip()!="3f309c6f75e1d4ece91ff2dcc58ab249695a0012":raise ValueError("R3 tree drift")
        env=environment();train,keep,counts=read_plan(a)
        if counts!={"drawn":300,"cross_split":0,"within_sample":0,"retained":300} or digest(json.dumps(sorted(keep.items()),separators=(",",":")).encode())!=EXPECTED_SELECTION:
            raise ValueError("Exact frozen selection mismatch")
        wanted={i for i,_ in keys(a.role,a.group)}
        # Candidate image/eligibility identity compared to exact remote baseline group
        # before each HTTP call, but no outcome category accessed or compared.
        pair={}
        if a.role=="candidate":
            prior=validate(git(a.repo,"show",f"{a.remote_commit}:{relpath('baseline',a.group)}"),"baseline",a.group)
            pair={(r["sample_ordinal"],r["condition"]):(r["image_sha256"],r["exclusion_reason"]) for r in prior}
        prepare_attempt(target,a.role,a.group,a.remote_commit,a.recovery_note)
        try:
            client=make_client(a.runtime_root.resolve());smoke(client)
            n=0
            for ordinal,raw,annotation in source_rows(train,wanted,gold=True):
                if digest(raw)!=keep[ordinal]:raise ValueError("Source bytes changed")
                gold,reason=gold_total(annotation)
                for condition in CONDITIONS:
                    image_sha=None;err=None;pred=None
                    try:image,mime=transform(raw,condition,ordinal);image_sha=digest(image)
                    except Exception:err="transform_error"
                    if pair and pair[(ordinal,condition)]!=(image_sha,reason):
                        save_once(target/"FATAL.json",{"error":"paired_transform_or_eligibility_mismatch"})
                        raise ValueError("Paired source/eligibility mismatch")
                    append(target/"started.jsonl",{"sample_ordinal":ordinal,"condition":condition,"image_sha256":image_sha})
                    if err is None:pred,err,_=call(client,image,mime)
                    if err in FATAL_ERRORS:
                        save_once(target/"FATAL.json",{"error_kind":err})
                        raise ValueError("Fatal runtime failure; no group restart")
                    status="excluded" if reason else "empty" if pred is None else "correct" if pred==gold else "wrong"
                    append(target/"partial.jsonl",{"sample_ordinal":ordinal,"condition":condition,"image_sha256":image_sha,"status":status,"exclusion_reason":reason,"error_kind":err,"code_version":VERSIONS[a.role]})
                    n+=1
                    if n%25==0:print(json.dumps({"role":a.role,"group":a.group,"completed_units":n}),flush=True)
            if n!=125:raise ValueError("Incomplete group")
            final=complete_local(target,a.role,a.group)
            if final is None:raise ValueError("No finalized group")
        except Exception:
            if not (target/'FATAL.json').exists():save_once(target/'FATAL.json',{'error':'unexpected_runtime_or_integrity_failure'})
            raise
        print(json.dumps({"role":a.role,"group":a.group,"completed_units":125,"sha256":file_sha(final),"status":"ready_to_publish"}),flush=True)
if __name__=="__main__":main()
