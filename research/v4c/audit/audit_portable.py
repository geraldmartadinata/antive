"""Aggregate-only audit portable model/checkpoint privacy and manifest structure.

Read only six model/background/manifest triples and safe plan metadata. Never
opens predictions.csv, training source text, validation files, or model caches.
Run on exact fit artifact paths under research/v4c/results/E1 or E2.
"""
import argparse,json,hashlib,pathlib,re,math,collections
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--experiment-dir",type=pathlib.Path,required=True)
root=parser.parse_args().experiment_dir.resolve()
plan=json.loads((root/"plan.json").read_bytes())
fit_n_by=[4656,4655,4653,4656,4653]
held_n_by=[140,141,143,140,143]
held_label_counts=[{"clarify":47,"expense":45,"purchase":48},{"clarify":47,"expense":47,"purchase":47},{"clarify":48,"expense":49,"purchase":46},{"clarify":48,"expense":45,"purchase":47},{"clarify":48,"expense":48,"purchase":47}]
patterns={
"email":r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b",
"phone":r"(?<!\d)(?:\+?62[\s._-]*8|08)(?:[\s._-]*\d){8,12}(?!\d)",
"labeled_identifier":r"(?i)\b(?:nim|nik|npwp|no(?:mor)?[ ._-]*(?:rekening|hp|telepon|telp)|ktp|paspor)[\s:#=_-]*\d{5,}",
"credential":r"(?i)(?:sk-[a-z0-9_-]{16,}|gh[pousr]_[a-z0-9]{20,}|AKIA[A-Z0-9]{16}|(?:api[_ -]?key|password|secret|token)\s*[:=]\s*[^\s]{8,})",
"address":r"(?i)\b(?:jalan|jl\.?|gang|komplek|perumahan)\s+[\w .-]{2,50}\s+(?:no\.?|nomor|blok|rt\b|rw\b)\s*\d+",
"card":r"(?<!\d)(?:\d[ -]?){15,18}(?!\d)",
"unlabeled_10digit":r"(?<!\d)\d{10}(?!\d)",
"auth_url":r"(?i)https?://[^/\s]+:[^/\s]+@"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def numeric(x):return type(x) in (int,float) and math.isfinite(x)
def manifest_strings(v):
    if isinstance(v,dict):
        for k,x in v.items():
            yield k
            yield from manifest_strings(x)
    elif isinstance(v,list):
        for x in v:yield from manifest_strings(x)
    elif isinstance(v,str) and not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}",v):yield v
reports={}
for n in range(1,7):
    p=root/("candidate" if n==6 else f"folds/fold-{n}")
    mfile=p/"model_v4c.json";bfile=p/"background_v4c.json";afile=p/"manifest.json"
    model=json.loads(mfile.read_bytes());bg=json.loads(bfile.read_bytes());manifest=json.loads(afile.read_bytes())
    features=[block["vocab"] for block in model["blocks"]]
    vocab=[s for d in features for s in d]
    metadata=list(manifest_strings(manifest))+list(manifest_strings({k:v for k,v in model.items() if k!="blocks"}))+list(manifest_strings({k:v for k,v in bg.items() if k!="means"}))
    vscan={k:sum(bool(re.search(pat,s)) for s in vocab) for k,pat in patterns.items()}
    mscan={k:sum(bool(re.search(pat,s)) for s in metadata) for k,pat in patterns.items()}
    fit_n=4796 if n==6 else fit_n_by[n-1];held_n=0 if n==6 else held_n_by[n-1];held_labels={} if n==6 else held_label_counts[n-1]
    artifacts={f.name:{"bytes":f.stat().st_size,"sha256":sha(f)} for f in (mfile,bfile)}
    expected_labels={k:plan["labels"][k]-held_labels.get(k,0) for k in plan["labels"]}
    checks={
    "only_expected_model_fields":set(model)=={"schema","intercept","blocks","labels","thresholds"},
    "only_expected_bg_fields":set(bg)=={"model_sha256","fit_sha256","n","means"},
    "only_vocab_blocks":len(features)==5 and all(set(block)=={"vocab"} for block in model["blocks"]),
    "finite_values_and_positive_idf":all(numeric(z) for z in model["intercept"]) and all(len(value)==4 and all(numeric(x) for x in value) and value[0]>0 for d in features for value in d.values()),
    "means_shape_finite":len(bg["means"])==5 and all(len(x)==len(d) and all(numeric(z) for z in x) for x,d in zip(bg["means"],features,strict=True)),
    "model_schema":model["schema"]=="antive-id-v4.0" and model["labels"]==["clarify","expense","purchase"] and len(model["intercept"])==3,
    "thresholds_unchanged":model["thresholds"]=={"expense":.55,"purchase":.7},
    "feature_counts":manifest["features_per_block"]==list(map(len,features)),
    "hashes_bytes_exact":all(manifest["artifacts"][k]==v for k,v in artifacts.items()),
    "background_link":bg["model_sha256"]==artifacts[mfile.name]["sha256"] and bg["fit_sha256"]==manifest["fit_sha256"] and bg["n"]==fit_n,
    "fit_held_shape":manifest["fit_n"]==fit_n and manifest["held_n"]==held_n and manifest["held_labels"]==held_labels and manifest["fit_labels"]==expected_labels,
    "fit_held_groups_partition":manifest["fit_family_count"]+manifest["held_family_count"]==plan["family_count"],
    "plan_protocol_runtime":manifest["plan_sha256"]==plan["plan_sha256"] and manifest["protocol"]==plan["protocol"] and manifest["runtime"]==plan["runtime"],
    "portable_parity_reported":manifest["portable_parity_n"]==(fit_n if n==6 else held_n) and manifest["portable_max_probability_delta"]<1e-10,
    "model_bg_size":manifest["model_background_bytes"]==manifest["model_bytes"]==sum(x["bytes"] for x in artifacts.values())<10_000_000,
    "convergence_under_limit":all(0<x<500 for x in manifest["iterations"]),
    "vocab_privacy_patterns_zero":not any(vscan.values()),
    "metadata_privacy_patterns_zero":not any(mscan.values()),
    "experiment_fold_id":manifest["experiment"]==plan["experiment"] and manifest["fold"]==(None if n==6 else n),
    "manifest_artifact_allowlist":set(manifest["artifacts"])==({"model_v4c.json","background_v4c.json"} if n==6 else {"model_v4c.json","background_v4c.json","predictions.csv"}),
    "manifest_model_path_local":manifest["model_path"]==str(mfile.relative_to(root.parents[3])) and manifest["background_path"]==str(bfile.relative_to(root.parents[3]))
    }
    reports["final" if n==6 else f"fold-{n}"]={"checks":checks,"features_per_block":list(map(len,features)),"vocab_entries":len(vocab),"vocab_max_key_length":max(map(len,vocab)),"privacy_vocab_matches":vscan,"privacy_metadata_matches":mscan,"model_background_bytes":manifest["model_bytes"],"artifacts":artifacts,"manifest_sha256":sha(afile),"held_n":held_n,"fit_n":fit_n,"portable_parity_n":manifest["portable_parity_n"],"portable_max_delta_reported":manifest["portable_max_probability_delta"],"fit_sha256":manifest["fit_sha256"],"excluded_prediction_artifact":manifest["artifacts"].get("predictions.csv")}
out={"reports":reports,"total_checks":sum(len(x["checks"]) for x in reports.values()),"all_pass":all(all(x["checks"].values()) for x in reports.values()),"vocab_entries_scanned":sum(x["vocab_entries"] for x in reports.values()),"scope":"Model vocabulary, numeric arrays, manifest, background only; no predictions.csv read, no human data or evaluation."}
print(json.dumps(out,sort_keys=True));assert out["all_pass"]
