"""Isolated, offline evaluation context for a frozen portable linear candidate.

No fitting, network, persistent environment flags, or production installation.
The caller must run sequential ASGI requests in a dedicated process. Outside
the context the shipped V4 model and HTTP behavior remain unchanged.
"""
from contextlib import contextmanager, ExitStack
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import threading
from unittest.mock import patch

from fastapi import HTTPException

from antive.ai import drafts, extract, web
from antive.ai.explain import antive_shap as shap, contrast
from antive.ai.ml import antive_intent as core
import backend.app as backend_app

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = "research/v5/configs/frozen_candidate.json"
RUNTIME_PATH = "research/v5/src/runtime.py"
LABELS = ("clarify", "expense", "purchase")
TIE_ORDER = ("clarify", "purchase", "expense")
_CONTEXT_LOCK = threading.Lock()


def _digest(data):
    return sha256(data).hexdigest()


def _object_no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("Duplicate key in candidate JSON.")
        out[key] = value
    return out


def _load_json(data):
    return json.loads(data, object_pairs_hook=_object_no_duplicates,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON number.")))


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def _artifact(root, rel):
    if not isinstance(rel, str):
        raise ValueError("Candidate artifact path must be a string.")
    name = Path(rel)
    path = root / name
    if name.is_absolute() or ".." in name.parts or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Candidate artifact must be inside repository root.")
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 50_000_000:
        raise ValueError("Candidate artifact missing, symlink, or too large.")
    return path.read_bytes()


def _validated_model(value):
    if (not isinstance(value, dict) or value.get("schema") != "antive-id-v4.0"
            or tuple(value.get("labels", [])) != LABELS):
        raise ValueError("Unexpected portable linear model schema/labels.")
    intercept, blocks, thresholds = value.get("intercept"), value.get("blocks"), value.get("thresholds")
    if (not isinstance(intercept, list) or len(intercept) != 3 or not all(_finite(x) for x in intercept)
            or not isinstance(blocks, list) or len(blocks) != 5 or not isinstance(thresholds, dict)):
        raise ValueError("Malformed portable model dimensions.")
    if set(thresholds) != {"expense", "purchase"} or any(
            not _finite(x) or not 0 <= x <= 1 for x in thresholds.values()):
        raise ValueError("Invalid candidate thresholds.")
    if any(not isinstance(b, dict) or not isinstance(b.get("vocab"), dict) for b in blocks):
        raise ValueError("Missing vocabulary.")
    if not any(b["vocab"] for b in blocks):
        raise ValueError("Candidate must contain at least one feature.")
    for block in blocks:
        for key, entry in block["vocab"].items():
            if (not key or not isinstance(entry, list) or len(entry) != 4
                    or not all(_finite(x) for x in entry) or entry[0] <= 0):
                raise ValueError("Malformed vocabulary feature.")
    return value


def _validated_background(value, model, model_sha):
    if (not isinstance(value, dict) or value.get("model_sha256") != model_sha
            or type(value.get("n")) is not int or value["n"] <= 0):
        raise ValueError("Candidate SHAP background not tied to exact weights.")
    means = value.get("means")
    if not isinstance(means, list) or len(means) != 5:
        raise ValueError("Malformed candidate SHAP background.")
    for block, row in zip(model["blocks"], means, strict=True):
        if (not isinstance(row, list) or len(row) != len(block["vocab"])
                or any(not _finite(x) or not 0 <= x <= 1 for x in row)):
            raise ValueError("SHAP background/vocabulary alignment mismatch.")
    return value


def load_candidate(manifest_path=None, *, root=None):
    """Validate file hash manifest, portable coefficients and fitted reference.

    Default is the coordinator-created frozen manifest. A custom root/path is
    solely for isolated synthetic structural tests, not automatic fallback.
    """
    root = ROOT if root is None else Path(root).resolve()
    manifest_path = root / MANIFEST if manifest_path is None else Path(manifest_path)
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise ValueError("Frozen candidate manifest missing; V5 cannot be evaluated.")
    if manifest_path.stat().st_size > 1_000_000:
        raise ValueError("Frozen candidate manifest too large.")
    manifest = _load_json(manifest_path.read_bytes())
    if not isinstance(manifest, dict) or not isinstance(manifest.get("candidate_id"), str) or not manifest["candidate_id"]:
        raise ValueError("Candidate identifier missing.")
    artifacts, model_bytes = manifest.get("artifacts"), manifest.get("model_bytes")
    if (not isinstance(artifacts, list) or not artifacts or not isinstance(model_bytes, list)
            or not model_bytes or any(not isinstance(p, str) for p in model_bytes)
            or len(set(model_bytes)) != len(model_bytes)):
        raise ValueError("Candidate artifact manifest malformed.")
    payloads, digests = {}, {}
    for entry in artifacts:
        if not isinstance(entry, dict) or set(entry) != {"path", "sha256"}:
            raise ValueError("Candidate artifact entry must name path and SHA-256.")
        name = entry["path"]
        if not isinstance(name, str) or name in payloads:
            raise ValueError("Candidate artifact paths must be distinct.")
        data = _artifact(root, name)
        digest = _digest(data)
        if digest != entry["sha256"]:
            raise ValueError("Candidate artifact SHA-256 mismatch: " + name)
        payloads[name], digests[name] = data, digest
    if RUNTIME_PATH not in payloads or digests[RUNTIME_PATH] != _digest(Path(__file__).read_bytes()):
        raise ValueError("Manifest does not pin the executing V5 runtime.")
    if not set(model_bytes).issubset(payloads):
        raise ValueError("Candidate model bytes not in artifact manifest.")
    model_path = manifest.get("model_path")
    background_path = manifest.get("background_path")
    if (not isinstance(model_path, str) or not isinstance(background_path, str)
            or model_path == background_path or not {model_path, background_path}.issubset(model_bytes)):
        raise ValueError("Candidate coefficients and background must be explicitly hashed model bytes.")
    model_sha = digests[model_path]
    model = _validated_model(_load_json(payloads[model_path]))
    background = _validated_background(_load_json(payloads[background_path]), model, model_sha)
    return model, background, model_sha


def _raw_label(probabilities):
    return max(TIE_ORDER,key=lambda label: probabilities[LABELS.index(label)])


def _candidate_decide(probabilities, thresholds):
    label=_raw_label(probabilities)
    return label if label!="clarify" and probabilities[LABELS.index(label)]>=thresholds[label] else "clarify"


def _candidate_explanation(text, prediction, parsed):
    """Exact grouped SHAP + already executed full decision trace, no reparse."""
    classes = shap.class_explanations(text, limit=1)
    # class_explanations independently checks softmax parity. Use the actual
    # core scores for exact tie handling, avoiding roundoff from fsum here.
    for label,p in zip(LABELS,core.scores(text,shap.model()),strict=True):
        classes[label]["softmax"]=p
    decision = contrast._decision(text, classes, prediction, parsed,tie_order=TIE_ORDER)
    target, foil = sorted(TIE_ORDER, key=lambda label: -classes[label]["softmax"])[:2]
    a, b = classes[target], classes[foil]
    base, value = a["expected_logit"] - b["expected_logit"], a["logit"] - b["logit"]
    blocks = {name: a["by_block"][name] - b["by_block"][name] for name in shap.BLOCKS}
    shown, rest, rebuilt, error = contrast._summary(base, blocks, value, 3)
    p, q = a["softmax"], b["softmax"]
    if p <= 0 or q <= 0 or abs(math.log(p)-math.log(q)-value) > shap.TOL:
        raise ArithmeticError("Candidate SHAP margin is inconsistent with probabilities.")
    return {"method": "summed_interventional_linear_shap", "groups": dict(contrast.NAMES),
            "units": "pre_softmax_logit", "model_sha256": shap.MODEL_HASH,
            "background_rows": shap.background()["n"],
            "contrast": {"target": target, "foil": foil, "pair_selection": "top_two",
                         "expected_margin": base, "top_groups": shown, "remainder": rest,
                         "omitted_groups": 0, "margin": value,
                         "reconstructed_margin": rebuilt, "additive_error": error},
            "decision": decision}


@contextmanager
def evaluation_context(manifest_path=None, *, root=None):
    """Yield actual Antive ASGI app with isolated candidate model only.

    The evaluator patches observers on extract.predict_intent/extract.parse
    *after* entering this context. Each normal request executes those once.
    Shared regex rules and FX/English/confirmation bypasses are unchanged.
    The research patch is process-local, not thread-safe for concurrent V4
    traffic; the caller must not serve or parallelize systems in this process.
    """
    model, background, model_sha = load_candidate(manifest_path, root=root)
    if not _CONTEXT_LOCK.acquire(blocking=False):
        raise RuntimeError("Concurrent/nested candidate evaluation is forbidden.")
    request = threading.local()
    original_predict = extract.predict_intent

    def candidate_model(path=None):
        if path is not None:
            raise ValueError("Explicit model-path override is not allowed in evaluation.")
        return model

    @lru_cache(maxsize=1)
    def coordinates():
        return tuple((b, key, mu, weights[1:]) for b, (block, means) in enumerate(
            zip(model["blocks"], background["means"], strict=True))
            for (key, weights), mu in zip(block["vocab"].items(), means, strict=True))

    @lru_cache(maxsize=1)
    def constants():
        index = {}
        sums = [[[] for _ in shap.BLOCKS] for _ in LABELS]
        for b, key, mu, weights in coordinates():
            index[b,key] = mu,weights
            for j,w in enumerate(weights):
                sums[j][b].append(mu*w)
        return index, [[math.fsum(group) for group in row] for row in sums]

    def record_predictor(text):
        trace = getattr(request, "trace", None)
        if trace is None or "prediction" in trace:
            raise ArithmeticError("V5 predictor must be called once per candidate draft.")
        out = original_predict(text)
        if out["model_ready"]:
            probs=core.scores(text,model)
            raw=_raw_label(probs)
            # U1's historical raw_argmax uses its original label order. All
            # guard decisions already used the patched tie-aware base.decide.
            if out["raw_intent"]!=raw and probs[LABELS.index(out["raw_intent"])]!=probs[LABELS.index(raw)]:
                raise ArithmeticError("Candidate raw prediction mismatch outside exact tie.")
            out={**out,"raw_intent":raw}
            if out["threshold_intent"]!=_candidate_decide(probs,model["thresholds"]):
                raise ArithmeticError("Candidate threshold trace mismatch.")
        trace["prediction"] = out
        return out

    def candidate_analyze(text, today):
        if hasattr(request, "trace"):
            raise ArithmeticError("Nested candidate draft.")
        request.trace = {}
        try:
            def parse_fn(normalized):
                if "parsed" in request.trace:
                    raise ArithmeticError("Candidate extraction executed twice.")
                try:
                    parsed = drafts.checked_parse(normalized, candidate_model)
                except ValueError as err:
                    raise HTTPException(422, str(err)) from err
                request.trace["parsed"] = parsed
                return parsed

            def explain_fn(normalized):
                return _candidate_explanation(normalized, request.trace["prediction"], request.trace["parsed"])

            try:
                result = drafts.analyze(text, today, parse_fn=parse_fn, explain_fn=explain_fn)
            except ValueError as err:
                # Match the public web adapter's input-validation response.
                raise HTTPException(422, str(err)) from err
            if result["model"] == "V4":
                # The underlying app calls all common logic; only the
                # explicitly injected research candidate identity differs.
                if (result["shap"] is None or result["shap"]["decision"]["final_intent"] != result["intent"]
                        or result["requires_confirmation"] is not True or result["transaction_written"] is not False):
                    raise ArithmeticError("Candidate draft or SHAP consent invariant failed.")
                if not request.trace["prediction"]["model_ready"]:
                    raise ArithmeticError("Candidate model unavailable.")
                result["model"] = "V5"
                result["intent_source"] = "V5+guards"
            elif "prediction" in request.trace or "parsed" in request.trace:
                # A validated candidate may not silently become an unknown
                # model after entering its model route.
                raise ArithmeticError("Candidate model path silently fell back.")
            return result
        finally:
            del request.trace

    try:
        # The app uses a read-only in-memory ledger for these public routes.
        # Patches restore captured V4 functions/caches exactly on exit.
        from app import app
        with ExitStack() as stack:
            for module, attr, value in (
                (core,"load_model",candidate_model), (core.base,"decide",_candidate_decide),
                (shap,"model",candidate_model),
                (shap,"background",lambda: background), (shap,"coordinates",coordinates),
                (shap,"constants",constants), (shap,"MODEL_HASH",model_sha),
                (extract,"predict_intent",record_predictor),
                (web,"model",candidate_model), (drafts,"model",candidate_model),
                (drafts,"background",lambda: background),
                (web,"analyze",candidate_analyze), (backend_app,"preview",candidate_analyze),
            ):
                stack.enter_context(patch.object(module,attr,value))
            yield app
    finally:
        _CONTEXT_LOCK.release()
