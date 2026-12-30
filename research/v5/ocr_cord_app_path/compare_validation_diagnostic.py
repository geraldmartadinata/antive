"""Post-hoc validation-only raw API vs browser-preprocessed API paired diagnostic.
Consumes approved status+transform-SHA projection only. Never loads CORD,
test data, OCR text or numeric gold/pred values. Output is aggregate only.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
import hashlib

import numpy as np
from research.v5.ocr_cord.common import CONDITIONS, SEED
from research.v5.ocr_cord.summarize import STATUSES, REPLICATES, wilson, percentile
from research.v5.ocr_cord_app_path.evaluate_app import ORDINALS, AMENDMENT_SHA

VALIDATION_SHA="0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15"
COMMON_SHA="6f9fe97468d743fcf91e3a43865184429d45fb7984c4e9ecd2f50715c35f023d"
HF_REVISION="7f0115a4b758a71d6473b8d085751692da2fef98"

def load_projection(path):
    out={}
    allowed={"ordinal","condition","status","image_sha256"}
    for line in path.read_text().splitlines():
        row=json.loads(line)
        if set(row)!=allowed:raise ValueError("Projection must contain only approved minimum fields")
        key=(row["ordinal"],row["condition"])
        if type(key[0]) is not int or key in out:
            raise ValueError("Invalid duplicate/ordinal projection")
        if row["status"] not in ("correct","empty","wrong","excluded","upload_rejection","http_error","transform_error"):
            raise ValueError("Unknown raw API status")
        out[key]=(row["status"],row["image_sha256"])
    return out

def load_app(path):
    meta=json.loads((path/"provenance.json").read_text())
    if (meta["split"]!="validation" or meta["role"]!="baseline"
       or meta["dataset_sha256"]!=VALIDATION_SHA or meta["amendment_sha256"]!=AMENDMENT_SHA
       or meta["runtime"]["commit"]!="176eb5332d204e23765d06d79ebf6f3573d43a84"):
        raise ValueError("App validation provenance mismatch")
    out={}
    for line in (path/"rows.jsonl").read_text().splitlines():
        # Only the approved status and transform hash are used, not actual
        # numeric gold/pred fields in the private app result journal.
        r=json.loads(line)
        if not r["id"].startswith("cord-v2-validation-"):raise ValueError("Only validation allowed")
        key=(int(r["id"].rsplit("-",1)[1]),r["condition"])
        if key in out:raise ValueError("Duplicate app outcome")
        out[key]=(r["status"],r["image_sha256"])
    return meta,out

def norm(s):
    return "empty" if s in ("upload_rejection","http_error","transform_error") else s

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--app-dir",type=Path,required=True)
    p.add_argument("--raw-projection",type=Path,required=True)
    p.add_argument("--raw-provenance",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    # Raw provenance must be a safe aggregate/source-only JSON from A4.
    rawmeta=json.loads(a.raw_provenance.read_text())
    appmeta,app=load_app(a.app_dir)
    raw=load_projection(a.raw_projection)
    baseline=rawmeta.get("baseline_commit",rawmeta.get("runtime_commit"))
    protocol=rawmeta.get("primary_protocol_commit",rawmeta.get("protocol_commit"))
    if (baseline!="176eb5332d204e23765d06d79ebf6f3573d43a84"
        or rawmeta.get("dataset_sha256")!=VALIDATION_SHA or rawmeta.get("common_sha256")!=COMMON_SHA
        or rawmeta.get("dataset_revision")!=HF_REVISION or rawmeta.get("conditions")!=list(CONDITIONS)
        or rawmeta.get("transform_seed")!=SEED or rawmeta.get("n_units")!=100
        or rawmeta.get("source_sha256")!=appmeta["runtime"]["ocr_sha256"]
        or rawmeta.get("statuses_sha256")!=hashlib.sha256(a.raw_projection.read_bytes()).hexdigest()
        or protocol not in ("9f11a6b73c076a5101cb62a4d546292526d36e82","f9ffbc39af0debf23cb5e55773f89d10fb9382c5")):
        raise ValueError("Raw API validation provenance mismatch")
    env=rawmeta.get("environment",{})
    python=env.get("python",rawmeta.get("python"))
    packages=env.get("packages",rawmeta.get("packages"))
    models=env.get("onnx_sha256",rawmeta.get("onnx_sha256",rawmeta.get("model_sha256")))
    if python!=appmeta["environment"]["python"] or packages!=appmeta["environment"]["packages"] or models!=appmeta["environment"]["onnx_sha256"]:
        raise ValueError("Raw and app-path exact runtime packages/models differ")
    rawmeta={"baseline_commit":baseline,"protocol_commit":protocol,"dataset_sha256":VALIDATION_SHA,
             "dataset_revision":HF_REVISION,"common_sha256":COMMON_SHA,"conditions":list(CONDITIONS),
             "environment":{"python":python,"packages":packages,"onnx_sha256":models},
             "transform_seed":SEED,"source_sha256":appmeta["runtime"]["ocr_sha256"],
             "n_units":100}
    expected={(i,c) for i in ORDINALS for c in CONDITIONS}
    if set(raw)!=expected or set(app)!=expected:
        raise ValueError("Incomplete or wrong fixed validation pairs")
    for key in expected:
        if raw[key][1]!=app[key][1]:
            raise ValueError("Actual primary transform SHA mismatch")
        if (raw[key][0]=="excluded")!=(app[key][0]=="excluded"):
            raise ValueError("Eligibility mask mismatch")
    ids=[i for i in ORDINALS if app[(i,CONDITIONS[0])][0]!="excluded"]
    if not ids:raise ValueError("No annotated validation totals")
    for i in ORDINALS:
        if len({app[(i,c)][0]=="excluded" for c in CONDITIONS})!=1:
            raise ValueError("Eligibility changes by condition")
    r=np.asarray([[[norm(raw[(i,c)][0])==s for s in STATUSES] for c in CONDITIONS] for i in ids],dtype=np.int8)
    b=np.asarray([[[app[(i,c)][0]==s for s in STATUSES] for c in CONDITIONS] for i in ids],dtype=np.int8)
    if not np.all(r.sum(axis=2)==1) or not np.all(b.sum(axis=2)==1):
        raise ValueError("Unknown eligible status")
    n=len(ids); draws=np.random.default_rng(SEED).integers(0,n,size=(REPLICATES,n))
    delta=b-r
    out={}
    for j,c in enumerate(CONDITIONS):
        raw_count=r[:,j,:].sum(axis=0);app_count=b[:,j,:].sum(axis=0)
        out[c]={"attempted_each":len(ORDINALS),"eligible_each":n,"excluded_each":len(ORDINALS)-n,
            "raw_api_counts":{s:int(k) for s,k in zip(STATUSES,raw_count,strict=True)},
            "app_api_counts":{s:int(k) for s,k in zip(STATUSES,app_count,strict=True)},
            "raw_api_wilson95":{s:wilson(int(k),n) for s,k in zip(STATUSES,raw_count,strict=True)},
            "app_api_wilson95":{s:wilson(int(k),n) for s,k in zip(STATUSES,app_count,strict=True)},
            "app_minus_raw_rate":{s:float(v) for s,v in zip(STATUSES,delta[:,j,:].mean(axis=0),strict=True)},
            "paired_receipt_bootstrap95":{s:percentile(delta[draws,j,k].mean(axis=1)) for k,s in enumerate(STATUSES)},
            "raw_only_correct":int(np.count_nonzero((r[:,j,0]==1)&(b[:,j,0]==0))),
            "app_only_correct":int(np.count_nonzero((r[:,j,0]==0)&(b[:,j,0]==1))),
            "raw_status_categories":dict(Counter(raw[(i,c)][0] for i in ORDINALS))}
    raw_count=r.sum(axis=(0,1));app_count=b.sum(axis=(0,1))
    out["combined"]={"attempted_each":len(ORDINALS)*len(CONDITIONS),"eligible_each":n*len(CONDITIONS),
      "excluded_each":(len(ORDINALS)-n)*len(CONDITIONS),
      "raw_api_counts":{s:int(k) for s,k in zip(STATUSES,raw_count,strict=True)},
      "app_api_counts":{s:int(k) for s,k in zip(STATUSES,app_count,strict=True)},
      "raw_status_categories":dict(Counter(v[0] for v in raw.values())),
      "app_minus_raw_rate":{s:float(v) for s,v in zip(STATUSES,delta.mean(axis=(0,1)),strict=True)},
      "paired_receipt_cluster_bootstrap95":{s:percentile(delta[draws,:,k].mean(axis=(1,2))) for k,s in enumerate(STATUSES)}}
    report={"scope":"POST-HOC fixed-validation diagnostic: browser preprocessing to exact API vs raw input to same API, not test/release gate",
      "source":"CORD-v2 official validation only","validation_input_sha256":VALIDATION_SHA,
      "app_provenance":appmeta,"raw_provenance":rawmeta,"raw_projection_sha256":hashlib.sha256(a.raw_projection.read_bytes()).hexdigest(),
      "bootstrap":{"replicates":REPLICATES,"seed":SEED,"unit":"whole receipt/5 conditions"},
      "transform_sha_matches":len(expected),"eligible_receipts":n,"conditions":out,
      "status_mapping":"Raw upload_rejection/http_error/transform_error for eligible receipt counted empty (same primary API metric); categories separately retained."}
    with a.output.open("x") as f:json.dump(report,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps({"status":"complete","scope":"validation only","eligible":n,"matched_conditions":len(expected)}))

if __name__=="__main__":main()

