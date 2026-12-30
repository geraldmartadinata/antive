from __future__ import annotations
import hashlib,json,random,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PROJECT=Path(__file__).resolve().parent
REL=PROJECT.relative_to(ROOT).as_posix()
BASELINE="176eb5332d204e23765d06d79ebf6f3573d43a84"
MANIFEST=json.loads((PROJECT/"dataset_manifest.json").read_text())
def digest(raw): return hashlib.sha256(raw).hexdigest()
def file_sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def git(root,*args): return subprocess.check_output(["git","-C",str(root),*args])
def freeze_check(commit,protocol_sha):
    if git(ROOT,"rev-parse","HEAD").decode().strip()!=commit or git(ROOT,"rev-parse",f"{commit}^").decode().strip()!=BASELINE:
        raise ValueError("Not exact protocol commit/direct baseline parent")
    if git(ROOT,"status","--porcelain","--",REL): raise ValueError("Protocol sources dirty")
    if file_sha(PROJECT/"CONFIRMATION_PROTOCOL.md")!=protocol_sha: raise ValueError("Protocol digest mismatch")
def checked_file(path,meta):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=meta["bytes"] or file_sha(path)!=meta["sha256"]:
        raise ValueError("Wrong pinned dataset bytes")
def sample_order():
    path=PROJECT/"sample_order.json"
    result=json.loads(path.read_text())
    if file_sha(path)!=MANIFEST["sample_order_sha256"] or result!=random.Random(20261231).sample(range(800),300):
        raise ValueError("Frozen sample order mismatch")
    return result
