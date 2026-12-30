"""Score only a fully verified 24-group remote prefix using status-only outcomes."""
import argparse,json
from collections import Counter
from pathlib import Path
import numpy as np
from .checkpoint import ORDER,relpath,validate,published_prefix,git
from .verify_source import verify_source
from ..common import CONDITIONS
from ..summarize_confirmation import aggregate,STATUS
def score_rows(b,c):
    if set(b)!=set(c) or len(b)!=1500:raise ValueError("Not exact complete matched 1500 units per role")
    ordinals=sorted({i for i,_ in b})
    if len(ordinals)!=300:raise ValueError("Not exact 300 receipts")
    bm=[];cm=[];exc=Counter();errors={"baseline":{},"candidate":{}}
    for role,rows in (("baseline",b),("candidate",c)):
        errors[role]={k:dict(Counter(r["error_kind"] for r in rows.values() if r["condition"]==k and r["error_kind"])) for k in CONDITIONS}
    for i in ordinals:
        br=[b[i,k] for k in CONDITIONS];cr=[c[i,k] for k in CONDITIONS]
        if len({r["exclusion_reason"] for r in br})!=1:raise ValueError("Eligibility not receipt-wide")
        for x,y in zip(br,cr,strict=True):
            if x["image_sha256"]!=y["image_sha256"] or x["exclusion_reason"]!=y["exclusion_reason"]:raise ValueError("Paired hash/eligibility disagreement")
        if br[0]["exclusion_reason"]:
            exc[br[0]["exclusion_reason"]]+=1;continue
        bm.append([STATUS.index(r["status"]) for r in br]);cm.append([STATUS.index(r["status"]) for r in cr])
    result=aggregate(np.asarray(bm),np.asarray(cm))
    result["selection"]={"drawn":300,"cross_split":0,"within_sample":0,"retained":300}
    result["annotation_exclusions"]=dict(exc);result["errors"]=errors
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--source-archive",required=True);p.add_argument("--remote-commit",required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    verify_source(a.repo,a.source_archive,a.remote_commit)
    prefix=published_prefix(a.repo,a.remote_commit)
    if len(prefix)!=24:raise ValueError("Scoring forbidden before all24 remote groups")
    rows={"baseline":{},"candidate":{}}
    for role,group in ORDER:
        for r in validate(git(a.repo,"show",f"{a.remote_commit}:{relpath(role,group)}"),role,group):
            key=(r["sample_ordinal"],r["condition"])
            if key in rows[role]:raise ValueError("Duplicate published key")
            rows[role][key]=r
    out=score_rows(rows["baseline"],rows["candidate"])
    out["checkpoint_provenance"]={"remote_commit":a.remote_commit,"source_archive":a.source_archive,"groups":prefix}
    with a.output.open("x") as f:json.dump(out,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
