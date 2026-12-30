"""Evaluate a frozen portable candidate on registered OPEN development fixtures only."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import random
from statistics import mean
from time import perf_counter_ns
from unittest.mock import patch

from fastapi.testclient import TestClient

from antive.ai import extract
from antive.ai.explain import antive_shap as e
from antive.ai.explain.contrast import FAMILIES
from research.v5.src import runtime
from . import perturbation_v4 as v4

MAX_MODEL_BYTES = 10_000_000
MAX_PREDICTOR_P95_MS = 50.0
DAY = "2026-12-30"


def candidate_info(manifest_path=None, *, root=None):
    """Use the same strict loader as the actual candidate context."""
    root = runtime.ROOT if root is None else Path(root).resolve()
    manifest_path = root/runtime.MANIFEST if manifest_path is None else Path(manifest_path)
    model, background, model_sha = runtime.load_candidate(manifest_path,root=root)
    manifest_bytes=manifest_path.read_bytes()
    manifest=runtime._load_json(manifest_bytes)
    files=[]
    for name in manifest["model_bytes"]:
        data=runtime._artifact(root,name)
        digest=hashlib.sha256(data).hexdigest()
        if digest!=next(row["sha256"] for row in manifest["artifacts"] if row["path"]==name):
            raise ValueError("Candidate model file changed during audit.")
        files.append({"path":name,"bytes":len(data),"sha256":digest})
    return {"candidate_id":manifest["candidate_id"],
            "manifest_sha256":hashlib.sha256(manifest_bytes).hexdigest(),
            "model_sha256":model_sha,"background_rows":background["n"],
            "model_files":files,"total_model_bytes":sum(row["bytes"] for row in files),
            "size_gate_pass":sum(row["bytes"] for row in files)<MAX_MODEL_BYTES,
            "feature_count":sum(len(block["vocab"]) for block in model["blocks"])}


def candidate_pair(text):
    probabilities=e.core.scores(text,e.model())
    return tuple(sorted(runtime.TIE_ORDER,key=lambda l:-probabilities[runtime.LABELS.index(l)])[:2])


def fixed_margin(text,target,foil):
    classes=e.class_explanations(text,limit=1)
    a,b=classes[target],classes[foil]
    value=a["logit"]-b["logit"]
    groups={name:math.fsum(a["by_block"][key]-b["by_block"][key] for key in keys)
            for name,keys in FAMILIES.items()}
    raw=runtime._raw_label(e.core.scores(text,e.model()))
    if not math.isfinite(value) or any(not math.isfinite(x) for x in groups.values()):
        raise ArithmeticError("Nonfinite candidate margin.")
    return value,groups,raw


class HttpAudit:
    def __init__(self,client,model_sha):
        self.client,self.model_sha=client,model_sha
        self.n=0
        self.max_error=0.0
        self.last_http_ms=None

    def parse(self,text):
        started=perf_counter_ns()
        response=self.client.post("/api/parse",json={"text":text,"today":DAY})
        self.last_http_ms=(perf_counter_ns()-started)/1e6
        response.raise_for_status()
        out=response.json();draft=out["draft"]
        if (draft["model"]!="V5" or draft["requires_confirmation"] is not True
                or draft["transaction_written"] is not False or out["intent"]!=draft["intent"]):
            raise ArithmeticError("Expected candidate draft invariant failed; no fallback accepted.")
        sh=draft["shap"]
        if not sh or sh["model_sha256"]!=self.model_sha:
            raise ArithmeticError("Missing or mismatched candidate SHAP.")
        c,d=sh["contrast"],sh["decision"]
        target,foil=candidate_pair(text)
        if (d["final_intent"]!=out["intent"] or d["raw_argmax"]!=target
                or c["target"]!=target or c["foil"]!=foil):
            raise ArithmeticError("SHAP panel disagrees with candidate HTTP decision.")
        rebuilt=math.fsum([c["expected_margin"],c["remainder"],*(g["phi"] for g in c["top_groups"])])
        errors=[abs(rebuilt-c["margin"]),abs(c["reconstructed_margin"]-c["margin"]),c["additive_error"]]
        if any(not math.isfinite(error) or error<0 for error in errors):
            raise ArithmeticError("Nonfinite or invalid candidate SHAP error.")
        error=max(errors)
        if error>e.TOL:
            raise ArithmeticError("Non-additive candidate SHAP.")
        self.n+=1
        self.max_error=max(self.max_error,error)
        return draft


def deletion_audit(text):
    target,foil=candidate_pair(text)
    value,_,_=fixed_margin(text,target,foil)
    ti,fi=runtime.LABELS.index(target),runtime.LABELS.index(foil)
    original=e.vector(text);index,_=e.constants()
    tokens=text.split()
    if len(tokens)<2:
        raise ValueError("Deletion requires at least two tokens.")
    edits=[" ".join(tokens[:i]+tokens[i+1:]) for i in range(len(tokens))]
    rankings=[]
    for changed in edits:
        remaining=e.vector(changed)
        lost=original.keys()-remaining.keys()
        rankings.append(math.fsum((index[k][1][ti]-index[k][1][fi])*(original[k]-index[k][0])
                                  for k in sorted(lost)))
    # Rank exclusively by original attribution before reading edited margins.
    top=max(range(len(tokens)),key=lambda i:(rankings[i],-i))
    drops=[value-fixed_margin(changed,target,foil)[0] for changed in edits]
    control=mean(d for i,d in enumerate(drops) if i!=top)
    return {"base":text,"target":target,"foil":foil,"n_tokens":len(tokens),
            "deleted_token":tokens[top],"linked_original_phi":rankings[top],
            "max_phi_deletion_drop":drops[top],"uniform_other_deletion_mean_drop":control,
            "paired_drop_difference":drops[top]-control}


def pair_audit(http,kind,text,altered):
    target,foil=candidate_pair(text)
    va,ga,ra=fixed_margin(text,target,foil);vb,gb,rb=fixed_margin(altered,target,foil)
    old=http.parse(text)["intent"];new=http.parse(altered)["intent"]
    return {"kind":kind,"base":text,"altered":altered,"target":target,"foil":foil,
            "raw_base":ra,"raw_altered":rb,"draft_base":old,"draft_altered":new,
            "raw_label_change":int(ra!=rb),"draft_label_change":int(old!=new),
            "base_margin":va,"altered_margin":vb,"abs_margin_delta":abs(va-vb),
            "group_phi_l1":math.fsum(abs(ga[g]-gb[g]) for g in ga)}


def nearest_rank(values,q):
    if not values or not 0<q<=1:
        raise ValueError("Nonempty samples and quantile in (0,1] required.")
    return sorted(values)[math.ceil(q*len(values))-1]


def timing_summary(values,*,seed=1216,B=1000):
    rnd=random.Random(seed)
    boot=[nearest_rank(rnd.choices(values,k=len(values)),.95) for _ in range(B)]
    return {"n":len(values),"p50_ms":nearest_rank(values,.5),
            "p95_ms":nearest_rank(values,.95),"max_ms":max(values),
            "p95_bootstrap_ci95_ms":[nearest_rank(boot,.025),nearest_rank(boot,.975)],
            "bootstrap_resamples":B,"bootstrap_seed":seed}


def benchmark(http,base_texts,*,warmup=10,repeats=5):
    if not base_texts or warmup<1 or repeats<1:
        raise ValueError("Benchmark requires warmup and samples.")
    original=extract.predict_intent
    predictor_times=[];rows=[]
    def timed_predict(text):
        start=perf_counter_ns()
        result=original(text)
        predictor_times.append((perf_counter_ns()-start)/1e6)
        return result
    with patch.object(extract,"predict_intent",timed_predict):
        for i in range(warmup):
            before=len(predictor_times)
            http.parse(base_texts[i%len(base_texts)])
            if len(predictor_times)!=before+1:
                raise ArithmeticError("Candidate warmup did not exercise predictor exactly once.")
        predictor_times.clear()
        for repeat in range(repeats):
            for i,text in enumerate(base_texts):
                before=len(predictor_times)
                http.parse(text)
                elapsed=http.last_http_ms
                if len(predictor_times)!=before+1:
                    raise ArithmeticError("Candidate benchmark did not exercise predictor exactly once.")
                rows.append({"case":i+1,"repeat":repeat+1,"predictor_ms":predictor_times[-1],"local_http_ms":elapsed})
    summary={"warmup_excluded":warmup,"repeats":repeats,
             "predictor":timing_summary(predictor_times),
             "local_http":timing_summary([row["local_http_ms"] for row in rows]),
             "python":platform.python_version(),"architecture":platform.machine(),
             "platform":platform.system(),"timer":"perf_counter_ns; sequential CPU elapsed"}
    summary["predictor_p95_gate_pass"]=summary["predictor"]["p95_ms"]<MAX_PREDICTOR_P95_MS
    return summary,rows


def run_audit(manifest_path=None,*,root=None):
    info=candidate_info(manifest_path,root=root)
    base_texts=[];deletions=[];pairs=[]
    # Actual context validates all input hashes again before any model use.
    with runtime.evaluation_context(manifest_path,root=root) as app, TestClient(app) as client:
        http=HttpAudit(client,info["model_sha256"])
        for base,neg,earlier,later in v4.TEMPLATES:
            for item,other,price,altprice in v4.PRODUCTS:
                s=base.format(item=item,price=price);base_texts.append(s)
                deletions.append(deletion_audit(s))
                for kind,t,u in (
                    ("item",s,base.format(item=other,price=price)),
                    ("amount",s,base.format(item=item,price=altprice)),
                    ("negation",s,neg.format(item=item,price=price)),
                    ("time",earlier.format(item=item,price=price),later.format(item=item,price=price)),
                ):
                    pairs.append(pair_audit(http,kind,t,u))
        if len(deletions)!=50 or len(pairs)!=200 or len(set(base_texts))!=50:
            raise ArithmeticError("Preregistered development sample count changed.")
        timing,benchmark_rows=benchmark(http,base_texts)
        if http.n!=660: # 400 paired inputs + 10 warmup + 250 timed inputs
            raise ArithmeticError("Unexpected actual HTTP audit count.")
        parity={"n":http.n,"n_matching":http.n,"max_additive_error":http.max_error}
    stability={}
    for kind in ("item","amount","negation","time"):
        rows=[r for r in pairs if r["kind"]==kind]
        if len(rows)!=50 or len({(r["base"],r["altered"]) for r in rows})!=50:
            raise ArithmeticError("Preregistered pair count/uniqueness changed.")
        stability[kind]={"n":50,"abs_margin_delta":v4.descriptive([r["abs_margin_delta"] for r in rows]),
                         "group_phi_l1":v4.descriptive([r["group_phi_l1"] for r in rows]),
                         "raw_label_changes":v4.proportion(sum(r["raw_label_change"] for r in rows),50),
                         "draft_label_changes":v4.proportion(sum(r["draft_label_change"] for r in rows),50)}
    report={"scope":"open synthetic development examples, not locked/generalization",
            "candidate":info,"template_source_sha256":hashlib.sha256(Path(v4.__file__).read_bytes()).hexdigest(),
            "audit_source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "deletion":{"n":50,"top_drop":v4.descriptive([r["max_phi_deletion_drop"] for r in deletions]),
                        "random_other_drop":v4.descriptive([r["uniform_other_deletion_mean_drop"] for r in deletions]),
                        "paired_difference":v4.descriptive([r["paired_drop_difference"] for r in deletions]),
                        "top_outperformed_random":v4.proportion(sum(r["paired_drop_difference"]>0 for r in deletions),50)},
            "stability":stability,"http_shap_parity":parity,"benchmark":timing,
            "release_decision":"Operational checks only; independent locked evaluation still required."}
    return report,deletions,pairs,benchmark_rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    out=args.output_dir
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("Output directory must be absent or empty; no existing result overwritten.")
    try:
        report,deletions,pairs,benchmark_rows=run_audit(args.manifest)
    except (ArithmeticError,ValueError,OSError) as err:
        parser.error(str(err))
    # No output artifacts until all inputs and checks pass.
    out.mkdir(parents=True,exist_ok=True)
    (out/"candidate_audit.json").write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
    v4.write_csv(out/"candidate_deletion.csv",deletions)
    v4.write_csv(out/"candidate_pairs.csv",pairs)
    v4.write_csv(out/"candidate_benchmark.csv",benchmark_rows)
    print(json.dumps({"candidate":report["candidate"],"http_shap_parity":report["http_shap_parity"],
                      "benchmark":report["benchmark"]},indent=2))


if __name__=="__main__":
    main()
