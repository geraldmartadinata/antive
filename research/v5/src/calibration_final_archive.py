"""Byte-exact assembled final raw archive, no locked data or release manifest."""
from __future__ import annotations
import argparse
from hashlib import sha256
import io,json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

from research.v5.src.calibration import atomic_bytes
FILES=("background_raw.json","complete.json","config.json","dev_raw.jsonl","final_plan.json","full_train_oof.jsonl","model_raw.json")
LIMIT=50_000_000

def digest(b):return sha256(b).hexdigest()

def verified_members(data):
    if set(data)!=set(FILES):
        raise ValueError("Missing or extra assembled raw members")
    record=json.loads(data["complete.json"])
    if record["identity"].get("phase")!="final_raw_full_refit" or set(record["files"])!=set(FILES)-{"complete.json"}:
        raise ValueError("Not a final raw complete marker")
    if any(digest(data[n])!=h for n,h in record["files"].items()):
        raise ValueError("Raw complete marker SHA mismatch")
    return record

def pack(root):
    data={name:(root/name).read_bytes() for name in FILES}
    if any(len(b)>LIMIT for b in data.values()):
        raise ValueError("Raw file exceeds 50MB")
    record=verified_members(data)
    b=io.BytesIO()
    with ZipFile(b,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name in sorted(data):
            info=ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,data[name],compress_type=ZIP_DEFLATED,compresslevel=9)
    raw=b.getvalue()
    if len(raw)>LIMIT:raise ValueError("Archive exceeds 50MB")
    manifest={"schema":1,"kind":"assembled_final_raw","system":record["identity"]["system"],"C":record["identity"]["C"],
              "selection_commit":record["identity"]["selection_commit"],"archive":"assembled_raw.zip",
              "archive_bytes":len(raw),"archive_sha256":digest(raw),
              "members":{n:{"bytes":len(data[n]),"sha256":digest(data[n])} for n in FILES},
              "note":"Contains assembled raw development OOF, weights/background and descriptive dev logits. No owner locked data."}
    out={root/"assembled_raw.zip":raw,root/"assembled_raw.manifest.json":(json.dumps(manifest,indent=2)+"\n").encode()}
    for path,v in out.items():
        if path.exists() and path.read_bytes()!=v:raise ValueError("Existing archive differs")
    for path,v in out.items():
        if not path.exists():atomic_bytes(path,v)
    return manifest

def restore(root,manifest_path):
    m=json.loads(manifest_path.read_bytes())
    if m.get("schema")!=1 or m.get("kind")!="assembled_final_raw" or m.get("archive")!="assembled_raw.zip" or set(m.get("members",{}))!=set(FILES):
        raise ValueError("Invalid final raw manifest")
    zpath=manifest_path.parent/"assembled_raw.zip"
    if zpath.is_symlink() or zpath.stat().st_size>LIMIT:raise ValueError("Unsafe archive")
    raw=zpath.read_bytes()
    if len(raw)!=m["archive_bytes"] or digest(raw)!=m["archive_sha256"]:raise ValueError("Archive digest mismatch")
    data={}
    with ZipFile(io.BytesIO(raw)) as z:
        if len(z.infolist())!=len(FILES) or set(z.namelist())!=set(FILES):raise ValueError("Unsafe extra/missing/duplicate file")
        for info in z.infolist():
            expected=m["members"][info.filename]
            if info.is_dir() or info.file_size!=expected["bytes"] or info.file_size>LIMIT:raise ValueError("Member size mismatch")
            b=z.read(info)
            if digest(b)!=expected["sha256"]:raise ValueError("Member SHA mismatch")
            data[info.filename]=b
    record=verified_members(data)
    if (record["identity"]["selection_commit"]!=m["selection_commit"] or record["identity"]["system"]!=m["system"] or record["identity"]["C"]!=m["C"]):
        raise ValueError("Archive identity mismatch")
    for name,b in data.items():
        p=root/name
        if p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):raise ValueError("Unsafe restore target")
        if p.exists() and p.read_bytes()!=b:raise ValueError("Restore would overwrite different raw file")
    for name,b in data.items():
        if not (root/name).exists():atomic_bytes(root/name,b)
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("research/v5/results/final_raw/L1"))
    p.add_argument("--restore",type=Path,help="Manifest of assembled_raw ZIP; otherwise pack.")
    a=p.parse_args()
    print(json.dumps(restore(a.root,a.restore) if a.restore else pack(a.root)))

if __name__=="__main__":main()
