"""Separate app patch checks on pinned open synthetic/legacy data, never human_val."""
import json
import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

BASE_COMMIT="c359c31559994da42b400b2b0e9afc6de024addc"


def observe(root):
    sys.path.insert(0,str(root))
    from research.evaluate_v4fix import check_model, LABELS, DAY
    from antive.ai import currency_fx
    from app import app
    from fastapi.testclient import TestClient
    check_model(root)
    def denied(*args,**kwargs):
        raise OSError("No network in open replay")
    cases=json.load(sys.stdin)
    out={}
    with (patch("socket.socket.connect",denied),patch("socket.socket.connect_ex",denied),
          patch("socket.create_connection",denied),patch("socket.getaddrinfo",denied),
          patch.object(currency_fx,"reference_day",return_value=DAY),TestClient(app) as client):
        for name,group in cases.items():
            out[name]=[]
            for r in group:
                response=client.post("/api/parse",json={"text":r["text"],"today":DAY.isoformat()})
                response.raise_for_status()
                j=response.json();d=j["draft"]
                assert j["intent"]==d["intent"] and d["intent"] in LABELS
                assert d["requires_confirmation"] is True and d["transaction_written"] is False
                if d["model"]=="V4":
                    assert d["shap"] is not None and d["shap"]["decision"]["final_intent"]==d["intent"]
                    assert d["shap"]["contrast"]["additive_error"]<=1e-10
                out[name].append({"gold":r["gold"],"intent":d["intent"],"item":d["item"],
                                  "price":d["price"],"model_scored":d["model"]=="V4",
                                  "reason":d["reason"]})
    print(json.dumps(out,allow_nan=False))


def summarize(rows,labels):
    mat=[[sum(r["gold"]==x and r["intent"]==y for r in rows) for y in labels] for x in labels]
    n=len(rows);correct=sum(mat[i][i] for i in range(3))
    f1=sum(2*mat[i][i]/(sum(mat[i])+sum(row[i] for row in mat)) for i in range(3))/3
    return {"n":n,"correct":correct,"accuracy":correct/n,"macro_f1":f1,"false_expense":mat[0][1]+mat[2][1],
            "nonexpense":sum(mat[0])+sum(mat[2]),"shap_scored":sum(r["model_scored"] for r in rows)}


def evaluate(base,fixed):
    sys.path.insert(0,str(base))
    from research.evaluate_v4fix import load_cases, LABELS, SETS, SOURCE
    assert subprocess.check_output(["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==BASE_COMMIT
    cases=load_cases(base)
    results=[]
    for root in (base,fixed):
        c=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--worker",str(root)],
                         input=json.dumps(cases),capture_output=True,text=True,check=True)
        results.append(json.loads(c.stdout))
    reports={}
    for key in cases:
        old,new=results[0][key],results[1][key]
        before,after=summarize(old,LABELS),summarize(new,LABELS)
        changes=Counter()
        reasons=Counter()
        for a,b in zip(old,new,strict=True):
            assert a["gold"]==b["gold"]
            changes["label_changed"]+=a["intent"]!=b["intent"]
            changes["better"]+=a["intent"]!=a["gold"] and b["intent"]==b["gold"]
            changes["worse"]+=a["intent"]==a["gold"] and b["intent"]!=b["gold"]
            changes["item_changed"]+=a["item"]!=b["item"]
            changes["price_changed"]+=a["price"]!=b["price"]
            if a["intent"]!=b["intent"] or a["item"]!=b["item"] or a["price"]!=b["price"]:
                reasons[b["reason"]]+=1
        reports[key]={"before":before,"after":after,"counts":dict(changes),"changed_reasons":dict(reasons),
                      "no_false_expense_increase":after["false_expense"]<=before["false_expense"]}
    return {"base_commit":BASE_COMMIT,"fixture_source_commit":SOURCE,
            "source_hashes":{k:v[1] for k,v in SETS.items()},"sets":reports,
            "scope":"open development and historical sets only; no human_val, no locked set, no model fitting. Slot changes only counts because annotation incomplete."}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base",type=Path);p.add_argument("--fixed",type=Path);p.add_argument("--output",type=Path)
    p.add_argument("--worker",type=Path,help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.worker:
        observe(a.worker.resolve())
    else:
        assert a.base and a.fixed and a.output and not a.output.exists()
        r=evaluate(a.base.resolve(),a.fixed.resolve())
        a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
        print(json.dumps(r))
        sys.exit(0 if all(x["no_false_expense_increase"] for x in r["sets"].values()) else 1)
