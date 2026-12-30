"""Restore approved V4c model/background/manifest ZIPs, never private OOF rows."""
from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path

MEMBERS = {"model_v4c.json", "background_v4c.json", "manifest.json"}
ARTIFACTS = {f"fold-{i}" for i in range(1, 6)} | {"final"}
MAX_MEMBER = 10_000_000
MAX_ARCHIVE = 50_000_000


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def restore(directory: Path, output: Path) -> dict:
    index = json.loads((directory / "SAFE_ARTIFACTS.json").read_bytes())
    entries = index.get("archives", [])
    if len(entries) != len(ARTIFACTS) or {item["artifact"] for item in entries} != ARTIFACTS:
        raise ValueError("Unexpected safe archive inventory")
    results = {}
    for item in entries:
        label = item["artifact"]
        archive = directory / (label + "-safe.zip")
        if item["zip_name"] != archive.name or set(item["members"]) != MEMBERS:
            raise ValueError("Unexpected archive/member names")
        if archive.stat().st_size != item["zip_bytes"] or archive.stat().st_size > MAX_ARCHIVE:
            raise ValueError("Unexpected archive size")
        if digest(archive.read_bytes()) != item["zip_sha256"]:
            raise ValueError("Archive SHA-256 mismatch")
        target = output / ("candidate" if label == "final" else "folds/" + label)
        if target.exists() and (not target.is_dir() or target.is_symlink()):
            raise ValueError("Output not a regular directory")
        data = {}
        with zipfile.ZipFile(archive) as z:
            if len(z.infolist()) != len(MEMBERS) or set(z.namelist()) != MEMBERS:
                raise ValueError("Unexpected ZIP entries or duplicate member")
            for member in z.infolist():
                meta = item["members"][member.filename]
                if member.file_size != meta["bytes"] or member.file_size > MAX_MEMBER:
                    raise ValueError("Unexpected member size")
                raw = z.read(member)
                if len(raw) != meta["bytes"] or digest(raw) != meta["sha256"]:
                    raise ValueError("Member SHA-256 mismatch")
                data[member.filename] = raw
        manifest = json.loads(data["manifest.json"])
        for name in ("model_v4c.json", "background_v4c.json"):
            if manifest["artifacts"][name] != item["members"][name]:
                raise ValueError("Manifest/member identity mismatch")
        if target.exists():
            for name, raw in data.items():
                target_file = target / name
                if not target_file.is_file() or target_file.is_symlink() or target_file.read_bytes() != raw:
                    raise ValueError("Would overwrite an existing different artifact")
            results[label] = "verified_cached"
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".restore-", dir=target.parent) as temp:
            staged = Path(temp) / "result"
            staged.mkdir()
            for name, raw in data.items():
                (staged / name).write_bytes(raw)
            staged.rename(target)
        results[label] = "restored"
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(restore(args.directory.resolve(), args.output.resolve()), sort_keys=True))


if __name__ == "__main__":
    main()
