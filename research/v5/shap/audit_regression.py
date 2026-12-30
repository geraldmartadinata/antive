"""Paired exact historical V4 versus development V5, fixed open sets and offline FX."""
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

ROOT = Path(__file__).resolve().parents[3]
V4_SHA = "65cabdb553c9c162741453dcf3ae2f29c1e6fa25"
LABELS = ("purchase", "expense", "clarify")
SETS = {
    "old150": ("research/intent-examples.csv", "8cd2f7a48d880f0eb24d8d30a6eb1c1765887804965e5a86430037c845837a03", 150),
    "recovered466": ("research/v5/wip/archive/v4/training/development.csv", "3878e07b8118ebab69ded214bf361f8afa9bcc9cd333e11af8d44975a2b2e0d7", 466),
    "u3_120": ("research/v5/wip/archive/replay/experiments/u3/blind3/intent.jsonl", "c3e6992d8e32898cd258166bff6d8ff4d37f3145a2b699fb970475a6b841f4c5", 120),
    "new_dev150": ("research/v5/data/intent_corpus.csv", "dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878", 150),
}
# Same date and FX reference as original historical full HTTP regression.
DAY = date(2026,12,26)
FX = {
    "AS_OF":"2026-12-18",
    "SOURCE_URL":"https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261218.pdf",
    "SOURCE_SHA256":"bf6c0b6907250d33bc4776b4211d3204214acda4b11bd08e369aeaf9f2e07095",
    "PER_EUR":{"EUR":"1","IDR":"19717.36","USD":"1.0704","GBP":"0.83648","JPY":"172.87","CNY":"7.1757"},
}


def load_cases(root=ROOT):
    """Never accept arbitrary set paths or an unpinned corpus."""
    out = {}
    for key, (name, expected, n) in SETS.items():
        data = (root/name).read_bytes()
        if sha256(data).hexdigest()!=expected:
            raise ValueError(f"Open source {key} hash mismatch")
        if key=="u3_120":
            rows=[json.loads(line) for line in data.decode().splitlines() if line]
            rows=[dict(id=r["id"],text=r["text"],gold=r["intent"],family_id=r["contrast"]) for r in rows]
        else:
            rows=list(csv.DictReader(data.decode().splitlines()))
            if key=="old150":
                rows=[r for r in rows if r["split"]=="test"]
                family="scenario"
            elif key=="new_dev150":
                rows=[r for r in rows if r["split"]=="dev"]
                family="family_id"
                if (len({r[family] for r in rows})!=30 or Counter(r["label"] for r in rows)!=dict.fromkeys(LABELS,50)
                        or any(r["author_type"]!="synthetic_ai" for r in rows)):
                    raise ValueError("G1 development membership mismatch")
            else:
                family="group"
            rows=[dict(id=r["id"],text=r["text"],gold=r["label"],family_id=r[family]) for r in rows]
        if len(rows)!=n or len({r["id"] for r in rows})!=n or set(r["gold"] for r in rows)!=set(LABELS):
            raise ValueError(f"Open source {key} coverage mismatch")
        out[key]=rows
    return out


def observe(app,cases,expected_model,model_sha=None):
    from antive.ai import currency_fx,extract
    from fastapi.testclient import TestClient
    import re
    def denied(*args,**kwargs):
        raise OSError("Network disabled in regression replay")
    rows={}
    with (patch("socket.socket.connect", denied),patch("socket.socket.connect_ex",denied),
          patch("socket.create_connection",denied),patch("socket.getaddrinfo",denied),
          patch.multiple(currency_fx,reference_day=lambda:DAY,**FX),TestClient(app) as client):
        warm=client.post("/api/parse",json={"text":"Saya mau beli buku Rp25000, bayar tunai.","today":DAY.isoformat()})
        if warm.status_code!=200 or warm.json()["draft"]["model"]!=expected_model:
            raise ArithmeticError("Model warm-up failed")
        for name,group in cases.items():
            rows[name]=[]
            for r in group:
                trace={};calls=Counter()
                def wrap(k,f):
                    def call(text):
                        value=f(text);trace[k]=value;calls[k]+=1
                        return value
                    return call
                with (patch.object(extract,"predict_intent",wrap("predict",extract.predict_intent)),
                      patch.object(extract,"parse",wrap("extract",extract.parse))):
                    response=client.post("/api/parse",json={"text":r["text"],"today":DAY.isoformat()})
                if response.status_code!=200:
                    raise ArithmeticError(f"HTTP {response.status_code} at {name}/{r['id']}")
                out=response.json();draft=out["draft"];pred=trace.get("predict");parsed=trace.get("extract")
                if (out["intent"]!=draft["intent"] or draft["requires_confirmation"] is not True
                        or draft["transaction_written"] is not False or any(v!=1 for v in calls.values())):
                    raise ArithmeticError("Invalid draft or execution count")
                model_scored=pred is not None
                if model_scored:
                    if not pred["model_ready"] or parsed is None or draft["model"]!=expected_model:
                        raise ArithmeticError("Unexpected model fallback")
                elif draft["model"] is not None or not (draft["fx_status"]=="clarify" or draft["language"]=="en"):
                    raise ArithmeticError("Unexpected bypass")
                mapping={"raw":"raw_intent","threshold":"threshold_intent","v4_guard":"prior_intent",
                         "u1":"u1_intent","u2":"u2_intent","u3":"intent"}
                stages={k:pred[v] if pred else None for k,v in mapping.items()}
                stages.update(extract=parsed["intent"] if parsed else None,draft=draft["intent"],http=out["intent"])
                if any(v not in LABELS for v in stages.values() if v is not None):
                    raise ArithmeticError("Unknown label")
                sh=draft.get("shap");err=None;matches=None;additive=None
                if sh:
                    c,d=sh["contrast"],sh["decision"]
                    recompute=math.fsum([c["expected_margin"],c["remainder"],*(g["phi"] for g in c["top_groups"])])
                    errors=[c["additive_error"],abs(c["margin"]-c["reconstructed_margin"]),abs(c["margin"]-recompute)]
                    additive=all(math.isfinite(e) and 0<=e<=1e-10 for e in errors)
                    err=max(errors) if all(math.isfinite(e) for e in errors) else None
                    matches=d["final_intent"]==out["intent"]
                    if model_sha is not None and sh["model_sha256"]!=model_sha:
                        raise ArithmeticError("Wrong candidate SHAP hash")
                if not model_scored and sh is not None:
                    raise ArithmeticError("Bypass fabricated SHAP")
                reason=draft.get("reason")
                reason=reason if isinstance(reason,str) and re.fullmatch(r"[A-Za-z0-9_+:\-]{1,80}",reason) else None
                rows[name].append({k:r[k] for k in ("id","family_id","gold")} |
                    dict(stages=stages,fx_status=draft["fx_status"],language=draft["language"],reason=reason,
                         model_scored=model_scored,shap_present=sh is not None,shap_additive=additive,
                         shap_label_matches=matches,shap_error=err))
    return rows


def baseline_worker(path):
    def git(*args):
        return subprocess.check_output(["git","-C",str(path),*args],text=True).strip()
    if git("rev-parse","HEAD")!=V4_SHA or git("status","--porcelain","--untracked-files=no"):
        raise ValueError("V4 baseline must be clean exact original checkout")
    sys.path.insert(0,str(path))
    from app import app
    print(json.dumps(observe(app,json.load(sys.stdin),"V4"),allow_nan=False))


def summary(rows):
    from research.v5.src.eval_metrics import summarize
    result=summarize(rows,"http")
    model_rows=[r for r in rows if r["model_scored"]]
    exposed=[r for r in model_rows if r["shap_present"]]
    result["shap"]={"model_scored":len(model_rows),"present":len(exposed),
        "additive":sum(r["shap_additive"] is True for r in exposed),
        "matching":sum(r["shap_label_matches"] is True for r in exposed),
        "bypasses":len(rows)-len(model_rows),
        "max_error":max((r["shap_error"] for r in exposed if r["shap_error"] is not None),default=None)}
    result["false_expense_ids"]=[r["id"] for r in rows if r["gold"]!="expense" and r["stages"]["http"]=="expense"]
    return result


def evaluate(baseline,manifest,model_root):
    from research.v5.src import runtime
    from research.v5.src.eval_metrics import paired_delta
    cases=load_cases()
    model,_,model_sha=runtime.load_candidate(manifest,root=model_root)
    # Manifest checked before any replay, all set sources known hashes.
    child=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--_baseline-worker",str(baseline)],
                         input=json.dumps(cases),text=True,capture_output=True,check=True)
    old=json.loads(child.stdout)
    with runtime.evaluation_context(manifest,root=model_root) as app:
        new=observe(app,cases,"V5",model_sha)
    summaries={}
    for key in cases:
        a,b=summary(old[key]),summary(new[key])
        fe_pass=len(b["false_expense_ids"])<=len(a["false_expense_ids"])
        s=b["shap"]
        shap_pass=s["model_scored"]==s["present"]==s["additive"]==s["matching"]
        summaries[key]={"v4":a,"v5":b,"paired":paired_delta(old[key],new[key]),
                        "false_expense_no_increase":fe_pass,"shap_pass":shap_pass,
                        "new_false_expense_ids":sorted(set(b["false_expense_ids"])-set(a["false_expense_ids"])),
                        "fx_status_changed":sum(x["fx_status"]!=y["fx_status"] for x,y in zip(old[key],new[key],strict=True)),
                        "rows_v4":old[key],"rows_v5":new[key]}
    return {"scope":"open historical and development regression; not locked or independent",
            "baseline_commit":V4_SHA,"candidate_commit":subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),
            "manifest_sha256":sha256(manifest.read_bytes()).hexdigest(),"candidate_model_sha256":model_sha,
            "thresholds":model["thresholds"],"source_hashes":{k:v[1] for k,v in SETS.items()},
            "fx_replay":{"today":DAY.isoformat(),**FX},
            "set_reports":summaries,"all_sets_false_expense_no_increase":all(s["false_expense_no_increase"] for s in summaries.values()),
            "all_sets_shap_pass":all(s["shap_pass"] for s in summaries.values())}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path);p.add_argument("--manifest",type=Path)
    p.add_argument("--model-root",type=Path,default=ROOT);p.add_argument("--output",type=Path)
    p.add_argument("--_baseline-worker",type=Path,help=argparse.SUPPRESS)
    a=p.parse_args()
    if a._baseline_worker:
        baseline_worker(a._baseline_worker)
    else:
        if not (a.baseline and a.manifest and a.output) or a.output.exists():
            p.error("baseline, manifest, and absent output required")
        result=evaluate(a.baseline.resolve(),a.manifest.resolve(),a.model_root.resolve())
        a.output.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")
        print(json.dumps({k:{i:v[i] for i in ("false_expense_no_increase","shap_pass","new_false_expense_ids")}
                          for k,v in result["set_reports"].items()}))
        sys.exit(0 if result["all_sets_false_expense_no_increase"] and result["all_sets_shap_pass"] else 1)
