"""Paired, offline actual /api/parse check for application-only V4 changes.
No new data, no refit, no locked/human validation. Fixtures loaded from pinned Git
objects, and only aggregate statistics are persisted.
"""
import argparse
from collections import Counter
import csv
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

BASE = "65cabdb553c9c162741453dcf3ae2f29c1e6fa25"
SOURCE = "6f01b7cc611e564c0064b6a7cf629c8bd0623781"
DAY = date(2026, 12, 26)  # same open replay date used in V5
LABELS = ("purchase", "expense", "clarify")
MODEL = "antive/ai/ml/antive_intent/model_v4.json"
BACKGROUND = "antive/ai/explain/background.json"
PINS = {MODEL: "e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032",
        BACKGROUND: "91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3"}
SETS = {
    "old150": ("research/intent-examples.csv", "8cd2f7a48d880f0eb24d8d30a6eb1c1765887804965e5a86430037c845837a03", 150),
    "recovered466": ("research/v5/wip/archive/v4/training/development.csv", "3878e07b8118ebab69ded214bf361f8afa9bcc9cd333e11af8d44975a2b2e0d7", 466),
    "u3_120": ("research/v5/wip/archive/replay/experiments/u3/blind3/intent.jsonl", "c3e6992d8e32898cd258166bff6d8ff4d37f3145a2b699fb970475a6b841f4c5", 120),
    "new_dev150": ("research/v5/data/intent_corpus.csv", "dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878", 150),
}

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])

def load_cases(root):
    out={}
    for key, (name, expected, n) in SETS.items():
        data=git(root,"show",f"{SOURCE}:{name}")
        if sha256(data).hexdigest()!=expected:
            raise ValueError(f"Fixture {key} hash mismatch")
        if key=="u3_120":
            rows=[json.loads(s) for s in data.decode().splitlines() if s]
            rows=[dict(id=r["id"],text=r["text"],gold=r["intent"],family_id=r["contrast"]) for r in rows]
        else:
            rows=list(csv.DictReader(data.decode().splitlines()))
            if key=="old150":
                rows=[r for r in rows if r["split"]=="test"]
                family="scenario"
            elif key=="new_dev150":
                rows=[r for r in rows if r["split"]=="dev"]
                family="family_id"
                if len({r[family] for r in rows})!=30 or Counter(r["label"] for r in rows)!=dict.fromkeys(LABELS,50):
                    raise ValueError("new-dev membership mismatch")
            else:
                family="group"
            rows=[dict(id=r["id"],text=r["text"],gold=r["label"],family_id=r[family]) for r in rows]
        if len(rows)!=n or len({r["id"] for r in rows})!=n or set(r["gold"] for r in rows)!=set(LABELS):
            raise ValueError(f"Fixture {key} shape mismatch")
        out[key]=rows
    return out

def check_model(root):
    for path,digest in PINS.items():
        if sha256((root/path).read_bytes()).hexdigest()!=digest:
            raise ValueError(f"Changed artifact: {path}")
    thresholds=json.loads((root/MODEL).read_bytes())["thresholds"]
    if thresholds!={"expense":.55,"purchase":.7}:
        raise ValueError("Changed thresholds")
    return thresholds

def worker(root):
    sys.path.insert(0,str(root))
    from antive.ai import currency_fx
    from antive.ai.explain import antive_shap
    from app import app
    from fastapi.testclient import TestClient
    check_model(root)
    if antive_shap.MODEL_HASH != PINS[MODEL]:
        raise ValueError("Unexpected model hash")
    def denied(*args,**kwargs):
        raise OSError("Network disabled for open replay")
    result={}
    with (patch("socket.socket.connect",denied),patch("socket.socket.connect_ex",denied),
          patch("socket.create_connection",denied),patch("socket.getaddrinfo",denied),
          patch.object(currency_fx,"reference_day",return_value=DAY),TestClient(app) as client):
        for name,group in json.load(sys.stdin).items():
            result[name]=[]
            for r in group:
                response=client.post("/api/parse",json={"text":r["text"],"today":DAY.isoformat()})
                response.raise_for_status()
                body=response.json()
                draft=body["draft"]
                intent=body["intent"]
                if intent not in LABELS or draft["intent"]!=intent or draft["requires_confirmation"] is not True or draft["transaction_written"] is not False:
                    raise ValueError("Unsafe draft")
                scored=draft["model"]=="V4"
                sh=draft["shap"]
                additive=False
                matches=False
                if sh:
                    c=sh["contrast"]
                    margin=math.fsum([c["expected_margin"],c["remainder"],*(g["phi"] for g in c["top_groups"])])
                    additive=(abs(margin-c["margin"])<=1e-10 and c["additive_error"]<=1e-10)
                    matches=sh["decision"]["final_intent"]==intent
                if not scored and (sh is not None or draft["model"] is not None):
                    raise ValueError("Unexpected model bypass")
                result[name].append({"gold":r["gold"],"family_id":r["family_id"],"intent":intent,
                                     "model_scored":scored,"shap":sh is not None,"additive":additive,
                                     "matching":matches,"fx_status":draft["fx_status"],"language":draft["language"]})
    print(json.dumps(result,allow_nan=False))

def summary(rows):
    mat=[[sum(r["gold"]==x and r["intent"]==y for r in rows) for y in LABELS] for x in LABELS]
    n=len(rows)
    correct=sum(mat[i][i] for i in range(3))
    f1s=[]
    recalls={}
    for i,label in enumerate(LABELS):
        support=sum(mat[i])
        predicted=sum(row[i] for row in mat)
        recalls[label]=mat[i][i]/support
        f1s.append(2*mat[i][i]/(support+predicted))
    n_nonexpense=sum(mat[0])+sum(mat[2])
    return {"n":n,"correct":correct,"accuracy":correct/n,"macro_f1":sum(f1s)/3,
            "recall":recalls,"false_expense":mat[0][1]+mat[2][1],"gold_nonexpense":n_nonexpense,
            "confusion":mat,"shap":{k:sum(r[k] for r in rows) for k in ("model_scored","shap","additive","matching")}}

def evaluate(repo, baseline, fixes):
    if git(baseline,"rev-parse","HEAD").decode().strip()!=BASE:
        raise ValueError("Baseline is not original production")
    for path in (baseline,fixes):
        if git(path,"status","--porcelain","--untracked-files=no"):
            raise ValueError("Dirty tracked checkout")
        check_model(path)
    cases=load_cases(repo)
    out={}
    for name,root in (("before",baseline),("after",fixes)):
        child=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--worker",str(root)],
                             input=json.dumps(cases),capture_output=True,text=True,check=True)
        out[name]=json.loads(child.stdout)
    results={}
    for key in cases:
        old,new=out["before"][key],out["after"][key]
        before,after=summary(old),summary(new)
        changes=Counter()
        for a,b in zip(old,new,strict=True):
            if a["gold"]!=b["gold"] or a["family_id"]!=b["family_id"]:
                raise ValueError("Mismatched paired fixture")
            if a["intent"]==b["intent"]:
                changes["same_label"]+=1
            elif a["intent"]!=a["gold"] and b["intent"]==b["gold"]:
                changes["better"]+=1
            elif a["intent"]==a["gold"] and b["intent"]!=b["gold"]:
                changes["worse"]+=1
            else:
                changes["different_both_wrong"]+=1
            if a["fx_status"]!=b["fx_status"]:
                changes["fx_status_changed"]+=1
        results[key]={"before":before,"after":after,
                      "paired_counts":{k:changes[k] for k in ("same_label","better","worse","different_both_wrong","fx_status_changed")},
                      "false_expense_no_increase":after["false_expense"]<=before["false_expense"],
                      "shap_pass":len(set(after["shap"].values()))==1}
    return {"scope":"open historical/development regression only; no human split or locked set",
            "baseline_commit":BASE,"fixes_commit":git(fixes,"rev-parse","HEAD").decode().strip(),
            "fixture_source_commit":SOURCE,"fixture_hashes":{k:v[1] for k,v in SETS.items()},
            "evaluation_day":DAY.isoformat(),"fx_reference":"original 2026-12-18 snapshot on both systems",
            "artifact_sha256":PINS,"thresholds":check_model(fixes),"labels":LABELS,
            "set_reports":results,"all_gates_pass":all(x["false_expense_no_increase"] and x["shap_pass"] for x in results.values())}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path);p.add_argument("--baseline",type=Path);p.add_argument("--fixes",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--worker",type=Path,help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.worker:
        worker(a.worker.resolve())
    else:
        if not all((a.repo,a.baseline,a.fixes,a.output)) or a.output.exists():
            p.error("repo, baseline, fixes and absent output required")
        result=evaluate(a.repo.resolve(),a.baseline.resolve(),a.fixes.resolve())
        a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        print(json.dumps(result["set_reports"]))
        sys.exit(0 if result["all_gates_pass"] else 1)
