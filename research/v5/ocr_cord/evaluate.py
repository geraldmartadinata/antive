"""One-shot private CORD test evaluator through Antive's actual OCR HTTP router."""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import importlib.metadata
import io
import json
import logging
import os
import platform
import socket
import sys
from collections import Counter
from pathlib import Path

from .common import CONDITIONS, gold_total, transform
from .dataset import BASELINE, MANIFEST, ROOT, checked_file, digest, file_sha, freeze_check, git

PACKAGE_PINS = {
    "rapidocr":"3.10.1", "onnxruntime":"1.32.0", "numpy":"2.6.0", "pillow":"12.3.0",
    "pyarrow":"25.0.1", "httpx":"0.29.0", "fastapi":"0.170.6",
    "opencv-python-headless":"5.1.0.95", "pyclipper":"1.4.0",
    "shapely":"2.2.0", "omegaconf":"2.4.0",
}
MODEL_PINS = {
    "PP-OCRv6_det_small.onnx":"090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f",
    "PP-OCRv6_rec_small.onnx":"6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884",
    "ch_ppocr_mobile_v2.0_cls_mobile.onnx":"e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c",
}
BASELINE_OCR_SHA = "2fdf6de7926132f1877850054c7eee6bfebdcb6145b5a033ddae3ec5c20afd12"
BASELINE_WRAPPER_SHA = "cb5568c3391ffd0bfbe34d1719a2666af18cba17d06897366a89a477f7f9d156"
FATAL_ERRORS = {"runtime_unavailable","unexpected_http","runtime_exception","invalid_api_contract"}


def environment() -> dict:
    versions = {name:importlib.metadata.version(name) for name in PACKAGE_PINS}
    if versions != PACKAGE_PINS or platform.python_version()!="3.12.16":
        raise ValueError("Evaluator dependency or Python drift")
    import rapidocr
    files = {}
    for filename, expected in MODEL_PINS.items():
        paths = list(Path(rapidocr.__file__).parent.rglob(filename))
        if len(paths)!=1 or file_sha(paths[0])!=expected:
            raise ValueError("OCR model package missing or changed")
        files[filename]=expected
    return {"python":platform.python_version(),"packages":versions,"onnx_sha256":files,
            "processor":platform.processor(),"cpu_affinity_count":len(os.sched_getaffinity(0))}


def deny_network() -> None:
    def blocked(*args,**kwargs):
        raise RuntimeError("network inference prohibited")
    socket.socket.connect=blocked
    socket.socket.connect_ex=blocked
    socket.create_connection=blocked
    socket.getaddrinfo=blocked


def runtime_identity(runtime: Path, role: str, commit: str) -> dict:
    head=git(runtime,"rev-parse","HEAD").decode().strip()
    if head!=commit or git(runtime,"status","--porcelain","--","antive","backend","app.py"):
        raise ValueError("Runtime checkout differs from pinned commit")
    ocr_sha=file_sha(runtime/"antive/ocr.py")
    if role=="baseline":
        if git(runtime,"diff",BASELINE,"--","antive","backend","app.py") or ocr_sha!=BASELINE_OCR_SHA:
            raise ValueError("Baseline application differs from exact main")
    else:
        changed = git(runtime,"diff","--name-only",BASELINE,"HEAD","--","antive","backend","app.py").decode().splitlines()
        if commit==BASELINE or ocr_sha==BASELINE_OCR_SHA or changed!=["antive/ocr.py"]:
            raise ValueError("Candidate must change only committed antive/ocr.py application source")
    wrapper_sha=file_sha(runtime/"backend/receipts.py")
    if wrapper_sha!=BASELINE_WRAPPER_SHA:
        raise ValueError("Production OCR HTTP wrapper changed")
    return {"commit":commit,"baseline_main":BASELINE,"ocr_sha256":ocr_sha,
            "wrapper_sha256":wrapper_sha}


def make_client(runtime: Path):
    # Import the exact production router, no custom OCR implementation. Its
    # read_receipt calls RapidOCR id/id (default deskew) in the production code.
    sys.path.insert(0,str(runtime))
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from backend import receipts
    from antive import ocr
    if not Path(ocr.__file__).resolve().is_relative_to(runtime) or not Path(receipts.__file__).resolve().is_relative_to(runtime):
        raise ValueError("OCR code imported from wrong checkout")
    app=FastAPI()
    app.include_router(receipts.router)
    logging.disable(logging.CRITICAL)
    deny_network()
    return TestClient(app,raise_server_exceptions=False)


def call(client, raw: bytes, mime: str) -> tuple[int|None,str|None,int|None]:
    # Do not retain or print response body or OCR text. Numeric total only.
    try:
        with open(os.devnull,"w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            response=client.post("/api/ocr/parse",content=raw,headers={"Content-Type":mime,"X-Antive-OCR-Consent":"1"})
    except Exception:
        return None,"runtime_exception",None
    code=response.status_code
    if code!=200:
        kind={413:"upload_limit",415:"unsupported_type",422:"unreadable_image",503:"runtime_unavailable"}.get(code,"unexpected_http")
        return None,kind,code
    if response.headers.get("Cache-Control")!="no-store":
        return None,"invalid_api_contract",code
    try:
        payload=response.json()
        pred=payload["draft"]["price"]
        if pred is not None and (type(pred) is not int or not 0<=pred<=10**12):
            return None,"invalid_api_contract",code
    except Exception:
        return None,"invalid_api_contract",code
    return pred,None,code


def smoke(client) -> dict:
    from PIL import Image,ImageDraw,ImageFont
    img=Image.new("RGB",(1000,320),"white")
    d=ImageDraw.Draw(img)
    face=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",44)
    d.text((50,40),"ANTIVE TEST",fill="black",font=face)
    d.text((50,130),"TOTAL PEMBAYARAN Rp 12.345",fill="black",font=face)
    d.text((50,235),"TERIMA KASIH",fill="black",font=face)
    buf=io.BytesIO();img.save(buf,format="PNG")
    pred,err,code=call(client,buf.getvalue(),"image/png")
    if code!=200 or err or pred!=12345:
        raise RuntimeError("Synthetic local OCR smoke did not return the exact amount")
    return {"status":"pass","expected":12345,"pred":pred,"http_status":code}


def append(path: Path, row: dict) -> None:
    with path.open("a",encoding="utf8") as f:
        f.write(json.dumps(row,separators=(",",":"),allow_nan=False)+"\n")
        f.flush();os.fsync(f.fileno())


def load_rows(path: Path) -> dict:
    out={}
    if not path.exists():return out
    with path.open(encoding="utf8") as f:
        for line in f:
            row=json.loads(line)
            key=(row["id"],row["condition"])
            if key in out:
                raise ValueError("Duplicate completed/start key in checkpoint")
            out[key]=row
    return out


def evaluate(a, env: dict, identity: dict) -> None:
    import pyarrow.parquet as pq
    checked_file(a.data,"test")
    target=a.private_root.resolve()/a.role
    # Prevent accidental publication with a normal git add.
    if target.is_relative_to(ROOT) or target.is_relative_to(a.runtime_root.resolve()):
        raise ValueError("Test result directory must be outside all repository checkouts")
    target.mkdir(parents=True,exist_ok=True,mode=0o700)
    os.chmod(target,0o700)
    lock=target/"evaluation.lock"
    with lock.open("a") as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        metadata={"role":a.role,"dataset":MANIFEST["dataset"],"dataset_revision":MANIFEST["revision"],
                  "dataset_sha256":MANIFEST["splits"]["test"]["sha256"],"protocol_commit":a.protocol_commit,
                  "protocol_sha256":a.protocol_sha,"runtime":identity,"environment":env,"conditions":list(CONDITIONS)}
        provenance=target/"provenance.json"
        if provenance.exists():
            if json.loads(provenance.read_text())!=metadata:
                raise ValueError("Existing checkpoint provenance differs")
        else:
            provenance.write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf8")
        log=target/"rows.jsonl"; starts=target/"started.jsonl"
        unknown_log=target/"unknown.jsonl"
        complete=load_rows(log); attempted=load_rows(starts); unknown=load_rows(unknown_log)
        if set(complete)&set(unknown) or not set(unknown).issubset(attempted):
            raise ValueError("Inconsistent unknown-attempt journal")
        if not set(complete).issubset(attempted):
            raise ValueError("Completed row lacks an attempt journal")
        if len(complete)==500:
            print(json.dumps({"role":a.role,"status":"verified_cached","rows":len(complete)}))
            return
        # Commit test actions one condition at a time. If interrupted after
        # journal start, never retry OCR for that unit and never fabricate a result.
        parquet=pq.ParquetFile(a.data)
        if parquet.metadata.num_rows!=100:
            raise ValueError("Official test row count differs from pinned manifest")
        client=make_client(a.runtime_root.resolve())
        smoke(client)
        for ordinal,batch in enumerate(parquet.iter_batches(batch_size=1,columns=["image","ground_truth"])):
            record=batch.to_pylist()[0]
            ident=f"cord-v2-test-{ordinal:03d}"
            raw=record["image"]["bytes"]
            if not isinstance(raw,bytes):
                raise ValueError("Unexpected test image structure")
            source_sha=digest(raw)
            gold,exclude=gold_total(record["ground_truth"])
            for condition in CONDITIONS:
                key=(ident,condition)
                prev=complete.get(key)
                if prev:
                    if prev["source_sha256"]!=source_sha or prev["gold"]!=gold or prev["exclusion_reason"]!=exclude:
                        raise ValueError("Checkpoint test identity differs")
                    continue
                err=None;code=None;pred=None;image_sha=None
                try:
                    image,mime=transform(raw,condition,ordinal)
                    image_sha=digest(image)
                except Exception:
                    err="transform_error"
                row={"id":ident,"source_sha256":source_sha,"condition":condition,"image_sha256":image_sha,
                     "gold":gold,"exclusion_reason":exclude}
                if key in attempted:
                    old=attempted[key]
                    if old["image_sha256"]!=image_sha:
                        raise ValueError("Interrupted attempt image hash mismatch")
                    if key not in unknown:
                        entry={"id":ident,"condition":condition,"image_sha256":image_sha,"status":"unknown_inflight"}
                        append(unknown_log,entry);unknown[key]=entry
                    continue
                else:
                    start={"id":ident,"condition":condition,"image_sha256":image_sha}
                    append(starts,start);attempted[key]=start
                    if err is None:pred,err,code=call(client,image,mime)
                status="excluded" if exclude else "empty" if pred is None else "correct" if pred==gold else "wrong"
                row.update(status=status,pred=pred,error_kind=err,http_status=code)
                append(log,row);complete[key]=row
                if err in FATAL_ERRORS:
                    print(json.dumps({"role":a.role,"status":"paused_runtime_failure","rows":len(complete),"error_kind":err}))
                    raise SystemExit(2)
            if (ordinal+1)%10==0:
                print(json.dumps({"role":a.role,"attempted_receipts":ordinal+1,"rows":len(complete)}),flush=True)
        if len(complete)!=500:
            print(json.dumps({"role":a.role,"status":"incomplete_unknown_units","observed_rows":len(complete),"unknown_units":len(unknown)}))
            raise SystemExit(2)
        print(json.dumps({"role":a.role,"status":"complete","rows":len(complete),
                          "exclusions":sum(r["status"]=="excluded" for r in complete.values()),
                          "error_count":sum(r["error_kind"] is not None for r in complete.values())}))


def main() -> None:
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--role",choices=("baseline","candidate"),required=True)
    p.add_argument("--runtime-root",type=Path,required=True)
    p.add_argument("--runtime-commit",required=True)
    p.add_argument("--protocol-commit",required=True)
    p.add_argument("--protocol-sha",required=True)
    p.add_argument("--data",type=Path)
    p.add_argument("--private-root",type=Path)
    p.add_argument("--smoke-only",action="store_true")
    a=p.parse_args()
    freeze_check(a.protocol_commit,a.protocol_sha)
    env=environment()
    identity=runtime_identity(a.runtime_root.resolve(),a.role,a.runtime_commit)
    if a.smoke_only:
        print(json.dumps({"runtime":identity,"environment":env,"smoke":smoke(make_client(a.runtime_root.resolve()))}))
        return
    if a.data is None or a.private_root is None:
        p.error("--data and --private-root required for test")
    evaluate(a,env,identity)


if __name__=="__main__":
    main()
