"""Pinned CORD-v2 data manifest, protocol freeze verification and safe file hashing."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROJECT = Path(__file__).resolve().parent
BASELINE = "176eb5332d204e23765d06d79ebf6f3573d43a84"
REVISION = "7f0115a4b758a71d6473b8d085751692da2fef98"
PROTOCOL_REL = "research/v5/ocr_cord/PROTOCOL.md"
MANIFEST = json.loads((PROJECT / "dataset_manifest.json").read_text(encoding="utf8"))


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def file_sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args])


def freeze_check(commit: str, protocol_sha: str) -> None:
    if not re.fullmatch("[a-f0-9]{40}",commit) or not re.fullmatch("[a-f0-9]{64}",protocol_sha):
        raise ValueError("Full protocol commit and SHA-256 required")
    protocol = ROOT/PROTOCOL_REL
    if file_sha(protocol) != protocol_sha or digest(git(ROOT,"show",f"{commit}:{PROTOCOL_REL}")) != protocol_sha:
        raise ValueError("Protocol file is not identical to committed preregistration")
    if git(ROOT, "rev-parse", f"{commit}^").decode().strip() != BASELINE:
        raise ValueError("Protocol commit must directly descend from frozen main")
    subprocess.check_call(["git","-C",str(ROOT),"merge-base","--is-ancestor",commit,"HEAD"])
    # Prevent changes to any preregistered evaluator source between test runs.
    if git(ROOT,"diff",commit,"--","research/v5/ocr_cord"):
        raise ValueError("Evaluator protocol/source differs from frozen commit")


def checked_file(path: Path, split: str) -> None:
    meta = MANIFEST["splits"][split]
    if not path.is_file() or path.is_symlink() or path.stat().st_size != meta["bytes"]:
        raise ValueError("Dataset file size/path does not match pinned manifest")
    if file_sha(path) != meta["sha256"]:
        raise ValueError("Dataset file SHA does not match pinned manifest")
