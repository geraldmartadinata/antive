"""One-shot confirmation. Never access original test outcomes or gold."""
from __future__ import annotations
import argparse,json,os,fcntl
from pathlib import Path
from collections import Counter
from .common import CONDITIONS,gold_total,transform
from .dataset import MANIFEST,ROOT,digest,file_sha,checked_file,sample_order,freeze_check,BASELINE
from .evaluate import environment,runtime_identity,make_client,call,smoke,append,FATAL_ERRORS

def source_rows(files, wanted=None, gold=False):
    import pyarrow.parquet as pq
    ordinal=0
    for path in files:
        p=pq.ParquetFile(path)
        for batch in p.iter_batches(batch_size=1,columns=["image","ground_truth"] if gold else ["image"]):
            if wanted is None or ordinal in wanted:
                raw=batch.column(0)[0].as_py()["bytes"]
                if not isinstance(raw,bytes): raise ValueError("Bad encoded image bytes")
                yield ordinal,raw,batch.column(1)[0].as_py() if gold else None
            ordinal+=1
    if ordinal!=(800 if len(files)==4 else 100): raise ValueError("Unexpected official split rows")

def read_plan(a):
    paths=[]
    for split in ("validation","test"):
        path=getattr(a,split);checked_file(path,MANIFEST["splits"][split][0]);paths.append(path)
    excluded_hashes=set()
    for path in paths:
        for _,raw,_ in source_rows([path]): excluded_hashes.add(digest(raw))
    train=[]
    for m in MANIFEST["splits"]["train"]:
        path=a.data_dir/m["filename"];checked_file(path,m);train.append(path)
    order=sample_order()
    sampled={i:digest(raw) for i,raw,_ in source_rows(train,set(order))}
    if len(sampled)!=300: raise ValueError("Sample incomplete")
    keep={};seen=set();counts=Counter()
    for i in order:
        h=sampled[i]
        if h in excluded_hashes:counts["cross_split"]+=1
        elif h in seen:counts["within_sample"]+=1
        else:keep[i]=h;seen.add(h);counts["retained"]+=1
    return train,keep,{"drawn":len(order),"cross_split":counts["cross_split"],"within_sample":counts["within_sample"],"retained":counts["retained"]}
def save_once(path,obj):
    with path.open("x",encoding="utf8") as f:
        json.dump(obj,f,indent=2,allow_nan=False);f.write("\n");f.flush();os.fsync(f.fileno())
def verify_namespace():
    interfaces={line.split(":",1)[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]}
    routes=Path("/proc/net/route").read_text().splitlines()
    if interfaces!={"lo"} or not (not routes or (len(routes)==1 and routes[0].split()[0]=="Iface")):
        raise ValueError("Network namespace is not isolated")
    if any(line.split()[-1]!="lo" for line in Path("/proc/net/ipv6_route").read_text().splitlines()):
        raise ValueError("Unexpected IPv6 route")
    for fd in Path("/proc/self/fd").iterdir():
        try: link=os.readlink(fd)
        except FileNotFoundError: continue  # proc listing's descriptor closes before iteration
        if link.startswith("socket:"):raise ValueError("Inherited socket descriptor")
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("protocol-commit","protocol-sha","runtime-commit"):p.add_argument("--"+key,required=True)
    for key in ("runtime-root","private-root","data-dir","validation","test","authorization"):p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--role",choices=["baseline","candidate"],required=True)
    a=p.parse_args();freeze_check(a.protocol_commit,a.protocol_sha)
    if os.environ.get("ORT_DISABLE_TELEMETRY")!="1":raise ValueError("Offline launch optout missing")
    verify_namespace()
    # OS-side assertions independently repeated in launcher; no auth from repo file.
    auth=json.loads(a.authorization.read_text())
    if auth.get("decision")!="OWNER_APPROVED_R3_ONE_SHOT" or auth.get("protocol_commit")!=a.protocol_commit or auth.get("protocol_sha256")!=a.protocol_sha or auth.get("baseline_commit")!=BASELINE or auth.get("candidate_commit")==BASELINE:
        raise ValueError("No exact reviewed runtime authorization")
    if auth.get(a.role+"_commit")!=a.runtime_commit:raise ValueError("Wrong frozen runtime")
    identity=runtime_identity(a.runtime_root.resolve(),a.role,a.runtime_commit)
    if identity["ocr_sha256"]!=auth.get(a.role+"_ocr_sha256"):raise ValueError("Frozen OCR SHA mismatch")
    private=a.private_root.resolve()
    if private.is_relative_to(ROOT) or private.is_relative_to(a.runtime_root.resolve()):raise ValueError("Private output inside repository")
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (private/"study.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        target=private/a.role
        if target.exists(): raise ValueError("Role attempted before; no reruns")
        if a.role=="candidate" and not (private/"baseline"/"COMPLETE.json").is_file():raise ValueError("Baseline not complete; stop")
        target.mkdir(mode=0o700)
        save_once(target/"STARTED.json",{"role":a.role,"protocol_commit":a.protocol_commit,"protocol_sha256":a.protocol_sha,"runtime":identity,"authorization_sha256":file_sha(a.authorization)})
        env=environment()
        train,keep,counts=read_plan(a)
        save_once(target/"provenance.json",{"role":a.role,"environment":env,"runtime":identity,"selection":counts,"selection_sha256":digest(json.dumps(sorted(keep.items()),separators=(",",":")).encode()),"authorization_sha256":file_sha(a.authorization),"protocol_commit":a.protocol_commit,"protocol_sha256":a.protocol_sha,"sample_order_sha256":MANIFEST["sample_order_sha256"],"conditions":list(CONDITIONS)})
        client=make_client(a.runtime_root.resolve());smoke(client)
        n=0;exclusions=Counter();errors=Counter()
        # Official ordinal ascending (selection/order only determines duplicate priority).
        for i,raw,annotation in source_rows(train,set(keep),gold=True):
            source_sha=digest(raw)
            if source_sha!=keep[i]:raise ValueError("Selected source changed")
            gold,reason=gold_total(annotation)
            if reason:exclusions[reason]+=1
            for condition in CONDITIONS:
                image_sha=None;err=None;pred=None;code=None
                try:image,mime=transform(raw,condition,i);image_sha=digest(image)
                except Exception:err="transform_error"
                row={"ordinal":i,"source_sha256":source_sha,"condition":condition,"image_sha256":image_sha,"gold":gold,"exclusion_reason":reason}
                append(target/"started.jsonl",{k:row[k] for k in ("ordinal","condition","image_sha256")})
                if err is None:pred,err,code=call(client,image,mime)
                status="excluded" if reason else "empty" if pred is None else "correct" if pred==gold else "wrong"
                append(target/"rows.jsonl",{**row,"status":status,"pred":pred,"error_kind":err,"http_status":code})
                n+=1
                if err:errors[err]+=1
                if err in FATAL_ERRORS:raise RuntimeError("Fatal runtime contract error; stopped, no rerun")
            if n%50==0:print(json.dumps({"role":a.role,"completed_outcomes":n}),flush=True)
        if n!=5*len(keep):raise ValueError("Incomplete outcomes")
        save_once(target/"COMPLETE.json",{"outcomes":n,"exclusions":dict(exclusions),"errors":dict(errors),"rows_sha256":file_sha(target/"rows.jsonl"),"starts_sha256":file_sha(target/"started.jsonl")})
        print(json.dumps({"role":a.role,"status":"complete","outcomes":n}),flush=True)
if __name__=="__main__":main()
