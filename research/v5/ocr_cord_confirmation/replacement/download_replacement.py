"""Fetch exact pinned source files into private storage; no data decoding."""
import argparse,hashlib,json,os,shutil,tempfile,urllib.request
from pathlib import Path
from .verify_source import verify_source
from .run_group import verify_auth
from ..dataset import MANIFEST,checked_file
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    for k in ("source-archive","remote-commit"):p.add_argument("--"+k,required=True)
    for k in ("repo","data-dir","authorization"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();verify_source(a.repo,a.source_archive,a.remote_commit);verify_auth(a.authorization,a.source_archive)
    d=a.data_dir.resolve()
    if d.is_relative_to(a.repo.resolve()):raise ValueError("Private data must be outside repo")
    d.mkdir(parents=True,exist_ok=True,mode=0o700)
    metas=[m for split in ("train","validation","test") for m in MANIFEST["splits"][split]]
    if shutil.disk_usage(d).free<sum(m["bytes"] for m in metas if not (d/m["filename"]).exists())+256*1024**2:raise ValueError("Insufficient disk")
    for m in metas:
        path=d/m["filename"]
        if path.exists():
            checked_file(path,m);print(json.dumps({"verified":m["filename"],"bytes":m["bytes"],"sha256":m["sha256"]}),flush=True);continue
        url=f'https://huggingface.co/datasets/{MANIFEST["dataset"]}/resolve/{MANIFEST["revision"]}/data/{m["filename"]}'
        fd,tmp=tempfile.mkstemp(prefix=".download-",dir=d)
        try:
            with os.fdopen(fd,"wb") as f,urllib.request.urlopen(url,timeout=120) as response:
                if not response.geturl().startswith("https://"):raise ValueError("NonHTTPS redirect")
                h=hashlib.sha256();n=0
                while chunk:=response.read(1024*1024):
                    n+=len(chunk)
                    if n>m["bytes"]:raise ValueError("Oversize")
                    h.update(chunk);f.write(chunk)
                f.flush();os.fsync(f.fileno())
            if n!=m["bytes"] or h.hexdigest()!=m["sha256"]:raise ValueError("Wrong source bytes")
            os.replace(tmp,path);checked_file(path,m)
            print(json.dumps({"verified":m["filename"],"bytes":n,"sha256":h.hexdigest()}),flush=True)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
if __name__=="__main__":main()
