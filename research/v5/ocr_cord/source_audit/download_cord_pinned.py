"""Pinned official CORD-v2 byte-only download and source manifest.

By default downloads validation only. Test bytes require explicit --a1-sealed-test
and a separate directory; this script never parses test data or prints receipt
contents. No training images are downloaded by default. No public upload.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import urllib.request

DATASET="naver-clova-ix/cord-v2"
REVISION="7f0115a4b758a71d6473b8d085751692da2fef98"
HF="https://huggingface.co"
INFO_URL=f"{HF}/api/datasets/{DATASET}/revision/{REVISION}?blobs=true"
RESOLVE=f"{HF}/datasets/{DATASET}/resolve/{REVISION}/"
FILES={
"data/test-00000-of-00001-9c204eb3f4e11791.parquet":("test",234202795,"51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7"),
"data/train-00000-of-00004-b4aaeceff1d90ecb.parquet":("train",490224630,"da3994eee1bf9bd3c57f0d53a72c3a6812c8696c5ba26245987949ddf73483cc"),
"data/train-00001-of-00004-7dbbe248962764c5.parquet":("train",441418432,"cce4def16a0d6a6c75f80be712f7494c56c318a8829b712f5c62650155c9e58e"),
"data/train-00002-of-00004-688fe1305a55e5cc.parquet":("train",443802181,"591e2db8fe8b1d364b054f46e8c375b7f00e72578914ba46a573b6858162cab2"),
"data/train-00003-of-00004-2d0cd200555ed7fd.parquet":("train",455555434,"1ffd9de8d6fbcee7630fd4cdfedff05b9b7fabc0fae4fc17557c5fe7cf178748"),
"data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet":("validation",242080800,"0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15"),
}
META={"README.md":(27,"835f3f7d88a86e05a882c6a6b6333da6ab874776385f85473798769d767c2fca"),
      "dataset_infos.json":(1048,"f6bf08c14985d5dfd9d26f7dcbfbe1f662891c6dadc284ecd3dc57716a49e7da")}
COUNTS={"train":800,"validation":100,"test":100}

def fetch_small(url):
    with urllib.request.urlopen(url,timeout=60) as f:
        raw=f.read(1_000_001)
    if len(raw)>1_000_000:
        raise ValueError("Unexpected metadata size")
    return raw

def sha256(raw):
    return hashlib.sha256(raw).hexdigest()

def verify_file(dst,size,digest):
    if dst.stat().st_size!=size:
        raise ValueError("Cached file size mismatch")
    with dst.open("rb") as f:
        measured=hashlib.file_digest(f,"sha256").hexdigest()
    if measured!=digest:
        raise ValueError("Cached file SHA mismatch")
    return {"size_bytes":size,"measured_sha256":measured}

def stream_file(path,dst,size,digest):
    if dst.exists():
        return verify_file(dst,size,digest)
    partial=dst.with_suffix(dst.suffix+".part")
    if partial.exists():
        raise ValueError("Stale partial file; remove only this exact path and retry")
    n=0; hash_obj=hashlib.sha256()
    try:
        with urllib.request.urlopen(RESOLVE+path,timeout=90) as src, partial.open("xb") as out:
            os.fchmod(out.fileno(),0o600)
            while chunk:=src.read(1024*1024):
                n+=len(chunk)
                if n>size: raise ValueError("Pinned size exceeded")
                hash_obj.update(chunk)
                out.write(chunk)
        if n!=size or hash_obj.hexdigest()!=digest:
            raise ValueError("Pinned size/hash mismatch")
        partial.rename(dst)
    except Exception:
        partial.unlink(missing_ok=True)
        raise
    return verify_file(dst,size,digest)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output-dir",type=Path,required=True)
    p.add_argument("--split",choices=("validation","test"),default="validation")
    p.add_argument("--a1-sealed-test",action="store_true",help="A1 only: explicitly authorize fetching bytes, not reading test rows")
    a=p.parse_args()
    if a.split=="test" and not a.a1_sealed_test:
        p.error("test bytes restricted to A1; use explicit --a1-sealed-test")
    if a.split=="validation" and a.a1_sealed_test:
        p.error("invalid validation/test flag combination")
    a.output_dir.mkdir(parents=True,mode=0o700,exist_ok=True)
    if any(x.is_file() and ((a.split=="validation" and x.name.startswith("test-")) or (a.split=="test" and x.name.startswith("validation-"))) for x in a.output_dir.iterdir()):
        raise ValueError("Validation and test must use different directories")
    meta=json.loads(fetch_small(INFO_URL))
    if meta.get("sha")!=REVISION or meta.get("id")!=DATASET or meta.get("cardData",{}).get("license")!="cc-by-4.0":
        raise ValueError("Pinned dataset identity/license mismatch")
    siblings={x["rfilename"]:x for x in meta["siblings"]}
    manifest={"dataset":DATASET,"revision":REVISION,"metadata_url":INFO_URL,
      "license_id":"CC-BY-4.0","license_url":"https://creativecommons.org/licenses/by/4.0/",
      "dataset_page":f"{HF}/datasets/{DATASET}",
      "readme_url":RESOLVE+"README.md",
      "original_repo":"https://github.com/clovaai/cord",
      "original_repo_revision":"327310ce58c1623255821d062b3a759ff3789e3c",
      "original_repo_readme_url":"https://github.com/clovaai/cord/blob/327310ce58c1623255821d062b3a759ff3789e3c/README.md",
      "original_repo_readme_sha256":"827f4828fa7e8262cb942f424e0c2db695b8422636977537949a24e483e9e7f6",
      "paper":"Park et al., CORD: A Consolidated Receipt Dataset for Post-OCR Parsing, NeurIPS 2019 Document Intelligence Workshop",
      "paper_url":"https://openreview.net/pdf?id=SJl3z659UH","split_counts":COUNTS,"files":{},
      "metadata_files":{},"scope":"Byte verification; no receipt contents printed. Test file read/scoring is controlled separately by A1."}
    for name,(size,digest) in META.items():
        raw=fetch_small(RESOLVE+name)
        if len(raw)!=size or sha256(raw)!=digest:
            raise ValueError("Pinned dataset metadata size/hash mismatch")
        if name=="dataset_infos.json":
            row=next(iter(json.loads(raw).values()))
            if {k:v["num_examples"] for k,v in row["splits"].items()}!=COUNTS or row["license"]!="Creative Commons Attribution 4.0 International License":
                raise ValueError("Dataset split or license metadata mismatch")
        dst=a.output_dir/name
        if dst.exists() and dst.read_bytes()!=raw:raise ValueError("Cached metadata mismatch")
        dst.write_bytes(raw)
        manifest["metadata_files"][name]={"url":RESOLVE+name,"size_bytes":size,"measured_sha256":digest}
    for name,(split,size,digest) in FILES.items():
        remote=siblings[name]
        if remote.get("size")!=size or remote.get("lfs",{}).get("sha256")!=digest:
            raise ValueError("Pinned LFS metadata mismatch")
        info={"split":split,"size_bytes":size,"published_lfs_sha256":digest,"url":RESOLVE+name,"measured_sha256":None,
              "verification":"metadata_only"}
        if split==a.split:
            local=stream_file(name,a.output_dir/Path(name).name,size,digest)
            info.update(local);info["verification"]="downloaded_bytes_sha256"
        manifest["files"][name]=info
    # No train sampling performed: validation-only development (100; train=0).
    manifest["development"]={"validation_rows":COUNTS["validation"],"train_rows_downloaded_or_scored":0,
      "train_sample_limit":200,"train_sampling_seed_if_used":20261230}
    out=a.output_dir/f"source_manifest_{a.split}.json"
    out.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"manifest":out.name,"split":a.split,"verified":[{"filename":name,**x}
        for name,x in manifest["files"].items() if x["verification"]=="downloaded_bytes_sha256"]},sort_keys=True))

if __name__=="__main__":
    main()

