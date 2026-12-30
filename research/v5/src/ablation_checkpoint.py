"""Deterministic, portable M2.2 per-fold ZIP checkpoints.

Commands:
  python -m research.v5.src.ablation_checkpoint pack --system L2 --fold 1
  python -m research.v5.src.ablation_checkpoint pack-plans
  python -m research.v5.src.ablation_checkpoint restore --archive .../L2-outer_1.zip
  python -m research.v5.src.ablation_checkpoint restore-all

All original raw checkpoint members are preserved exactly. Restore requires
the adjacent manifest, checks archive and member SHA256, complete marker,
regular file modes, paths and sizes; rejects traversal/symlinks/duplicates,
never overwrites conflicting or partial files.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import zipfile
import shutil

ROOT=Path("research/v5/results/ablation")
FOLD_FILES={"background_raw.json","complete.json","grid.json","inner_oof.jsonl","model_raw.json","outer_eval.jsonl"}
PLAN_FILES={"base.json","LC10.json","LC25.json","LC50.json"}
SYSTEM=re.compile(r"(?:B[012]|L[123]|LC(?:10|25|50)|(?:drop|only)_(?:character|word|sequence|context|event))\Z")
LIMIT=50_000_000
TOTAL_LIMIT=6*LIMIT

def digest(data):return hashlib.sha256(data).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()
def atomic_write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_symlink():raise ValueError(f"Refusing symlink: {path}")
    if path.exists():
        if path.read_bytes()==data:return
        raise FileExistsError(f"Conflicting checkpoint: {path}")
    fd,temporary=tempfile.mkstemp(dir=path.parent,prefix=".ablation-",suffix=".tmp")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        if path.exists():raise FileExistsError(path)
        os.replace(temporary,path)
    finally:
        if os.path.exists(temporary):os.unlink(temporary)

def _safe_relative(root,relative):
    # Validate each parent path before reading/writing. The user chooses root.
    if root.is_symlink():raise ValueError("Checkpoint root symlink")
    path=PurePosixPath(relative)
    if path.is_absolute() or any(part in {"..","."} for part in path.parts) or "\\" in relative:
        raise ValueError("Unsafe archive member")
    current=root
    for part in path.parts:
        current=current/part
        if current.is_symlink():raise ValueError(f"Symlink rejected: {current}")
    return current

def _expected(kind,system=None,fold=None):
    if kind=="plans":
        if system is not None or fold is not None: raise ValueError("Plan archive must not claim a fold")
        return "plans", {f"plans/{name}" for name in PLAN_FILES}
    if kind!="fold" or not isinstance(system,str) or not SYSTEM.fullmatch(system) or type(fold) is not int or fold not in range(1,6):
        raise ValueError("Invalid fold system/number")
    prefix=f"{system}/outer_{fold}"
    files={"complete.json","grid.json","outer_eval.jsonl"} if system in {"B0","B1"} else FOLD_FILES
    return f"{system}-outer_{fold}",{f"{prefix}/{name}" for name in files}

def _verify_complete(files,kind,system=None,fold=None):
    if kind!="fold":return
    prefix=f"{system}/outer_{fold}/"
    marker=json.loads(files[prefix+"complete.json"])
    expected={"grid.json","outer_eval.jsonl"} if system in {"B0","B1"} else FOLD_FILES-{"complete.json"}
    if set(marker["files"])!=expected:
        raise ValueError("Wrong complete member list")
    if marker["identity"]["system"]!=system or marker["identity"]["fold"]!=fold:
        raise ValueError("Fold marker identity mismatch")
    if any(digest(files[prefix+name])!=expected for name,expected in marker["files"].items()):
        raise ValueError("Complete marker SHA mismatch")

def pack(root,kind,system=None,fold=None):
    name,expected=_expected(kind,system,fold);files={}
    for member in sorted(expected):
        path=_safe_relative(root,member)
        if not path.is_file() or path.stat().st_size>LIMIT:raise ValueError(f"Missing, irregular or >50MB member: {path}")
        files[member]=path.read_bytes()
    _verify_complete(files,kind,system,fold)
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9,strict_timestamps=True) as z:
        for member,data in files.items():
            info=zipfile.ZipInfo(member,date_time=(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(stat.S_IFREG|0o644)<<16
            info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    payload=stream.getvalue()
    if len(payload)>LIMIT:raise ValueError("Archive >50MB; do not commit")
    manifest={"schema":1,"kind":kind,"system":system,"fold":fold,"archive":name+".zip",
              "archive_sha256":digest(payload),"archive_bytes":len(payload),
              "members":{member:{"sha256":digest(data),"bytes":len(data)} for member,data in files.items()}}
    directory=_safe_relative(root,"checkpoints")
    archive=directory/(name+".zip")
    atomic_write(archive,payload)
    atomic_write(directory/(name+".manifest.json"),canonical(manifest))
    return archive,manifest

def verify_archive(archive):
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size>LIMIT:raise ValueError("Unsafe archive")
    mf=archive.with_suffix(".manifest.json")
    if mf.is_symlink() or not mf.is_file() or mf.stat().st_size>1_000_000:raise ValueError("Invalid manifest")
    manifest=json.loads(mf.read_bytes())
    if manifest["schema"]!=1:raise ValueError("Unexpected checkpoint schema")
    kind,system,fold=(manifest[key] for key in ("kind","system","fold"))
    name,expected=_expected(kind,system,fold)
    if archive.name!=name+".zip" or manifest["archive"]!=archive.name or set(manifest["members"])!=expected:
        raise ValueError("Manifest names differ")
    data=archive.read_bytes()
    if len(data)!=manifest["archive_bytes"] or digest(data)!=manifest["archive_sha256"]:
        raise ValueError("Archive SHA/size mismatch")
    files={};total=0
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members=z.infolist()
        names=[member.filename for member in members]
        if set(names)!=expected or len(set(names))!=len(names):
            raise ValueError("Unexpected or duplicate archive path")
        for member in members:
            path=PurePosixPath(member.filename)
            mode=member.external_attr>>16
            if path.is_absolute() or "\\" in member.filename or any(part in {"..","."} for part in path.parts) or member.is_dir() or not stat.S_ISREG(mode):
                raise ValueError("Unsafe ZIP member (path or symlink/nonregular)")
            spec=manifest["members"][member.filename]
            if member.file_size!=spec["bytes"] or not 0<=member.file_size<=LIMIT:
                raise ValueError("Invalid uncompressed member size")
            total+=member.file_size
            if total>TOTAL_LIMIT:raise ValueError("Archive unpacked total too large")
            with z.open(member) as f:
                raw=f.read(LIMIT+1)
            if len(raw)!=spec["bytes"] or digest(raw)!=spec["sha256"]:
                raise ValueError("ZIP member SHA/size mismatch")
            files[member.filename]=raw
    _verify_complete(files,kind,system,fold)
    return files,manifest

def restore(root,archive):
    files,manifest=verify_archive(archive)
    folder="plans" if manifest["kind"]=="plans" else f"{manifest['system']}/outer_{manifest['fold']}"
    target=_safe_relative(root,folder)
    if target.exists():
        if not target.is_dir():raise ValueError("Checkpoint target not a folder")
        for path,data in files.items():
            dest=_safe_relative(root,path)
            if not dest.is_file() or dest.read_bytes()!=data:raise FileExistsError(f"Partial/conflicting checkpoint: {dest}")
        print(f"Verified existing {folder}")
        return
    target.parent.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(dir=target.parent,prefix=".restore-"))
    try:
        for path,data in files.items():
            name=PurePosixPath(path).name
            out=work/name
            with out.open("xb") as f:
                f.write(data);f.flush();os.fsync(f.fileno())
        if target.exists():raise FileExistsError(target)
        os.replace(work,target)
    finally:
        if work.exists():shutil.rmtree(work)
    print(f"Restored {folder} ({len(files)} exact members)")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("pack");q.add_argument("--system",required=True);q.add_argument("--fold",type=int,required=True)
    sub.add_parser("pack-plans")
    q=sub.add_parser("restore");q.add_argument("--archive",type=Path,required=True)
    sub.add_parser("restore-all")
    q=sub.add_parser("verify");q.add_argument("--archive",type=Path,required=True)
    a=p.parse_args()
    if a.command in {"pack","pack-plans"}:
        archive,m=pack(a.root,"plans" if a.command=="pack-plans" else "fold",getattr(a,"system",None),getattr(a,"fold",None))
        print(json.dumps({"archive_path":str(archive),**m},sort_keys=True))
    elif a.command=="verify":
        f,m=verify_archive(a.archive);print(json.dumps({"verified":len(f),"archive_sha256":m["archive_sha256"]}))
    elif a.command=="restore":restore(a.root,a.archive)
    else:
        archives=sorted(_safe_relative(a.root,"checkpoints").glob("*.zip"))
        if not archives:raise ValueError("No checkpoint archives")
        # Verify all first to avoid partial restoration caused by corrupt inputs.
        for archive in archives:verify_archive(archive)
        for archive in archives:restore(a.root,archive)

if __name__=="__main__":main()
