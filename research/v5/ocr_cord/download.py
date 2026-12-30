"""Download only pinned public CORD-v2 validation or test file into private storage."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import urllib.request
from pathlib import Path

from .dataset import MANIFEST, REVISION, checked_file, freeze_check


def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--split",choices=("validation","test"),required=True)
    p.add_argument("--private-directory",type=Path,required=True)
    p.add_argument("--protocol-commit")
    p.add_argument("--protocol-sha")
    a=p.parse_args()
    if a.split=="test":
        if not a.protocol_commit or not a.protocol_sha:
            p.error("Test download requires committed protocol identity")
        freeze_check(a.protocol_commit,a.protocol_sha)
    meta=MANIFEST["splits"][a.split]
    directory=a.private_directory.resolve()
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    os.chmod(directory,0o700)
    path=directory/meta["filename"]
    if path.exists():
        checked_file(path,a.split)
        print(json.dumps({"split":a.split,"status":"verified_cached","bytes":meta["bytes"],"sha256":meta["sha256"]}))
        return
    url=f"https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/{REVISION}/data/{meta['filename']}"
    req=urllib.request.Request(url,headers={"User-Agent":"Antive-CORD-research/1.0"})
    fd,tmp=tempfile.mkstemp(prefix=".download-",dir=directory)
    try:
        h=hashlib.sha256(); n=0
        with os.fdopen(fd,"wb") as f, urllib.request.urlopen(req,timeout=120) as response:
            if not response.geturl().startswith("https://"):
                raise ValueError("Non-HTTPS dataset redirect")
            while chunk:=response.read(1024*1024):
                n+=len(chunk)
                if n>meta["bytes"]:
                    raise ValueError("Dataset larger than expected")
                h.update(chunk);f.write(chunk)
            f.flush();os.fsync(f.fileno())
        if n!=meta["bytes"] or h.hexdigest()!=meta["sha256"]:
            raise ValueError("Pinned dataset integrity check failed")
        if path.exists():
            raise FileExistsError("Dataset destination unexpectedly exists")
        os.rename(tmp,path)
        print(json.dumps({"split":a.split,"status":"downloaded","bytes":n,"sha256":h.hexdigest()}))
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


if __name__=="__main__":
    main()
