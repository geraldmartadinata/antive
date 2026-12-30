"""V4c offline frozen-system evaluator; output is aggregate-only.

The normal CLI orchestrates isolated Python workers executing real ASGI requests.
Only Claude/owner runs the final locked file. Development human_val is A5-only.
"""
from __future__ import annotations
import argparse
from contextlib import ExitStack, contextmanager, nullcontext
import csv
from collections import Counter
from itertools import combinations
from datetime import date
from hashlib import sha256
from importlib.metadata import version
from importlib.util import spec_from_file_location,module_from_spec
import json
from io import StringIO
from math import isfinite
import os
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns
import unicodedata
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.v5.src.eval_metrics import LABELS, REPLICATES, paired_delta, summarize, wilson
from research.v5.shap.audit_regression import SETS as LEGACY_SETS, load_cases as load_legacy, FX as FIXED_FX
MODEL_LABELS = ("clarify","expense","purchase")

V4_SHA = "65cabdb553c9c162741453dcf3ae2f29c1e6fa25"
DAY = date(2026, 12, 30)
ENDPOINT = "/api/parse"
STAGES = ("raw", "threshold", "v4_guard", "u1", "u2", "u3", "extract", "http")
SLOT_NAMES = ("item", "price", "payment_method", "months")
REQUIRED = {"id", "text", "label"}
OPTIONAL = {"slice", *SLOT_NAMES, "family_id", "split", "label_original", "label_note"}
SYSTEMS = ("v4", "v4fix", "v4c")
V4_MODEL = "antive/ai/ml/antive_intent/model_v4.json"
V4_BACKGROUND = "antive/ai/explain/background.json"
V4_HASHES = {V4_MODEL:"e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032",
             V4_BACKGROUND:"91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3"}
PROTOCOL = "docs/ai/V4C_PROTOCOL.md"
HUMAN_VAL = "research/v4c/data/human_val.csv"
MANIFEST = "research/v4c/configs/frozen_candidate.json"
WARMUP = "Saya mau membeli buku Rp25000, bayar tunai."


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def number(value, field):
    if value == "":
        return None
    if not re.fullmatch(r"[1-9][0-9]{0,11}", value):
        raise ValueError(f"{field} must be a blank or positive base-10 integer")
    return int(value)


def parse_cases(raw):
    """Parse the exact captured bytes, not a subsequent read of a mutable file."""
    with StringIO(raw.decode("utf-8-sig"), newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not REQUIRED <= set(fields) <= REQUIRED | OPTIONAL:
            raise ValueError("CSV header must include id,text,label and only known optional columns")
        cases = []
        ids = set()
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("CSV row has wrong field count")
            case_id = row["id"].strip()
            if not case_id or case_id in ids or len(case_id) > 128:
                raise ValueError("CSV IDs must be unique, nonempty and at most 128 characters")
            ids.add(case_id)
            if row["label"] not in LABELS or not row["text"].strip() or len(row["text"]) > 500:
                raise ValueError("Invalid label or text length")
            if "slice" in row and (not row["slice"].strip() or len(row["slice"]) > 80):
                raise ValueError("Slice must be 1–80 characters")
            method = row.get("payment_method","").strip()
            if method not in ("", "cash", "installment"):
                raise ValueError("payment_method must be cash, installment or blank")
            family = (row.get("family_id") or "").strip()
            if len(family) > 128:
                raise ValueError("family_id too long")
            cases.append({"id": case_id, "text": row["text"], "label": row["label"],
                          "slice": row.get("slice","unspecified").strip(), "family_id": family or None,
                          "split":row.get("split","").strip(),
                          "slots": {"item": row.get("item","").strip() or None, "price": number(row.get("price","").strip(), "price"),
                                    "payment_method": method or None, "months": number(row.get("months","").strip(), "months")}})
    if not cases or (any(x["family_id"] for x in cases) and not all(x["family_id"] for x in cases)):
        raise ValueError("CSV empty, or family_id missing on some rows")
    return cases


def read_snapshot(path):
    raw = path.read_bytes()
    return sha256(raw).hexdigest(), parse_cases(raw)


def read_cases(path):
    return read_snapshot(path)[1]


@contextmanager
def detached_checkout(source, sha):
    """Run an exact tracked commit; untracked working-directory files cannot enter."""
    git(source, "cat-file", "-e", sha+"^{commit}")
    with tempfile.TemporaryDirectory(prefix="antive-eval-") as tmp:
        checkout = Path(tmp)/"checkout"
        git(source,"worktree","add","--detach",str(checkout),sha)
        try:
            if git(checkout,"rev-parse","HEAD") != sha or git(checkout,"status","--porcelain"):
                raise ValueError("Detached evaluation checkout is not exact and clean")
            yield checkout
        finally:
            git(source,"worktree","remove",str(checkout))


def artifact_path(root, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError("Artifact path must be relative")
    candidate = root / relative
    resolved = candidate.resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file() or any(
            part.is_symlink() for part in [candidate, *candidate.parents] if part != root and part.is_relative_to(root)):
        raise ValueError("Artifact must be a regular file inside the frozen checkout")
    if ".." in Path(relative).parts:
        raise ValueError("Artifact traversal not allowed")
    return resolved


def checked_manifest(root, manifest=MANIFEST):
    """Fail closed before the input is opened when V4c is absent or modified."""
    manifest_path = artifact_path(root, manifest)
    if not manifest_path.is_file():
        raise ValueError(f"Frozen V4c not available: missing manifest")
    value = json.loads(manifest_path.read_bytes())
    if (not isinstance(value, dict) or not isinstance(value.get("candidate_id"), str)
            or not value["candidate_id"].strip() or not isinstance(value.get("artifacts"), list)
            or not isinstance(value.get("model_bytes"), list)):
        raise ValueError("Invalid frozen V5 manifest")
    # The public branch may contain untracked development artifacts; they cannot be used as frozen V5.
    if subprocess.run(["git", "-C", str(root), "diff", "--quiet", "HEAD", "--"]).returncode != 0:
        raise ValueError("Frozen V4c requires clean tracked files")
    git(root, "ls-files", "--error-unmatch", "--", manifest)
    files = {}
    resolved_seen = set()
    for entry in value["artifacts"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("sha256"), str) or not re.fullmatch("[0-9a-f]{64}", entry["sha256"]):
            raise ValueError("Invalid artifact digest")
        relative = entry.get("path")
        path = artifact_path(root, relative)
        if path in resolved_seen or relative in files:
            raise ValueError("Duplicate artifact")
        resolved_seen.add(path)
        git(root, "ls-files", "--error-unmatch", "--", relative)
        if digest(path) != entry["sha256"]:
            raise ValueError("Frozen V4c artifact hash mismatch")
        files[relative] = {"sha256": entry["sha256"], "bytes": path.stat().st_size}
    model_files = value["model_bytes"]
    if (not model_files or any(not isinstance(p, str) for p in model_files)
            or len(set(model_files)) != len(model_files) or not set(model_files) <= set(files)):
        raise ValueError("model_bytes must be a nonempty, unique subset of verified artifacts")
    references = [value.get("model_path"), value.get("background_path")]
    if any(not isinstance(p, str) for p in references) or len(set(references)) != 2 or not set(references) <= set(model_files):
        raise ValueError("model_path and background_path must be distinct verified model_bytes paths")
    if not {"research/v4c/runtime.py","antive/ai/ml/antive_intent/signals.py",
            "antive/ai/ml/antive_intent/__init__.py","antive/ai/explain/antive_shap.py"} <= set(files):
        raise ValueError("V4c runtime, portable inference, signals and SHAP source must be hashed")
    return {"candidate_id": value["candidate_id"], "manifest_sha256": digest(manifest_path), "manifest_path":manifest,
            "artifacts": files, "model_path": references[0], "background_path": references[1],
            "model_bytes": sum(files[p]["bytes"] for p in model_files)}


def normalize_slot(value, slot):
    if value is None or value == "":
        return None
    if slot == "item" and isinstance(value, str):
        return " ".join(unicodedata.normalize("NFKC", value).casefold().split()) or None
    return value


def evaluate_slots(expected, draft):
    installment = draft.get("installment") or {}
    actual = {"item": draft.get("item"), "price": draft.get("price"),
              "payment_method": draft.get("payment_method"), "months": installment.get("months")}
    result = {}
    for slot in SLOT_NAMES:
        target = normalize_slot(expected[slot], slot)
        got = normalize_slot(actual[slot], slot)
        # bool is a subclass of int: never accept true as numeric gold 1.
        same_type = not isinstance(got, bool) and (slot not in ("price", "months") or got is None or type(got) is int)
        state = "unannotated" if target is None else ("correct" if same_type and got == target else ("missing" if got is None else "wrong_fill"))
        result[slot] = {"gold_present": target is not None, "state": state}
    return result


def evidence(case, trace, payload, system):
    draft = payload["draft"]
    if (payload["intent"] not in LABELS or draft["intent"] != payload["intent"]
            or draft["requires_confirmation"] is not True or draft["transaction_written"] is not False):
        raise ValueError("HTTP prediction violates non-writing draft contract")
    model, extracted = trace.get("predict"), trace.get("extract")
    if bool(model) != bool(extracted) and model:
        raise ValueError("Model trace missing extraction stage")
    if model and (model.get("model_ready") is not True):
        raise ValueError("Model unavailable, evaluation would measure fallback")
    if model is None:
        if not (draft.get("fx_status") == "clarify" or draft.get("language") == "en"):
            raise ValueError("Unexpected predictor bypass")
        if draft.get("model") is not None:
            raise ValueError("Bypass returned unexpected model attribution")
    else:
        if draft.get("model") != "V4":
            raise ValueError(f"{system} evaluator saw other model")
        if not isinstance(extracted, dict):
            raise ValueError("Missing extraction trace")
    mapping = (("raw", "raw_intent"), ("threshold", "threshold_intent"), ("v4_guard", "prior_intent"),
               ("u1", "u1_intent"), ("u2", "u2_intent"), ("u3", "intent"))
    stages = {dst: model.get(src) if model else None for dst, src in mapping}
    stages["extract"] = extracted["intent"] if extracted else None
    stages["http"] = payload["intent"]
    if any(v not in LABELS for v in stages.values() if v is not None) or (model and any(stages[x] is None for x in STAGES)):
        raise ValueError("Invalid or incomplete model stage trace")
    gold = case["label"]
    wrong_at = None
    if stages["http"] != gold:
        wrong_at = "model_bypassed" if not model else "raw"
        previous = None
        for k, label in stages.items():
            if previous == gold and label != gold:
                wrong_at = k
            previous = label
    shap = draft.get("shap")
    shap_checked = False
    shap_final = None
    if shap is not None:
        contrast = shap.get("contrast", {})
        decision = shap.get("decision", {})
        error = contrast.get("additive_error")
        margin = contrast.get("margin")
        reconstructed = contrast.get("reconstructed_margin")
        shap_checked = (isinstance(error, (int,float)) and isfinite(error) and 0 <= error <= 1e-10
                        and isinstance(margin,(int,float)) and isinstance(reconstructed,(int,float))
                        and isfinite(margin) and isfinite(reconstructed) and abs(margin-reconstructed) <= 1e-10)
        from math import fsum
        try:
            group_sum = fsum([contrast["expected_margin"],contrast["remainder"],
                              *(x["phi"] for x in contrast["top_groups"])])
            shap_checked = shap_checked and abs(margin-group_sum)<=1e-10
        except (KeyError,TypeError,ValueError,OverflowError):
            shap_checked=False
        shap_final = decision.get("final_intent")
    def safe_code(value):
        return value if isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_+:\-]{1,80}", value) else None
    rules = {key: safe_code(model.get(key) if model else None)
             for key in ("v4_gate", "u1_policy", "u2_policy", "u3_policy")}
    rules.update(extract=safe_code(extracted.get("intent_reason") if extracted else None),
                 http=safe_code(draft.get("reason")))
    return {"id": case["id"], "gold": gold, "slice": case["slice"], "family_id": case["family_id"],
            "stages": stages, "error_stage": wrong_at, "rule_codes": rules,
            "slots": evaluate_slots(case["slots"], draft),
            "intent_source": safe_code(draft.get("intent_source")), "fx_status": safe_code(draft.get("fx_status")),
            "fx_reason": safe_code(draft.get("fx_reason")),
            "fx_reference": bool(draft.get("fx_quote")),
            "model_scored": model is not None, "shap_present": shap is not None,
            "shap_additivity_ok": shap_checked, "shap_label_matches": shap_final == payload["intent"]}


def p95(values):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered)-1, max(0, (95*len(ordered)+99)//100-1))]


def timings(values):
    return {"n": len(values), "p50_ms": median(values) if values else None, "p95_ms": p95(values)}


def worker(root, system, manifest=MANIFEST, day=DAY, mode="native", want_probs=False, thresholds=None):
    """Prevent ordinary Python socket egress during imports and ASGI inference."""
    def denied(*args, **kwargs):
        raise OSError("Network is disabled in offline evaluator")
    with patch("socket.socket.connect", denied), patch("socket.socket.connect_ex", denied), \
         patch("socket.create_connection", denied), patch("socket.getaddrinfo", denied):
        return run_worker(root, system, manifest, day, mode, want_probs, thresholds)


def run_worker(root, system, manifest, day, mode, want_probs, thresholds):
    # Import actual code from the designated checkout, not from the evaluator repository.
    sys.path.insert(0, str(root))
    from fastapi.testclient import TestClient
    from antive.ai import extract, currency_fx
    from antive.ai.ml import antive_intent as core
    if system in ("v4","v4fix"):
        artifacts = baseline_artifacts(root,system)
        from app import app
        context = nullcontext(app)
        if mode != "native":
            raise ValueError("Counterfactual only allowed for candidate fold")
    else:
        artifacts = checked_manifest(root,manifest)
        spec=spec_from_file_location("_v4c_exact_candidate_runtime",root/"research/v4c/runtime.py")
        runtime=module_from_spec(spec)
        spec.loader.exec_module(runtime)
        context=runtime.evaluation_context(artifacts["model_path"],artifacts["background_path"],
                                           mode=mode,thresholds=thresholds)
    fx_day = day
    reference = date.fromisoformat(currency_fx.AS_OF)
    if any(getattr(currency_fx,k)!=v for k,v in FIXED_FX.items()):
        raise ValueError("Frozen FX source differs from protocol")
    if reference > fx_day:
        raise ValueError("FX reference would use future data")
    cases = json.load(sys.stdin)
    rows = []
    predictor_ms = []
    http_ms = []
    with context as application, patch.object(currency_fx, "reference_day", return_value=fx_day), TestClient(application) as client:
        if date.fromisoformat(currency_fx.AS_OF) != reference:
            raise ValueError("Evaluation context changed frozen FX reference")
        # Warm model/ASGI with an unrelated invented example. Do not tune or inspect locked inputs.
        response = client.post(ENDPOINT, json={"text": WARMUP, "today": day.isoformat()})
        if response.status_code != 200 or response.json()["draft"].get("model") != "V4":
            raise ValueError("Synthetic warm-up did not exercise requested model")
        for case in cases:
            trace = {}
            counts = Counter()
            per_prediction = []
            probabilities = []
            def observe(key, func):
                def run(value):
                    before = perf_counter_ns()
                    returned = func(value)
                    counts[key] += 1
                    if key in trace and trace[key] != returned:
                        raise ValueError("Repeated model/parse traces differ")
                    trace[key] = returned
                    if key == "predict" and counts[key]==1:
                        per_prediction.append((perf_counter_ns()-before)/1e6)
                        if want_probs:
                            probabilities.extend(core.scores(value,core.load_model()))
                    return returned
                return run
            with patch.object(extract, "predict_intent", observe("predict", extract.predict_intent)), \
                 patch.object(extract, "parse", observe("extract", extract.parse)):
                before = perf_counter_ns()
                response = client.post(ENDPOINT, json={"text":case["text"], "today":day.isoformat()})
                http_ms.append((perf_counter_ns()-before)/1e6)
            if response.status_code != 200:
                # Do not emit response bodies; they may echo the held-out text.
                raise ValueError(f"ASGI request failed: HTTP {response.status_code}")
            if any(n not in (1,2) for n in counts.values()):
                raise ValueError("Unexpected count of primary and explanation observations")
            row = evidence(case, trace, response.json(), system)
            if not row["model_scored"] and row["shap_present"]:
                raise ValueError("Bypass fabricated SHAP")
            if want_probs:
                row["probabilities"]=probabilities or None
            if per_prediction:
                predictor_ms.extend(per_prediction)
            rows.append(row)
    if not any(row["model_scored"] for row in rows):
        raise ValueError("No input reached requested model; no inference evaluation")
    cpu_name = platform.processor()
    try:
        cpu_name = next((x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                         if x.startswith("model name")), cpu_name)
    except OSError:
        pass
    return {"system":system, "commit":git(root,"rev-parse","HEAD"), "artifacts":artifacts,
            "environment":{"python":platform.python_version(), "platform":platform.platform(), "cpu":cpu_name,
                           "cpu_count":os.cpu_count(), **{p:version(p) for p in ("fastapi","httpx","pydantic")}},
            "fx":{"day":day.isoformat(),"as_of":reference.isoformat(),"age_days":(day-reference).days,
                  "source_url":currency_fx.SOURCE_URL,"source_sha256":currency_fx.SOURCE_SHA256,
                  "per_eur":currency_fx.PER_EUR,"max_age_days":currency_fx.MAX_AGE_DAYS},
            "timings":{"predictor_cpu_warm":timings(predictor_ms),"asgi_wall_warm":timings(http_ms),
                       "note":"p95 is observed elapsed time for warm predictor call on CPU; not network"},
            "rows":rows}


def run_system(root, system, cases, evaluator_source=None, *, manifest=MANIFEST, day=DAY, mode="native", want_probs=False, thresholds=None):
    script = evaluator_source or Path(__file__).resolve()
    command = [sys.executable, "-I", "-B", str(script), "--_worker", system, "--_root", str(root), "--_manifest",manifest,"--_day",day.isoformat(),"--_mode",mode]
    if want_probs:
        command.append("--_probabilities")
    if thresholds is not None:
        command.extend(("--_thresholds",json.dumps(thresholds)))
    child = subprocess.run(command, cwd=root, input=json.dumps(cases, ensure_ascii=False), text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if child.returncode:
        # Child exceptions may contain user-authored data; do not print stderr.
        raise RuntimeError(f"{system} worker failed (exit {child.returncode}); no partial results released")
    return json.loads(child.stdout)


def prop_intervals(summary):
    for i,label in enumerate(LABELS):
        tp=summary["confusion"][i][i]
        cls=summary["per_class"][label]
        cls["recall"]["ci95_wilson"]=wilson(tp,cls["n_gold"])
        cls["precision"]["ci95_wilson"]=wilson(tp,cls["n_predicted"])
    return summary


def system_report(result, replicates=REPLICATES):
    rows = result["rows"]
    stages = {s:prop_intervals(summarize(rows,s,replicates)) for s in STAGES}
    transitions = {}
    for before, after in zip(STAGES, STAGES[1:]):
        paired = [r for r in rows if r["stages"][before] is not None and r["stages"][after] is not None]
        transitions[f"{before}_to_{after}"] = {
            "n": len(paired),
            "correct_to_wrong":sum(r["stages"][before]==r["gold"] and r["stages"][after]!=r["gold"] for r in paired),
            "wrong_to_correct":sum(r["stages"][before]!=r["gold"] and r["stages"][after]==r["gold"] for r in paired)}
    # Non-FX metrics must exclude both recognized reference amounts and FX holds.
    nonfx = [r for r in rows if r["fx_status"] == "none"]
    scored = [r for r in rows if r["model_scored"]]
    return {**{key:value for key,value in result.items() if key!="rows"}, "metrics":stages, "non_fx_http":prop_intervals(summarize(nonfx,"http",replicates)),
            "model_scored_http":prop_intervals(summarize(scored,"http",replicates)),
            "transitions":transitions,"errors_by_stage":dict(Counter(r["error_stage"] for r in rows if r["error_stage"])),
            "slots":{slot:slot_totals(rows,slot) for slot in SLOT_NAMES},
            "shap":{"n_model_scored":len(scored),"present":sum(r["shap_present"] for r in scored),
                    "additivity_ok":sum(r["shap_additivity_ok"] for r in scored),
                    "final_label_matches":sum(r["shap_label_matches"] for r in scored)}}


def slot_totals(rows, slot):
    """Unannotated rows do NOT enter any slot correctness/incorrect count."""
    counts=Counter(r["slots"][slot]["state"] for r in rows if r["slots"][slot]["gold_present"])
    n=sum(counts.values())
    return {"n_annotated":n,"n_unannotated":len(rows)-n,"correct":counts["correct"],
            "missing":counts["missing"],"wrong_fill":counts["wrong_fill"],
            "accuracy":counts["correct"]/n if n else None,
            "accuracy_ci95_wilson":wilson(counts["correct"],n),
            "wrong_fill_ci95_wilson":wilson(counts["wrong_fill"],n)}


def baseline_artifacts(root,system):
    if system=="v4" and git(root,"rev-parse","HEAD") != V4_SHA:
        raise ValueError("Wrong production V4 SHA")
    if not all(digest(artifact_path(root,k))==v for k,v in V4_HASHES.items()):
        raise ValueError("V4/v4fix weights, thresholds or SHAP reference differ")
    return {"candidate_id":system,"artifacts":{k:{"sha256":v,"bytes":(root/k).stat().st_size}
            for k,v in V4_HASHES.items()},"model_bytes":sum((root/k).stat().st_size for k in V4_HASHES)}


def compare(a,b):
    """Aligned pair delta and direction counts (no IDs or per-row release)."""
    deltas=paired_delta(a,b)
    for metric in ("macro_f1","accuracy",*(f"{label}_recall" for label in LABELS)):
        metric_row=deltas[metric]
        metric_row["delta"]=metric_row.pop("delta_v5_minus_v4")
    deltas.update(improved=sum(x["stages"]["http"]!=x["gold"] and y["stages"]["http"]==y["gold"]
                for x,y in zip(a,b,strict=True)),
                  worsened=sum(x["stages"]["http"]==x["gold"] and y["stages"]["http"]!=y["gold"]
                for x,y in zip(a,b,strict=True)),
                  label_changed=sum(x["stages"]["http"]!=y["stages"]["http"]
                for x,y in zip(a,b,strict=True)))
    return deltas


def operational(system):
    shap=system["shap"]
    p95=system["timings"]["predictor_cpu_warm"]["p95_ms"]
    return {"model_bytes_under_10MB":system["artifacts"]["model_bytes"]<10_000_000,
            "warm_predictor_p95_under_50ms":p95 is not None and p95<50,
            "shap_additivity_and_final_label":shap["n_model_scored"]>0 and shap["present"]==
                        shap["additivity_ok"]==shap["final_label_matches"]==shap["n_model_scored"]}


def final_gates(systems,paired,locked_shape):
    if not locked_shape or not all(k in systems for k in SYSTEMS):
        return {"status":"not_applicable"}
    a,b=systems["v4fix"]["metrics"]["http"],systems["v4c"]["metrics"]["http"]
    d=paired["v4c_minus_v4fix"]
    checks={"false_expense_max_1_of_40_and_no_increase":b["gold_non_expense"]==40 and
                    b["false_expense"]<=min(1,a["false_expense"]),
            "macro_f1_higher":b["macro_f1"]>a["macro_f1"],
            "expense_recall_higher":d["expense_recall"]["delta"]>0,
            "other_recall_no_drop_over_5pp":all(d[f"{k}_recall"]["delta"]>=-.05-1e-12
                                               for k in ("purchase","clarify")),
            **operational(systems["v4c"])}
    return {"status":"partial_evidence_only","checks":checks,
            "all_local_checks_pass":all(checks.values()),
            "improvement_wording":"supports higher macro-F1" if d["macro_f1"]["ci95"][0]>0 else
                   "higher point estimate, uncertainty remains" if d["macro_f1"]["delta"]>0 else
                   "no higher point estimate",
            "remaining":["owner/Claude verify new input hash, authorship and no overlap",
                         "all five development-set gates and independent clean-clone audit",
                         "explicit owner merge approval"]}


def atomic_write(path, report):
    path.parent.mkdir(parents=True,exist_ok=True)
    f=tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=path.parent,prefix=".antive-eval-",delete=False)
    try:
        with f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write("\n")
        # Refuse overwriting previous validation results.
        os.link(f.name,path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def fixed_sha(value):
    if not isinstance(value,str) or not re.fullmatch("[0-9a-f]{40}",value):
        raise ValueError("Use a full exact commit SHA")
    return value


def prepare_systems(stack,selected,fix_sha,candidate_sha,manifest):
    """Pin and verify exact commits before opening any input snapshot."""
    roots={}
    for system in selected:
        sha=V4_SHA if system=="v4" else fixed_sha(fix_sha if system=="v4fix" else candidate_sha)
        child=stack.enter_context(detached_checkout(ROOT,sha))
        if system=="v4c":
            checked_manifest(child,manifest)
        else:
            baseline_artifacts(child,system)
        roots[system]=child
    return roots


def run_cases(roots,cases,*,manifest=MANIFEST,day=DAY,evaluator=None):
    results={}
    for system,root in roots.items():
        results[system]=run_system(root,system,cases,evaluator,manifest=manifest,day=day)
    reports={system:system_report(result) for system,result in results.items()}
    # Only aggregate data is returned; raw worker rows remain process memory.
    paired={f"{b}_minus_{a}":compare(results[a]["rows"],results[b]["rows"])
            for a,b in combinations(SYSTEMS,2) if a in results and b in results}
    return reports,paired


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path)
    parser.add_argument("--systems",default="v4,v4fix,v4c")
    parser.add_argument("--v4fix-sha")
    parser.add_argument("--v4c-sha")
    parser.add_argument("--manifest",default=MANIFEST)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--set-name",default="synthetic_smoke",choices=("synthetic_smoke","owner_locked"))
    parser.add_argument("--locked",action="store_true")
    parser.add_argument("--_worker",choices=SYSTEMS,help=argparse.SUPPRESS)
    parser.add_argument("--_root",type=Path,help=argparse.SUPPRESS)
    parser.add_argument("--_manifest",default=MANIFEST,help=argparse.SUPPRESS)
    parser.add_argument("--_day",default=DAY.isoformat(),help=argparse.SUPPRESS)
    parser.add_argument("--_mode",choices=("native","accept","clarify","threshold"),default="native",help=argparse.SUPPRESS)
    parser.add_argument("--_probabilities",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--_thresholds",help=argparse.SUPPRESS)
    args=parser.parse_args(argv)
    if args._worker:
        try:
            print(json.dumps(worker(args._root.resolve(),args._worker,args._manifest,
                 date.fromisoformat(args._day),args._mode,args._probabilities,
                 json.loads(args._thresholds) if args._thresholds else None),ensure_ascii=False,allow_nan=False))
        except Exception as exc:
            print(f"Worker error: {type(exc).__name__}",file=sys.stderr)
            return 1
        return 0
    if args.input is None or args.output is None or args.input.resolve()==args.output.resolve() or args.output.exists():
        parser.error("Distinct input and new output required")
    selected=args.systems.split(",")
    if not selected or len(selected)!=len(set(selected)) or any(s not in SYSTEMS for s in selected):
        parser.error("Systems must be v4, v4fix, v4c, without duplicates")
    if args.locked and (set(selected)!=set(SYSTEMS) or args.set_name!="owner_locked" or args.manifest!=MANIFEST):
        parser.error("Locked run requires all systems, owner_locked and the canonical frozen manifest")
    if not args.locked and args.set_name!="synthetic_smoke":
        parser.error("Owner locked input requires explicit --locked")
    try:
        with ExitStack() as stack:
            # Exact tracked evaluator source plus metrics, no dirty source/imports.
            evaluator_sha=git(ROOT,"rev-parse","HEAD")
            frozen=stack.enter_context(detached_checkout(ROOT,evaluator_sha))
            evaluator=frozen/"research/v4c/evaluate_locked.py"
            if digest(evaluator)!=digest(Path(__file__)):
                raise ValueError("Evaluator differs from exact commit")
            candidate_sha=args.v4c_sha or evaluator_sha
            if args.locked and candidate_sha!=evaluator_sha:
                raise ValueError("Run locked evaluator from the exact frozen candidate commit")
            roots=prepare_systems(stack,selected,args.v4fix_sha,candidate_sha,args.manifest)
            input_hash,cases=read_snapshot(args.input)
            labels=Counter(c["label"] for c in cases)
            locked_shape=len(cases)==60 and all(labels.get(k)==20 for k in LABELS)
            if args.locked and (not locked_shape or any(c["split"] not in ("","locked","owner_locked") for c in cases)):
                raise ValueError("Locked evaluation requires new 60 rows, 20 per class and no development membership")
            if any(c["split"] in ("human_val","human_dev","colloquial_train") for c in cases):
                raise ValueError("Development data requires isolated development evaluator")
            if args.locked:
                family_ids=[c["family_id"] for c in cases if c["family_id"]]
                if family_ids and len(set(family_ids))!=len(cases):
                    raise ValueError("Locked scenarios must be distinct")
                cases=[{**c,"family_id":None} for c in cases] # gold-stratified row bootstrap
            reports,paired=run_cases(roots,cases,manifest=args.manifest,evaluator=evaluator)
            result={"schema":1,"endpoint":ENDPOINT,"set_name":args.set_name,
                    "evaluation_day":DAY.isoformat(),"input_sha256":input_hash,"evaluator_sha256":digest(evaluator),
                    "evaluator_commit":evaluator_sha,"labels":LABELS,"counts":dict(labels),"n":len(cases),
                    "locked_shape":locked_shape,"locked_invocation":args.locked,
                    "systems":reports,"paired":paired,"gates":final_gates(reports,paired,args.locked and locked_shape),
                    "privacy":"Aggregate only; no source text, row identifiers, slices, or slot values.",
                    "network_policy":"Dedicated workers prohibit ordinary Python socket connect/DNS."}
        atomic_write(args.output,result)
    except Exception as exc:
        # Error strings and traceback may contain private data. Suppress both.
        parser.exit(1,f"Evaluation stopped: {type(exc).__name__}; no partial report released\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
