"""Offline full-refit planner for Antive V5, not archived-evidence replay.

Default/--plan validates pinned Git history and prints commands only. --refit
runs the actual development trainers/evaluators in a disposable output root.
It does not inspect a locked CSV, tune against open final regression, select a
new architecture, freeze, push, deploy, or install dependencies.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
GATE="710dc60a674f278e93ad538f01f9c7760bdea774"
CORPUS=ROOT/"research/v5/data/intent_corpus.csv"
CORPUS_SHA="dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878"
PROTOCOL=ROOT/"docs/ai/EVAL_PROTOCOL.md"
PROTOCOL_SHA="49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5"
PLAN_SHA="5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f"
V4="65cabdb553c9c162741453dcf3ae2f29c1e6fa25"
HTTP_SOURCE="e0d38bc75b430f060ad43e08ced926fff9f94c06"
IMPLEMENTATION="0712b39c5dfe8e4b4104c742d861620eca3209aa"
IMPLEMENTATION_FILES=(
    "research/v5/src/train.py","research/v5/src/ablation.py","research/v5/src/ablation_metrics.py",
    "research/v5/src/ablation_baseline_comparison.py","research/v5/src/calibration.py",
    "research/v5/src/calibration_checkpoint.py","research/v5/src/calibration_select_c.py",
    "research/v5/src/calibration_aggregate.py","research/v5/src/calibration_compare.py",
    "research/v5/src/eval_metrics.py","research/v5/src/final_fit.py","research/v5/src/calibration_final.py",
    "research/v5/shap/audit_fold.py","research/v5/shap/aggregate_folds.py","research/v5/shap/audit_regression.py",
    "research/v5/shap/audit_candidate.py","research/v5/shap/perturbation_v4.py",
    "research/v5/configs/training.json","research/v5/configs/requirements-ml.txt",
    "antive/ai/ml/antive_intent/signals.py","antive/ai/ml/antive_intent/v3/intent.py",
    "backend/requirements.txt","backend/requirements-ocr.txt",
)
C_GRID=[0.1,0.5,1,2,5,10]
BLOCKS=("character","word","sequence","context","event")
VARIANTS=("L2","L3",*(f"drop_{b}" for b in BLOCKS),*(f"only_{b}" for b in BLOCKS),"LC10","LC25","LC50")
SELECTIONS={
    "L1":{"file":"research/v5/configs/final_selection.json","commit":"9de9da3b695857c37e92727f00bbddf97556d178","C":2,"published_final":"research/v5/results/final","regression":"research/v5/shap/final_l1"},
    "L2":{"file":"research/v5/configs/final_selection_fallback_L2.json","commit":"33f70392b4e6d927b8332378149922916bda0f03","C":0.5,"published_final":"research/v5/results/final_fallback_L2","regression":"research/v5/shap/final_l2"},
}
ML={"numpy":"2.3.5","scipy":"1.17.0","scikit-learn":"1.8.0"}
HTTP_COMMON=("antive/ai/extract.py","antive/ai/drafts.py","antive/ai/currency_fx.py",
             "antive/ai/english_drafts.py","antive/ai/explain/contrast.py","antive/ai/web.py",
             "research/v5/src/runtime.py","research/v5/src/eval_metrics.py")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def git(*args,root=ROOT):
    return subprocess.check_output(["git","-C",str(root),*args])


def require_ancestor(commit):
    subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",commit,"HEAD"],check=True)


def frozen_bytes(commit,path):
    path=Path(path)
    return git("show",f"{commit}:{path.relative_to(ROOT).as_posix()}")


def validate_pins(choices):
    require_ancestor(GATE)
    for path,checksum in ((CORPUS,CORPUS_SHA),(PROTOCOL,PROTOCOL_SHA)):
        if digest(path)!=checksum or sha256(frozen_bytes(GATE,path)).hexdigest()!=checksum:
            raise ValueError(f"Frozen G1 input differs: {path}")
    git("cat-file","-e",f"{V4}^{{commit}}")
    require_ancestor(HTTP_SOURCE)
    require_ancestor(IMPLEMENTATION)
    for rel in IMPLEMENTATION_FILES:
        p=ROOT/rel
        if p.read_bytes()!=frozen_bytes(IMPLEMENTATION,p):
            raise ValueError(f"Refit implementation differs from pinned development source: {rel}")
    for path in HTTP_COMMON:
        p=ROOT/path
        if p.read_bytes()!=frozen_bytes(HTTP_SOURCE,p):
            raise ValueError(f"HTTP application/evaluator common code changed: {path}")
    train=json.loads((ROOT/"research/v5/configs/training.json").read_bytes())
    if (train["seed"]!=1216 or train["outer_folds"]!=5 or train["inner_folds"]!=3 or
        train["c_grid"]!=C_GRID or tuple(train["blocks_v4_order"])!=BLOCKS):
        raise ValueError("Frozen training protocol no longer matches refit plan")
    selected={}
    for system in choices:
        spec=SELECTIONS[system]
        require_ancestor(spec["commit"])
        path=ROOT/spec["file"]
        if path.read_bytes()!=frozen_bytes(spec["commit"],path):
            raise ValueError("Selection file differs from pinned predeclared decision")
        record=json.loads(path.read_bytes())
        if (record["system"]!=system or record["C"]!=spec["C"] or record["gate1_commit"]!=GATE or
            record["corpus_sha256"]!=CORPUS_SHA or record["protocol_sha256"]!=PROTOCOL_SHA):
            raise ValueError("Selection/model/G1 mismatch")
        if system=="L2" and (record["max_fallback_attempts"]!=1 or record["original_selection_commit"]!=SELECTIONS["L1"]["commit"]):
            raise ValueError("Expected exactly one predeclared fallback decision")
        selected[system]={"commit":spec["commit"],"file":spec["file"],"sha256":digest(path),"C":spec["C"]}
    return selected


def validate_environment():
    observed={name:metadata.version(name) for name in (*ML,"fastapi","httpx","pydantic","uvicorn")}
    if platform.python_version()!="3.12.16" or any(observed[name]!=version for name,version in ML.items()):
        raise ValueError(f"Use CPython 3.12.16 and pinned ML requirements; observed {platform.python_version()} {observed}")
    return {"python":platform.python_version(),"packages":observed,"machine":platform.machine()}


def command(module,*args):
    return [sys.executable,"-B","-m",module,*[str(a) for a in args]]


def make_plan(out,baseline,choices):
    # All write targets are below out; only the fixed repo corpus is accepted.
    gate=("--gate1-commit",GATE,"--corpus-sha256",CORPUS_SHA,"--protocol-sha256",PROTOCOL_SHA)
    base=out/"oof";ab=out/"ablation";fig=out/"figures";cal=out/"calibration";scaled=out/"scaled"
    http=out/"http_folds";plan=base/"fold_plan.json";steps=[]
    def add(name,module,*args,accept=(0,)):
        steps.append({"name":name,"kind":"command","argv":command(module,*args),"accept":list(accept)})
    for fold in range(1,6):
        add(f"primary_{fold}","research.v5.src.train","--input",CORPUS,*gate,"--output",base,"--systems","B0,B1,B2,L1","--outer-fold",fold,"--baseline-root",baseline)
    for fold in range(1,6):
        add(f"ablations_{fold}","research.v5.src.ablation","--input",CORPUS,*gate,"--execute","--systems",",".join(VARIANTS),
            "--outer-fold",fold,"--output",ab,"--reference-output",base,"--figure-dir",fig)
    add("ablation_summary","research.v5.src.ablation","--input",CORPUS,*gate,"--summarize","--output",ab,"--reference-output",base,"--figure-dir",fig)
    add("baseline_layers","research.v5.src.ablation_baseline_comparison","--input",CORPUS,*gate,"--oof",base,"--ablation",ab,"--figures",fig)
    for system in ("B2","L1","L2","L3"):
        raw=base if system in ("B2","L1") else ab
        for fold in range(1,6):
            add(f"calibrate_{system}_{fold}","research.v5.src.calibration_checkpoint","--source",raw/system/f"outer_{fold}",
                "--plan",plan,"--system",system,"--fold",fold,"--output-dir",cal,"--artifact-dir",scaled)
        add(f"select_c_{system}","research.v5.src.calibration_select_c","--raw-root",raw,"--system",system,"--plan",plan,"--output-dir",cal)
    add("calibration_aggregate","research.v5.src.calibration_aggregate","--plan",plan,"--a1-root",base,"--a2-root",ab,
        "--calibration-root",cal,"--output-dir",cal)
    add("calibration_compare","research.v5.src.calibration_compare","--plan",plan,"--a1-root",base,"--a2-root",ab,
        "--calibration-root",cal,"--output",cal/"paired_development.json")
    for system in ("B1","B2","L1","L2","L3"):
        raw=base if system in ("B1","B2","L1") else ab
        for fold in range(1,6):
            common=("--corpus",CORPUS,"--plan",plan,"--fold-dir",raw/system/f"outer_{fold}",
                    "--output",http/system/f"outer_{fold}.json","--system",system,"--outer-fold",fold)
            args=("--baseline-root",baseline) if system=="B1" else ("--calibration",cal/system/f"outer_{fold}.json","--scaled-dir",scaled/system/f"outer_{fold}")
            add(f"http_{system}_{fold}","research.v5.shap.audit_fold",*common,*args)
    add("http_aggregate","research.v5.shap.aggregate_folds","--fold-root",http,"--corpus",CORPUS,"--plan",plan,"--output",http/"pooled_http.json")
    steps.append({"name":"compare_development","kind":"compare_development"})
    for system in choices:
        s=SELECTIONS[system];raw=out/"final_raw"/system;final=out/"final"/system;candidate=final/"candidate"
        # A3 calibration_final intentionally rejects absolute selection-file paths.
        selection=("--selection-file",s["file"],"--selection-commit",s["commit"])
        for fold in range(1,6):
            add(f"final_{system}_{fold}","research.v5.src.final_fit","--input",CORPUS,*gate,*selection,"--system",system,"--C",s["C"],"--output",raw,"--fold",fold)
        add(f"final_{system}_assemble","research.v5.src.final_fit","--input",CORPUS,*gate,*selection,"--system",system,"--C",s["C"],"--output",raw,"--assemble")
        add(f"final_{system}_calibrate","research.v5.src.calibration_final","--raw",raw,*selection,"--output",final,"--candidate-dir",candidate)
        manifest=final/"development_manifest.json"
        steps.append({"name":f"local_manifest_{system}","kind":"development_manifest","system":system,"path":str(manifest)})
        # Exit 1 is a completed open safety-negative result, not a reason to suppress it.
        add(f"regression_{system}","research.v5.shap.audit_regression","--baseline",baseline,"--manifest",manifest,"--model-root",out,
            "--output",final/"open_regression.json",accept=(0,1))
        steps.append({"name":f"operational_audit_{system}","kind":"candidate_audit","system":system,"manifest":str(manifest),"output":str(final/"operational")})
        steps.append({"name":f"compare_final_{system}","kind":"compare_final","system":system})
    return steps


def atomic_json(path,value):
    raw=(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=raw:raise ValueError(f"Refuse replace existing unequal result {path}")
        return
    tmp=path.with_suffix(path.suffix+".tmp")
    with tmp.open("wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)


def read(path):return json.loads(Path(path).read_bytes())


def compare4(a,b,path=""):
    """Compare numeric report trees to four decimals, excluding caller-selected provenance/timing."""
    if isinstance(a,bool) or isinstance(b,bool):
        if a is not b:raise ValueError(f"Boolean mismatch {path}")
    elif isinstance(a,(int,float)) and isinstance(b,(int,float)):
        if round(a,4)!=round(b,4):raise ValueError(f"Metric mismatch {path}: {a} vs {b}")
    elif isinstance(a,dict) and isinstance(b,dict):
        if set(a)!=set(b):raise ValueError(f"Keys mismatch {path}")
        for key in sorted(a):compare4(a[key],b[key],f"{path}.{key}")
    elif isinstance(a,list) and isinstance(b,list):
        if len(a)!=len(b):raise ValueError(f"Length mismatch {path}")
        for i,(x,y) in enumerate(zip(a,b)):compare4(x,y,f"{path}[{i}]")
    elif a!=b:raise ValueError(f"Value mismatch {path}")


def compare_development(out):
    checked=[]
    if digest(out/"oof/fold_plan.json")!=PLAN_SHA:raise ValueError("Refit produced a different fold plan")
    def sections(new,old,keys):
        a,b=read(out/new),read(ROOT/old)
        for key in keys:compare4(a[key],b[key],f"{new}.{key}")
        checked.append(str(new))
    sections("ablation/raw_ablation_results.json","research/v5/results/ablation/raw_ablation_results.json",("systems","n","n_families","n_bootstrap","seed"))
    sections("ablation/baseline_layer_comparison.json","research/v5/results/ablation/baseline_layer_comparison.json",("systems","n","n_families","n_bootstrap","seed"))
    for s in ("B2","L1","L2","L3"):
        stem=f"calibration/aggregate_{s}.json"
        sections(stem,"research/v5/results/"+stem,("n","n_families","hard_pre_guard","calibration","risk_coverage_grid_descriptive"))
        stem=f"calibration/inner_grid_{s}.json"
        sections(stem,"research/v5/results/"+stem,("grid","recommended_refit_C"))
    sections("calibration/paired_development.json","research/v5/results/calibration/paired_development.json",("baseline_development","comparisons"))
    sections("http_folds/pooled_http.json","research/v5/shap/folds/pooled_http.json",("pooled_http","paired_vs_B1","development_order_by_false_expense_cost_f1"))
    return {"status":"PASS_4DP","compared":checked,"note":"Numeric/statistical trees only; source-commit strings, runtime timing and regenerating archive bytes are separate evidence."}


def development_manifest(out,system,path):
    candidate=out/"final"/system/"candidate"
    runtime=out/"research/v5/src/runtime.py"
    runtime.parent.mkdir(parents=True,exist_ok=True)
    original=ROOT/"research/v5/src/runtime.py"
    if runtime.exists() and runtime.read_bytes()!=original.read_bytes():raise ValueError("Existing copied runtime differs")
    if not runtime.exists():shutil.copyfile(original,runtime)
    model=candidate/"model_v5.json";background=candidate/"background_v5.json"
    paths=(model,background,runtime,candidate/"calibration_export.json")
    for p in paths:
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(out.resolve()):
            raise ValueError("Missing or unsafe local development candidate artifact")
    rel=lambda p:p.relative_to(out).as_posix()
    atomic_json(path,{"candidate_id":f"refit-{system}-development-only-not-frozen",
                      "model_path":rel(model),"background_path":rel(background),
                      "artifacts":[{"path":rel(p),"sha256":digest(p)} for p in paths],
                      "model_bytes":[rel(model),rel(background)],
                      "release_authorized":False})
    return {"manifest_sha256":digest(path),"status":"DEVELOPMENT_ONLY"}


def run_operational(out,step):
    from research.v5.shap import audit_candidate as audit
    path=Path(step["output"]);marker=path/"refit_complete.json"
    if marker.exists():
        m=read(marker)
        if m["manifest_sha256"]!=digest(step["manifest"]) or any(digest(path/name)!=h for name,h in m["files"].items()):
            raise ValueError("Operational checkpoint changed")
        return m
    if path.exists() and any(path.iterdir()):raise ValueError("Partial operational output; preserve and resume in new output root")
    report,deletions,pairs,bench=audit.run_audit(Path(step["manifest"]),root=out)
    path.mkdir(parents=True,exist_ok=True)
    atomic_json(path/"candidate_audit.json",report)
    for name,rows in (("candidate_deletion.csv",deletions),("candidate_pairs.csv",pairs),("candidate_benchmark.csv",bench)):
        audit.v4.write_csv(path/name,rows)
    files={name:digest(path/name) for name in ("candidate_audit.json","candidate_deletion.csv","candidate_pairs.csv","candidate_benchmark.csv")}
    marker_value={"status":"OPEN_OPERATIONAL_ONLY","manifest_sha256":digest(step["manifest"]),"files":files}
    atomic_json(marker,marker_value)
    return marker_value


def compare_final(out,system):
    spec=SELECTIONS[system];base=out/"final"/system
    new=read(base/"open_regression.json")
    # This is an evidentiary open result, not automatic release logic.
    if system=="L1" and new["all_sets_false_expense_no_increase"]:
        raise ValueError("L1 did not reproduce historical open safety-negative result")
    checked=[]
    prev=ROOT/spec["published_final"]/"final_export_report.json"
    if prev.is_file():
        a=read(base/"final_export_report.json");b=read(prev)
        for key in ("temperature","thresholds","dev_descriptive"):
            if key=="dev_descriptive":
                for sub in ("n","families","hard_pre_guard","probability_before","probability_after","paired_family_ci"):
                    compare4(a[key][sub],b[key][sub],f"final.{system}.{key}.{sub}")
            else:compare4(a[key],b[key],f"final.{system}.{key}")
        checked.append(str(prev.relative_to(ROOT)))
    prior=ROOT/spec["regression"]/"open_regression_summary.json"
    if prior.is_file():
        old=read(prior)
        for setname,z in old["set_reports"].items():
            current=new["set_reports"][setname]
            for key in ("false_expense_no_increase","shap_pass","new_false_expense_ids"):
                compare4(current[key],z[key],f"{system}.{setname}.{key}")
            # Summary-only published file omits row-level output; compare exact
            # confusion/count/rate fields that are present.
            for model in ("v4","v5"):
                for key,val in z[model].items():
                    if key in {"runtime","timing"}:continue
                    if key not in current[model]:raise ValueError(f"Missing regression metric {system}.{setname}.{model}.{key}")
                    compare4(current[model][key],val,f"{system}.{setname}.{model}.{key}")
        checked.append(str(prior.relative_to(ROOT)))
    prior=ROOT/spec["regression"]/"candidate_audit.json"
    if prior.is_file():
        a,b=read(base/"operational/candidate_audit.json"),read(prior)
        for key in ("deletion","stability","http_shap_parity"):
            compare4(a[key],b[key],f"{system}.{key}")
        checked.append(str(prior.relative_to(ROOT)))
    return {"status":"COMPARED_PUBLISHED_4DP" if checked else "NO_COMMITTED_REFERENCE_AVAILABLE",
            "checked":checked,"open_false_expense_no_increase":new["all_sets_false_expense_no_increase"],
            "open_shap_pass":new["all_sets_shap_pass"],"release_authorized":False,
            "note":"Latency and byte-level model hashes are recorded anew, not required to match. No additional fallback, threshold tuning, or locked evaluation occurred."}


def execute(steps,out,identity):
    out.mkdir(parents=True,exist_ok=True)
    atomic_json(out/"refit_plan.json",{"identity":identity,"steps":steps})
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1",
         "OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1",
         "HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","PIP_NO_INDEX":"1","GIT_TERMINAL_PROMPT":"0"}
    # In-process operational audit also inherits single-thread/offline preferences.
    for key in ("PYTHONDONTWRITEBYTECODE","OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","HF_HUB_OFFLINE","TRANSFORMERS_OFFLINE","PIP_NO_INDEX","GIT_TERMINAL_PROMPT"):
        os.environ[key]=env[key]
    logs=out/"logs";logs.mkdir(exist_ok=True)
    results=[]
    for i,step in enumerate(steps,1):
        name=step["name"];kind=step["kind"]
        if kind=="command":
            argv=step["argv"]
            # Regression evaluator requires a fresh output. A complete existing
            # result is accepted only against its saved SHA+manifest identity.
            if name.startswith("regression_"):
                output=Path(argv[argv.index("--output")+1]);manifest=Path(argv[argv.index("--manifest")+1])
                done=output.with_suffix(".refit_complete.json")
                if done.exists():
                    old=read(done)
                    if old["output_sha256"]!=digest(output) or old["manifest_sha256"]!=digest(manifest):
                        raise ValueError("Regression checkpoint mismatch")
                    results.append({"name":name,**old});continue
                if output.exists():raise ValueError("Partial regression output exists")
            attempt=1
            while (logs/f"{i:03d}_{name}.{attempt}.log").exists():attempt+=1
            log=logs/f"{i:03d}_{name}.{attempt}.log"
            with log.open("xb") as f:
                f.write(("COMMAND "+json.dumps(argv)+"\n").encode());f.flush()
                r=subprocess.run(argv,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
            if r.returncode not in step["accept"]:raise RuntimeError(f"{name} exited {r.returncode}; see {log}")
            info={"exit_code":r.returncode,"log":str(log.relative_to(out)),"log_sha256":digest(log)}
            if name.startswith("regression_"):
                report=read(output)
                result_ok=report["all_sets_false_expense_no_increase"] and report["all_sets_shap_pass"]
                if r.returncode!=(0 if result_ok else 1):
                    raise ValueError("Regression exit inconsistent with complete report")
                info.update(output_sha256=digest(output),manifest_sha256=digest(manifest),open_safety_pass=result_ok)
                atomic_json(done,info)
            results.append({"name":name,**info})
        elif kind=="compare_development":results.append({"name":name,**compare_development(out)})
        elif kind=="development_manifest":results.append({"name":name,**development_manifest(out,step["system"],Path(step["path"]))})
        elif kind=="candidate_audit":results.append({"name":name,**run_operational(out,step)})
        elif kind=="compare_final":results.append({"name":name,**compare_final(out,step["system"])})
        else:raise ValueError("Unknown step kind")
        print(f"{i}/{len(steps)} {name} complete",flush=True)
    result={"status":"REFIT_COMPLETE_NO_RELEASE","identity":identity,"steps":results,"release_authorized":False}
    # Run reports can contain new log attempt numbers; preserve each run's report.
    index=1
    while (out/f"refit_result_{index}.json").exists(): index+=1
    atomic_json(out/f"refit_result_{index}.json",result)


def selftest():
    out=Path("/tmp/proposed-refit");base=Path("/tmp/proposed-v4")
    steps=make_plan(out,base,("L1","L2"))
    names={a["name"] for a in steps}
    assert len(names)==len(steps)
    primary=[a for a in steps if a["name"].startswith("primary_")]
    ablations=[a for a in steps if a["name"].startswith("ablations_")]
    http=[a for a in steps if a["name"].startswith("http_") and a["name"]!="http_aggregate"]
    cal=[a for a in steps if a["name"].startswith("calibrate_")]
    assert len(primary)==5 and len(ablations)==5 and len(http)==25 and len(cal)==20
    assert len(VARIANTS)==15 and "LC100" not in VARIANTS
    for row in primary:
        argv=row["argv"];assert argv[argv.index("--systems")+1]=="B0,B1,B2,L1"
    for row in ablations:
        argv=row["argv"];assert argv[argv.index("--systems")+1].split(",")==list(VARIANTS)
    for name in ("L1","L2"):
        fit=[r for r in steps if r["name"].startswith(f"final_{name}_") and r["name"].split("_")[-1].isdigit()]
        assert len(fit)==5
        for r in fit:
            argv=r["argv"];assert argv[argv.index("--selection-commit")+1]==SELECTIONS[name]["commit"]
            assert argv[argv.index("--selection-file")+1]==SELECTIONS[name]["file"]
    assert not any("evaluate_locked" in " ".join(row.get("argv",[])) for row in steps)
    compare4({"x":[0.123456,1]},{"x":[0.123459,1]})
    try:compare4({"x":0.123456},{"x":0.123556})
    except ValueError:pass
    else:raise AssertionError("4dp mismatch not caught")
    print(json.dumps({"status":"PASS_PLAN_ONLY_NO_FIT","steps":len(steps),"primary":5,"ablation_folds":5,"variants":15,"calibration":20,"http_folds":25,"final_selections":list(SELECTIONS)}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--plan",action="store_true",help="Validate frozen pins and print exact command plan; no writes or fit")
    mode.add_argument("--refit",action="store_true",help="Run full development refit offline; never locked or release")
    mode.add_argument("--self-test",action="store_true",help="Check command plan structural contract; no model fitting")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--baseline-root",type=Path)
    parser.add_argument("--selection",choices=("both","L1","L2"),default="both")
    args=parser.parse_args()
    if args.self_test:selftest();return
    if args.output is None or args.baseline_root is None:parser.error("Provide --output and --baseline-root; --plan does not require prepared paths")
    out=args.output.resolve();baseline=args.baseline_root.resolve()
    if out.is_relative_to(ROOT) or baseline==ROOT or out==baseline or baseline.is_relative_to(out) or out.is_relative_to(baseline):
        raise ValueError("Output and baseline must be distinct isolated directories, output outside source checkout")
    choices=("L1","L2") if args.selection=="both" else (args.selection,)
    selected=validate_pins(choices)
    steps=make_plan(out,baseline,choices)
    identity={"gate":GATE,"corpus_sha256":CORPUS_SHA,"protocol_sha256":PROTOCOL_SHA,
              "plan_sha256":PLAN_SHA,"baseline_commit":V4,"http_historical_app_commit":HTTP_SOURCE,
              "refit_implementation_commit":IMPLEMENTATION,"implementation_sha256":{p:digest(ROOT/p) for p in IMPLEMENTATION_FILES},
              "source_commit":git("rev-parse","HEAD").decode().strip(),"selections":selected,"python":platform.python_version()}
    if not args.refit:
        print(json.dumps({"status":"PLAN_ONLY_NO_FIT","identity":identity,
                          "learned_outer_variants":17,"outer_folds":5,"inner_folds":3,"C_grid":C_GRID,"steps":steps},indent=2))
        return
    if git("status","--porcelain","--untracked-files=no").strip():raise ValueError("Refit source checkout must be clean")
    if git("rev-parse","HEAD",root=baseline).decode().strip()!=V4 or git("status","--porcelain","--untracked-files=no",root=baseline).strip():
        raise ValueError("Baseline worktree must be clean exact V4 commit")
    if out.exists() and any(out.iterdir()) and not (out/"refit_plan.json").is_file():
        raise ValueError("Output already contains unrelated files")
    identity["environment"]=validate_environment()
    execute(steps,out,identity)

if __name__=="__main__":main()
