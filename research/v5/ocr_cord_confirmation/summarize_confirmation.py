"""Paired aggregate-only confirmation report. No OCR, no data files."""
import argparse,json,math
from pathlib import Path
from collections import Counter
import numpy as np
from .common import CONDITIONS
from .dataset import file_sha,BASELINE
from .evaluate import FATAL_ERRORS
STATUS=("correct","empty","wrong")
def wilson(k,n):
    if not n:return [None,None]
    z=1.959963984540054;p=k/n;den=1+z*z/n;mid=(p+z*z/(2*n))/den;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,mid-h),min(1,mid+h)]
def ci(values):return np.quantile(values,[.025,.975],method="linear").tolist()
def aggregate(b,c):
    n=b.shape[0]
    if not n or b.shape!=c.shape or b.shape[1]!=5:raise ValueError("Invalid paired eligible masks")
    draws=np.random.default_rng(20261231).integers(0,n,size=(5000,n))
    report={}
    for idx,name in enumerate((*CONDITIONS,"pooled")):
        x=b if name=="pooled" else b[:,idx:idx+1];y=c if name=="pooled" else c[:,idx:idx+1]
        den=x.size; stats={}
        for role,v in (("baseline",x),("candidate",y)):
            stats[role]={}
            for j,s in enumerate(STATUS):
                hits=(v==j);k=int(hits.sum())
                stats[role][s]={"count":k,"rate":k/den,"ci95":ci(hits.mean(axis=1)[draws].mean(axis=1)) if name=="pooled" else wilson(k,den)}
        stats["paired_transition"]={s:{t:int(((x==i)&(y==j)).sum()) for j,t in enumerate(STATUS)} for i,s in enumerate(STATUS)}
        for j,s in ((0,"correct"),(2,"wrong")):
            d=(y==j).mean(axis=1)-(x==j).mean(axis=1)
            stats[s+"_delta"]={"estimate":float(d.mean()),"ci95":ci(d[draws].mean(axis=1))}
        report[name]=stats
    pooled=report["pooled"];filled=sum(pooled["candidate"][s]["count"] for s in ("correct","wrong"))
    precision=pooled["candidate"]["correct"]["count"]/filled if filled else None
    gates={"pooled_correct_delta_lower_gt_0":pooled["correct_delta"]["ci95"][0]>0,
           "original_correct_increase":report["original"]["candidate"]["correct"]["count"]>report["original"]["baseline"]["correct"]["count"],
           "pooled_wrong_delta_upper_le_002":pooled["wrong_delta"]["ci95"][1]<=.02,
           "candidate_filled_precision_ge_090":precision is not None and precision>=.90}
    return {"eligible_receipts":n,"conditions":report,"candidate_filled_precision":precision,"numeric_gates":gates,"numeric_pass":all(gates.values()),"release_gate":"requires independent same-commit synthetic/test evidence and owner approval; original official gate unchanged"}
def load(root,role):
    d=root/role
    receipt=json.loads((d/"COMPLETE.json").read_text());prov=json.loads((d/"provenance.json").read_text())
    if file_sha(d/"rows.jsonl")!=receipt["rows_sha256"] or file_sha(d/"started.jsonl")!=receipt["starts_sha256"]:raise ValueError("Journal hash mismatch")
    rows={};start={}
    for item in (d/"rows.jsonl").read_text().splitlines():
        row=json.loads(item);key=(row["ordinal"],row["condition"])
        if key in rows:raise ValueError("Duplicate result")
        rows[key]=row
    for item in (d/"started.jsonl").read_text().splitlines():
        row=json.loads(item);key=(row["ordinal"],row["condition"])
        if key in start:raise ValueError("Duplicate attempt")
        start[key]=row["image_sha256"]
    if prov["role"]!=role or start!={k:r["image_sha256"] for k,r in rows.items()} or len(rows)!=receipt["outcomes"] or len(rows)!=prov["selection"]["retained"]*5:raise ValueError("Incomplete/inconsistent evidence")
    ordinals={i for i,_ in rows}
    if set(rows)!={(i,k) for i in ordinals for k in CONDITIONS}:raise ValueError("Invalid five-condition identities")
    exclusions=Counter();errors=Counter()
    for i in ordinals:
        group=[rows[i,k] for k in CONDITIONS]
        if len({r["source_sha256"] for r in group})!=1 or len({r["gold"] for r in group})!=1 or len({r["exclusion_reason"] for r in group})!=1:raise ValueError("Receipt identity/eligibility drift")
        if group[0]["exclusion_reason"]:exclusions[group[0]["exclusion_reason"]]+=1
        for r in group:
            gold,pred,reason,err=r["gold"],r["pred"],r["exclusion_reason"],r["error_kind"]
            if err in FATAL_ERRORS or (err and pred is not None):raise ValueError("Fatal or inconsistent error")
            if (gold is None)!=(reason is not None):raise ValueError("Invalid gold eligibility")
            if any(v is not None and (type(v) is not int or not 0<=v<=10**12) for v in (gold,pred)):raise ValueError("Invalid numeric amount")
            status="excluded" if reason else "empty" if pred is None else "correct" if pred==gold else "wrong"
            if status!=r["status"]:raise ValueError("Stored outcome disagrees with exact rule")
            if err:errors[err]+=1
    if dict(exclusions)!=receipt["exclusions"] or dict(errors)!=receipt["errors"]:raise ValueError("Completion counter mismatch")
    return rows,receipt,prov
def main():
    p=argparse.ArgumentParser();p.add_argument("--private-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--authorization",type=Path,required=True);a=p.parse_args()
    b,br,bp=load(a.private_root,"baseline");c,cr,cp=load(a.private_root,"candidate")
    auth=json.loads(a.authorization.read_text())
    if auth.get("decision")!="OWNER_APPROVED_R3_ONE_SHOT" or auth.get("baseline_commit")!=BASELINE or bp["environment"]!=cp["environment"]:raise ValueError("Authorization/runtime mismatch")
    for role,prov in (("baseline",bp),("candidate",cp)):
        if prov["authorization_sha256"]!=file_sha(a.authorization) or prov["protocol_commit"]!=auth["protocol_commit"] or prov["protocol_sha256"]!=auth["protocol_sha256"] or prov["runtime"]["commit"]!=auth[role+"_commit"] or prov["runtime"]["ocr_sha256"]!=auth[role+"_ocr_sha256"]:raise ValueError("Runtime or authorization identity mismatch")
    for key in ("selection","selection_sha256","protocol_commit","protocol_sha256","sample_order_sha256","conditions"):
        if bp[key]!=cp[key]:raise ValueError("Protocol pairing mismatch")
    if set(b)!=set(c):raise ValueError("Missing paired unit")
    ordinals=sorted({i for i,_ in b});bmat=[];cmat=[]
    for i in ordinals:
        rr=[b[i,k] for k in CONDITIONS];ss=[c[i,k] for k in CONDITIONS]
        for x,y in zip(rr,ss,strict=True):
            for k in ("source_sha256","image_sha256","gold","exclusion_reason"):
                if x[k]!=y[k]:raise ValueError("Paired receipt mismatch")
        if len({r["exclusion_reason"] for r in rr})!=1 or len({r["gold"] for r in rr})!=1:raise ValueError("Eligibility changes across conditions")
        if rr[0]["exclusion_reason"]:continue
        bmat.append([STATUS.index(r["status"]) for r in rr]);cmat.append([STATUS.index(r["status"]) for r in ss])
    result=aggregate(np.asarray(bmat),np.asarray(cmat))
    result["selection"]=bp["selection"];result["annotation_exclusions"]=br["exclusions"]
    result["errors"]={role:{k:dict(Counter(r["error_kind"] for r in rows.values() if r["condition"]==k and r["error_kind"])) for k in CONDITIONS} for role,rows in (("baseline",b),("candidate",c))}
    result["provenance"]={role:{"runtime":p["runtime"],"journal_sha256":r["rows_sha256"],"protocol_commit":p["protocol_commit"],"protocol_sha256":p["protocol_sha256"],"environment":p["environment"]} for role,r,p in (("baseline",br,bp),("candidate",cr,cp))}
    with a.output.open("x") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
