"""V4c candidate inference only: use the exact V4 route, guards, and linear SHAP.

Candidate weights/background have the native V4 portable schema. Isolation is
process-local and intentionally unavailable in the production application.
"""
from contextlib import contextmanager, ExitStack
from pathlib import Path
from hashlib import sha256
import json
import math
from unittest.mock import patch
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[2]
MODEL_LABELS = ("clarify", "expense", "purchase")


def checked_model(model, background, model_hash):
    def finite(x):
        return type(x) in (float, int) and math.isfinite(x)
    if model.get("schema") != "antive-id-v4.0" or tuple(model.get("labels", ())) != MODEL_LABELS:
        raise ValueError("Candidate model schema mismatch")
    blocks, intercept, thresholds = model.get("blocks"), model.get("intercept"), model.get("thresholds")
    if (not isinstance(blocks,list) or len(blocks)!=5 or not isinstance(intercept,list)
            or len(intercept)!=3 or not all(finite(x) for x in intercept)
            or not isinstance(thresholds,dict) or set(thresholds)!={"expense","purchase"}
            or not all(finite(x) and 0<=x<=1 for x in thresholds.values())):
        raise ValueError("Malformed portable model")
    if (background.get("model_sha256") != model_hash or type(background.get("n")) is not int or background["n"]<=0
            or not isinstance(background.get("means"),list) or len(background["means"])!=5):
        raise ValueError("SHAP reference not tied to candidate model")
    for block, means in zip(blocks,background["means"],strict=True):
        vocab = block.get("vocab")
        if (not isinstance(vocab,dict) or not vocab or not isinstance(means,list) or len(means)!=len(vocab)
                or not all(finite(v) and 0<=v<=1 for v in means)):
            raise ValueError("Vocabulary/reference alignment failure")
        for key, entry in vocab.items():
            if not key or not isinstance(entry,list) or len(entry)!=4 or not all(finite(x) for x in entry) or entry[0]<=0:
                raise ValueError("Malformed feature coefficients")
    return model,background


@contextmanager
def evaluation_context(model_path, background_path, *, mode="native", thresholds=None):
    """Patch only portable model/SHAP data access; native V4 pipeline unchanged.

    OOF-only counterfactual accept/clarify forks are explicit and never select
    labels from validation. Native mode uses the original decide and thresholds.
    """
    if mode not in {"native","accept","clarify","threshold"}:
        raise ValueError("Unrecognized evaluation mode")
    model_raw = (ROOT/model_path).read_bytes()
    background_raw = (ROOT/background_path).read_bytes()
    model_sha = sha256(model_raw).hexdigest()
    model,background = checked_model(json.loads(model_raw),json.loads(background_raw),model_sha)
    if mode=="threshold":
        if (not isinstance(thresholds,dict) or set(thresholds)!={"expense","purchase"}
                or any(type(x) not in (float,int) or not math.isfinite(x) or not 0<=x<=1 for x in thresholds.values())):
            raise ValueError("Invalid OOF-only direct thresholds")
        model={**model,"thresholds":thresholds}
    elif mode!="native":
        model = {**model, "thresholds":dict.fromkeys(("expense","purchase"),0.0 if mode=="accept" else 1.0)}
    elif thresholds is not None:
        raise ValueError("Threshold override not allowed in native mode")
    from antive.ai import drafts, web
    from antive.ai.explain import antive_shap as shap
    from antive.ai.ml import antive_intent as core
    from app import app

    def candidate_model(path=None):
        if path is not None:
            raise ValueError("Explicit model path not allowed")
        return model

    # Existing SHAP implementation: cache only inside this isolated process.
    @lru_cache(maxsize=1)
    def coordinates():
        return tuple((b,key,mu,weights[1:]) for b,(block,means) in enumerate(
            zip(model["blocks"],background["means"],strict=True))
            for (key,weights),mu in zip(block["vocab"].items(),means,strict=True))

    @lru_cache(maxsize=1)
    def constants():
        index={}
        sums=[[[] for _ in shap.BLOCKS] for _ in model["labels"]]
        for b,key,mu,weights in coordinates():
            index[b,key]=mu,weights
            for j,w in enumerate(weights):
                sums[j][b].append(mu*w)
        return index,[[math.fsum(group) for group in row] for row in sums]

    with ExitStack() as stack:
        for module,name,value in ((core,"load_model",candidate_model),
                (shap,"model",candidate_model),(shap,"background",lambda: background),
                (shap,"coordinates",coordinates),(shap,"constants",constants),
                (shap,"MODEL_HASH",model_sha),(web,"model",candidate_model),
                (drafts,"model",candidate_model),(drafts,"background",lambda: background)):
            stack.enter_context(patch.object(module,name,value))
        # Exact forced abstention for p==1 as well. Native V4 tie order remains
        # untouched in native and accept modes.
        if mode=="clarify":
            stack.enter_context(patch.object(core.base,"decide",lambda p,threshold:"clarify"))
        yield app
