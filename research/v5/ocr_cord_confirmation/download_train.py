"""Pinned train shard download only after exact local protocol and A6 approval."""
import argparse,json,os,tempfile,urllib.request,hashlib,shutil
from pathlib import Path
from .dataset import MANIFEST,ROOT,freeze_check,checked_file,sample_order
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser();p.add_argument("--protocol-commit",required=True);p.add_argument("--protocol-sha",required=True);p.add_argument("--audit",type=Path,required=True);p.add_argument("--data-dir",type=Path,required=True);a=p.parse_args()
    freeze_check(a.protocol_commit,a.protocol_sha);sample_order()
    audit=json.loads(a.audit.read_text())
    if audit!={"audit":"A6_PASS","protocol_commit":a.protocol_commit,"protocol_sha256":a.protocol_sha}: raise ValueError("Missing exact A6 approval")
    out=a.data_dir.resolve()
    if out.is_relative_to(ROOT): raise ValueError("Private data outside repo")
    out.mkdir(parents=True,mode=0o700,exist_ok=True)
    metas=MANIFEST["splits"]["train"]
    missing=sum(m["bytes"] for m in metas if not (out/m["filename"]).exists())
    if shutil.disk_usage(out).free<missing+256*1024**2: raise ValueError("Insufficient private disk")
    for m in metas:
        path=out/m["filename"]
        if path.exists(): checked_file(path,m);continue
        url=f'https://huggingface.co/datasets/{MANIFEST["dataset"]}/resolve/{MANIFEST["revision"]}/data/{m["filename"]}'
        fd,tmp=tempfile.mkstemp(prefix=".download-",dir=out)
        try:
            with os.fdopen(fd,"wb") as f,urllib.request.urlopen(url,timeout=120) as response:
                if not response.geturl().startswith("https://"): raise ValueError("NonHTTPS redirect")
                h=hashlib.sha256();n=0
                while chunk:=response.read(1024*1024):
                    n+=len(chunk)
                    if n>m["bytes"]:raise ValueError("Oversize")
                    h.update(chunk);f.write(chunk)
                f.flush();os.fsync(f.fileno())
            if n!=m["bytes"] or h.hexdigest()!=m["sha256"]:raise ValueError("Wrong train source bytes")
            os.replace(tmp,path);checked_file(path,m)
            print(json.dumps({"downloaded":m["filename"],"bytes":n,"sha256":h.hexdigest()}),flush=True)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
if __name__=="__main__":main()
