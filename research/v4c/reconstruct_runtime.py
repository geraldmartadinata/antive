"""Reconstruct an exact local-only V4c evaluation commit from safe artifacts.

No Git push, no training or validation data. The public v4fix (or feature-only
E2) parent and exact public evaluator source commit determine source bytes;
A1 model, background and training manifest must match expected hashes.
The original author/committer identity is derived from the pinned public
v4fix commit, not from a private key or credential.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
V4FIX="c359c31559994da42b400b2b0e9afc6de024addc"
SOURCES=("research/v4c/runtime.py","research/v4c/evaluate_locked.py",
         "research/v4c/evaluate_development.py","research/v4c/oof_http.py",
         "research/v4c/private_oof.py","research/v4c/make_manifest.py",
         "research/v5/src/eval_metrics.py","research/v5/shap/audit_regression.py","docs/ai/V4C_PROTOCOL.md")
ARTIFACTS=("model_v4c.json","background_v4c.json","training_manifest.json")


def git(root,*args,input=None):
    return subprocess.check_output(["git","-C",str(root),*args],input=input)


def fingerprint(raw):
    return sha256(raw).hexdigest()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,required=True,help="One exact commit receipt JSON")
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--background",type=Path,required=True)
    p.add_argument("--training-manifest",type=Path,required=True)
    a=p.parse_args(argv)
    r=json.loads(a.record.read_bytes())
    base,source,expected=r["parent"],r["source_commit"],r["commit"]
    name=r["candidate_id"]
    # Git object IDs and commit metadata are pinned by E1/E2 receipts.
    import re
    if any(not re.fullmatch("[0-9a-f]{40}",x) for x in (base,source,expected,r["tree"])):
        p.error("Exact full SHAs required")
    if not re.fullmatch("[A-Za-z0-9_-]{1,80}",name):
        p.error("Malformed candidate identifier")
    if any(not re.fullmatch(r"\d+ [+-]\d{4}",r[k]) for k in ("author_date","committer_date")):
        p.error("Malformed commit dates")
    raw_files={f"research/v4c/private-model/{key}":file.read_bytes()
               for key,file in zip(ARTIFACTS,(a.model,a.background,a.training_manifest),strict=True)}
    raw_files.update({path:git(ROOT,"show",f"{source}:{path}") for path in SOURCES})
    for path,raw in raw_files.items():
        if r["changed_files"][path]["sha256"]!=fingerprint(raw):
            p.error("Source or portable artifact hash mismatch")
    with tempfile.TemporaryDirectory(prefix="antive-reconstruct-") as tmp:
        work=Path(tmp)/"work"
        git(ROOT,"worktree","add","--detach",str(work),base)
        try:
            for path,raw in raw_files.items():
                dest=work/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
            subprocess.run(["python","-B","-m","research.v4c.make_manifest","--model",
                "research/v4c/private-model/model_v4c.json","--background","research/v4c/private-model/background_v4c.json",
                "--candidate-id",name,"--pin","docs/ai/V4C_PROTOCOL.md","--pin",
                "research/v4c/private-model/training_manifest.json","--output",
                "research/v4c/private-model/eval_manifest.json"],cwd=work,check=True)
            eval_path="research/v4c/private-model/eval_manifest.json"
            raw_files[eval_path]=(work/eval_path).read_bytes()
            if r["canonical_manifest_alias"]:
                alias="research/v4c/configs/frozen_candidate.json"
                (work/alias).parent.mkdir(parents=True,exist_ok=True)
                (work/alias).write_bytes(raw_files[eval_path]);raw_files[alias]=raw_files[eval_path]
            if set(raw_files)!=set(r["changed_files"]) or any(
                    fingerprint(raw_files[path])!=r["changed_files"][path]["sha256"] for path in raw_files):
                p.error("Generated manifest/source differs from evaluated tree")
            git(work,"add","--",*raw_files)
            tree=git(work,"write-tree").decode().strip()
            if tree!=r["tree"]:
                p.error("Reconstructed Git tree differs")
            ident=git(ROOT,"show","-s","--format=%an <%ae>",V4FIX).decode().strip()
            commit=(f"tree {tree}\nparent {base}\nauthor {ident} {r['author_date']}\n"
                    f"committer {ident} {r['committer_date']}\n\n{r['message']}\n").encode()
            actual=git(work,"hash-object","-t","commit","-w","--stdin",input=commit).decode().strip()
            if actual!=expected:
                p.error("Reconstructed commit differs")
            git(ROOT,"update-ref","refs/a5-private/reconstructed/"+name,actual)
            print(f"Verified exact commit {actual}, tree {tree}; local-only ref.")
        finally:
            git(work,"reset","--hard",base)
            git(ROOT,"worktree","remove",str(work))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
