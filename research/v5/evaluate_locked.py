"""Offline frozen-system evaluator. Never sends locked text over a network.

The normal CLI orchestrates isolated Python workers executing real ASGI requests.
Only Claude/owner should run the locked file; use synthetic development for smoke.
"""
from __future__ import annotations
import argparse
from contextlib import ExitStack, contextmanager, nullcontext
import csv
from collections import Counter
from datetime import date
from hashlib import sha256
from importlib.metadata import version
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
from research.v5.src.eval_metrics import LABELS, REPLICATES, paired_delta, slot_totals, summarize

V4_SHA = "65cabdb553c9c162741453dcf3ae2f29c1e6fa25"
DAY = date(2026, 12, 30)
ENDPOINT = "/api/parse"
STAGES = ("raw", "threshold", "v4_guard", "u1", "u2", "u3", "extract", "http")
SLOT_NAMES = ("item", "price", "payment_method", "months")
REQUIRED = {"id", "text", "label", "slice", *SLOT_NAMES}
MANIFEST = "research/v5/configs/frozen_candidate.json"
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
        if len(fields) != len(set(fields)) or not REQUIRED <= set(fields) <= REQUIRED | {"family_id"}:
            raise ValueError("CSV header must contain the eight required fields plus optional family_id")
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
            if not row["slice"].strip() or len(row["slice"]) > 80:
                raise ValueError("Slice must be 1–80 characters")
            method = row["payment_method"].strip()
            if method not in ("", "cash", "installment"):
                raise ValueError("payment_method must be cash, installment or blank")
            family = (row.get("family_id") or "").strip()
            if len(family) > 128:
                raise ValueError("family_id too long")
            cases.append({"id": case_id, "text": row["text"], "label": row["label"],
                          "slice": row["slice"].strip(), "family_id": family or None,
                          "slots": {"item": row["item"].strip() or None, "price": number(row["price"].strip(), "price"),
                                    "payment_method": method or None, "months": number(row["months"].strip(), "months")}})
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


def checked_manifest(root):
    """Fail closed before the input is opened when V5 is absent or modified."""
    manifest_path = root / MANIFEST
    if not manifest_path.is_file():
        raise ValueError(f"Frozen V5 not available: missing {MANIFEST}")
    value = json.loads(manifest_path.read_bytes())
    if (not isinstance(value, dict) or not isinstance(value.get("candidate_id"), str)
            or not value["candidate_id"].strip() or not isinstance(value.get("artifacts"), list)
            or not isinstance(value.get("model_bytes"), list)):
        raise ValueError("Invalid frozen V5 manifest")
    # The public branch may contain untracked development artifacts; they cannot be used as frozen V5.
    if subprocess.run(["git", "-C", str(root), "diff", "--quiet", "HEAD", "--"]).returncode != 0:
        raise ValueError("Frozen V5 requires clean tracked files")
    git(root, "ls-files", "--error-unmatch", "--", MANIFEST)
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
            raise ValueError("Frozen V5 artifact hash mismatch")
        files[relative] = {"sha256": entry["sha256"], "bytes": path.stat().st_size}
    model_files = value["model_bytes"]
    if (not model_files or any(not isinstance(p, str) for p in model_files)
            or len(set(model_files)) != len(model_files) or not set(model_files) <= set(files)):
        raise ValueError("model_bytes must be a nonempty, unique subset of verified artifacts")
    references = [value.get("model_path"), value.get("background_path")]
    if any(not isinstance(p, str) for p in references) or len(set(references)) != 2 or not set(references) <= set(model_files):
        raise ValueError("model_path and background_path must be distinct verified model_bytes paths")
    if not (root / "research/v5/src/runtime.py").is_file() or "research/v5/src/runtime.py" not in files:
        raise ValueError("Frozen V5 runtime must exist and be hashed in manifest")
    return {"candidate_id": value["candidate_id"], "manifest_sha256": digest(manifest_path),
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
        state = "correct" if same_type and got == target else ("missing" if got is None else "wrong_fill")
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
        if draft.get("model") != system.upper():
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


def worker(root, system):
    """Prevent ordinary Python socket egress during imports and ASGI inference."""
    def denied(*args, **kwargs):
        raise OSError("Network is disabled in offline evaluator")
    with patch("socket.socket.connect", denied), patch("socket.socket.connect_ex", denied), \
         patch("socket.create_connection", denied), patch("socket.getaddrinfo", denied):
        return run_worker(root, system)


def run_worker(root, system):
    # Import actual code from the designated checkout, not from the evaluator repository.
    sys.path.insert(0, str(root))
    from fastapi.testclient import TestClient
    from antive.ai import extract, currency_fx
    if system == "v4":
        if git(root, "rev-parse", "HEAD") != V4_SHA:
            raise ValueError("Wrong V4 checkout")
        from app import app
        context = nullcontext(app)
        artifact_names = ("antive/ai/ml/antive_intent/model_v4.json", "antive/ai/explain/background.json")
        artifacts = {"candidate_id": "frozen-production-v4", "artifacts": {name: {"sha256": digest(root/name),
                     "bytes": (root/name).stat().st_size} for name in artifact_names},
                     "model_bytes": sum((root/name).stat().st_size for name in artifact_names)}
    else:
        artifacts = checked_manifest(root)
        from research.v5.src.runtime import evaluation_context
        context = evaluation_context()

    fx_day = DAY
    reference = date.fromisoformat(currency_fx.AS_OF)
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
        response = client.post(ENDPOINT, json={"text": WARMUP, "today": DAY.isoformat()})
        if response.status_code != 200 or response.json()["draft"].get("model") != system.upper():
            raise ValueError("Synthetic warm-up did not exercise requested model")
        for case in cases:
            trace = {}
            counts = Counter()
            per_prediction = []
            def observe(key, func):
                def run(value):
                    before = perf_counter_ns()
                    returned = func(value)
                    counts[key] += 1
                    trace[key] = returned
                    if key == "predict":
                        per_prediction.append((perf_counter_ns()-before)/1e6)
                    return returned
                return run
            with patch.object(extract, "predict_intent", observe("predict", extract.predict_intent)), \
                 patch.object(extract, "parse", observe("extract", extract.parse)):
                before = perf_counter_ns()
                response = client.post(ENDPOINT, json={"text":case["text"], "today":DAY.isoformat()})
                http_ms.append((perf_counter_ns()-before)/1e6)
            if response.status_code != 200:
                # Do not emit response bodies; they may echo the held-out text.
                raise ValueError(f"ASGI request failed: HTTP {response.status_code}")
            if any(n != 1 for n in counts.values()):
                raise ValueError("Ambiguous multiple stage observations")
            row = evidence(case, trace, response.json(), system)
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
            "fx":{"day":DAY.isoformat(),"as_of":reference.isoformat(),"age_days":(DAY-reference).days,
                  "source_url":currency_fx.SOURCE_URL,"source_sha256":currency_fx.SOURCE_SHA256,
                  "per_eur":currency_fx.PER_EUR,"max_age_days":currency_fx.MAX_AGE_DAYS},
            "timings":{"predictor_cpu_warm":timings(predictor_ms),"asgi_wall_warm":timings(http_ms),
                       "note":"p95 is observed elapsed time for warm predictor call on CPU; not network"},
            "rows":rows}


def run_system(root, system, cases, evaluator_source=None):
    script = evaluator_source or Path(__file__).resolve()
    command = [sys.executable, "-I", "-B", str(script), "--_worker", system, "--_root", str(root)]
    child = subprocess.run(command, cwd=root, input=json.dumps(cases, ensure_ascii=False), text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if child.returncode:
        # Child exceptions may contain user-authored data; do not print stderr.
        raise RuntimeError(f"{system} worker failed (exit {child.returncode}); no partial results released")
    return json.loads(child.stdout)


def system_report(result, replicates=REPLICATES):
    rows = result["rows"]
    stages = {s:summarize(rows,s,replicates) for s in STAGES}
    slice_names = sorted(set(r["slice"] for r in rows))
    slices = {name:summarize([r for r in rows if r["slice"] == name],"http",replicates) for name in slice_names}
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
    return {**result, "metrics":stages,"slices":slices, "non_fx_http":summarize(nonfx,"http",replicates),
            "model_scored_http":summarize(scored,"http",replicates),
            "transitions":transitions,"errors_by_stage":dict(Counter(r["error_stage"] for r in rows if r["error_stage"])),
            "slots":{slot:slot_totals(rows,slot) for slot in SLOT_NAMES},
            "shap":{"n_model_scored":len(scored),"present":sum(r["shap_present"] for r in scored),
                    "additivity_ok":sum(r["shap_additivity_ok"] for r in scored),
                    "final_label_matches":sum(r["shap_label_matches"] for r in scored)}}


def gates(systems, paired, locked_shape):
    """Report only gates evaluated here; never claim eligibility/release."""
    if not locked_shape or not paired:
        return {"status":"not_applicable", "reason":"both systems and 120/40 class shape required"}
    b, c = systems["v4"]["metrics"]["http"], systems["v5"]["metrics"]["http"]
    delta = paired["macro_f1"]
    recalls = [paired[f"{label}_recall"]["delta_v5_minus_v4"] for label in LABELS]
    shap = systems["v5"]["shap"]
    checks = {
        "locked_false_expense_0_of_80":c["false_expense"] == 0 and c["gold_non_expense"] == 80,
        "macro_f1_higher":c["macro_f1"] > b["macro_f1"],
        "paired_ci_lower_gt_minus_0_03":delta["ci95"][0] > -.03,
        "recall_no_drop_over_5pp":all(x is not None and x >= -.05-1e-12 for x in recalls),
        "model_artifact_under_10MB":systems["v5"]["artifacts"]["model_bytes"] < 10_000_000,
        "warm_predictor_p95_under_50ms":systems["v5"]["timings"]["predictor_cpu_warm"]["p95_ms"] < 50,
        "shap_additivity_and_http_label":shap["n_model_scored"] > 0 and shap["present"] == shap["additivity_ok"] ==
                                     shap["final_label_matches"] == shap["n_model_scored"],
    }
    return {"status":"partial_evidence_only","checks":checks,
            "remaining":["owner/Claude verify locked input SHA and authorship", "old regression false-expense comparison",
                         "independent full suite, artifact provenance and approval before merge"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--systems", default="v4,v5")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--set-name", default="development")
    parser.add_argument("--locked", action="store_true", help="Require exactly 120 rows/40 per class; does not authenticate input")
    parser.add_argument("--_worker", choices=("v4","v5"), help=argparse.SUPPRESS)
    parser.add_argument("--_root", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args._worker:
        if args._root is None:
            parser.error("worker root required")
        # Error message must never echo original input.
        try:
            print(json.dumps(worker(args._root.resolve(),args._worker),ensure_ascii=False,allow_nan=False))
        except Exception as exc:
            print(f"Worker error: {type(exc).__name__}", file=sys.stderr)
            return 1
        return 0
    if args.input is None or args.output is None:
        parser.error("--input and --output required")
    if args.input.resolve()==args.output.resolve():
        parser.error("input and output must be different files")
    selected = args.systems.split(",")
    if not selected or len(selected)!=len(set(selected)) or any(s not in ("v4","v5") for s in selected):
        parser.error("systems must be v4, v5, or v4,v5; no duplicates")
    if args.locked and set(selected)!={"v4","v5"}:
        parser.error("Locked run requires both frozen V4 and V5")
    try:
        with ExitStack() as stack:
            # Freeze the evaluator + V5 runtime in an exact clean checkout before reading held-out input.
            candidate_checkout = None
            evaluator = Path(__file__).resolve()
            if "v5" in selected:
                checked_manifest(ROOT)
                candidate_sha = git(ROOT,"rev-parse","HEAD")
                candidate_checkout = stack.enter_context(detached_checkout(ROOT,candidate_sha))
                checked_manifest(candidate_checkout)
                evaluator = candidate_checkout/"research/v5/evaluate_locked.py"
                if digest(evaluator) != digest(Path(__file__)):
                    raise ValueError("Current evaluator differs from frozen commit")
            input_hash, cases = read_snapshot(args.input)
            labels = Counter(c["label"] for c in cases)
            locked_shape = len(cases)==120 and all(labels.get(k)==40 for k in LABELS)
            if args.locked and not locked_shape:
                raise ValueError("Locked evaluation requires exactly 120 rows, 40 per class")
            results = {}
            evaluator_hash = digest(evaluator)
            for system in selected:
                if system == "v4":
                    # Exact immutable baseline, independent of edited V5 checkout; no remote downloads.
                    with detached_checkout(ROOT,V4_SHA) as worktree:
                        result = run_system(worktree,system,cases,evaluator)
                else:
                    result = run_system(candidate_checkout,system,cases,evaluator)
                results[system] = system_report(result)
        paired = paired_delta(results["v4"]["rows"],results["v5"]["rows"]) if set(results)=={"v4","v5"} else None
        report = {"schema":1,"endpoint":ENDPOINT,"set_name":args.set_name,"input_sha256":input_hash,
                  "evaluator_sha256":evaluator_hash,"evaluation_day":DAY.isoformat(),
                  "labels":LABELS,"counts":dict(labels),"n":len(cases),"locked_shape":locked_shape,
                  "locked_invocation":args.locked,"systems":results,"paired":paired,
                  "gates":gates(results,paired,locked_shape),
                  "privacy":"No text or actual slot content included. Row diagnostics still remain local unless authorized.",
                  "network_policy":"Worker prohibits ordinary Python socket connects and DNS; audit candidate code for subprocess/network routes."}
        # Atomic output only on successful complete evaluation; no silent truncation or overwrite input.
        args.output.parent.mkdir(parents=True,exist_ok=True)
        f = tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=args.output.parent,prefix=".antive-eval-",delete=False)
        try:
            with f:
                json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
                f.write("\n")
            os.replace(f.name,args.output)
        finally:
            Path(f.name).unlink(missing_ok=True)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        # Errors created here contain no text. Other exceptions print no input; child stderr is hidden.
        parser.exit(1, f"Evaluation stopped: {exc}\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
