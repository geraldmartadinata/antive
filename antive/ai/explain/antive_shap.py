"""Antive: exact interventional linear SHAP on frozen, pre-softmax V4 logits.

The explanation target is the linear model, NOT the downstream decision policy.
No profile, retraining, external request, ledger access or telemetry.
"""
import csv
import hashlib
import heapq
import json
import math
import unicodedata
from functools import lru_cache
from pathlib import Path

from ..ml import antive_intent as core

HERE = Path(__file__).resolve().parent
BLOCKS = ("character", "word", "ordered_cue", "context", "event")
MODEL_HASH = "e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032"
FIT_HASH = "4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b"
EXTRACTOR_HASHES = {
    "__init__.py":"3ceb0af0afdd0439ea96b2b7774833eaae7b902179afec5c24c4df62559d19e0",
    "signals.py":"e4e9d204b9cf0637989207d18c4f9f3d80a8aaf56a5718e4bfbd4a0f455e6605",
    "v3/intent.py":"e4f2975741e14c0b119a31b3ea13fea262069f5e8babee71d191c57620e55a74",
}
BACKGROUND = HERE / "background.json"
TOL = 1e-10


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def model():
    if sha(core.MODEL) != MODEL_HASH:
        raise ValueError("SHAP background belongs to another model.")
    for name, value in EXTRACTOR_HASHES.items():
        if sha(core.MODEL.parent / name) != value:
            raise ValueError("Unexpected V4 extractor: " + name)
    return core.load_model()


def vector(text):
    """Nonzero normalized coordinates in frozen vocabulary order, before weights."""
    if not isinstance(text, str) or not text.strip() or len(text) > core.base.MAX_CHARS:
        raise ValueError("Masukkan satu kalimat, panjang 1–500 karakter.")
    out = {}
    for b, (counts, block) in enumerate(zip(core.features(text), model()["blocks"], strict=True)):
        vocab = block["vocab"]
        items = [(k, (1 + math.log(n)) * vocab[k][0]) for k, n in counts.items() if k in vocab]
        norm = math.sqrt(sum(v * v for _, v in items))
        if norm:
            for key, value in items:
                out[b, key] = value / norm
    return out


def build_background(fit_path):
    """Recompute using fitting features only. Equal row weights, no label/segment use."""
    if sha(fit_path) != FIT_HASH:
        raise ValueError("Background requires the exact frozen V4 fit.csv.")
    totals = [{key: 0.0 for key in block["vocab"]} for block in model()["blocks"]]
    n = 0
    with Path(fit_path).open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            n += 1
            for (b, key), x in vector(row["text"]).items():
                totals[b][key] += x
    if n != 4089:
        raise ValueError("Unexpected fitting row count.")
    return dict(model_sha256=MODEL_HASH, fit_sha256=FIT_HASH, n=n,
                means=[[v / n for v in block.values()] for block in totals])


@lru_cache(maxsize=1)
def background():
    if sha(BACKGROUND) != (HERE / "background.sha256").read_text(encoding="ascii").split()[0]:
        raise ValueError("Corrupt SHAP reference file.")
    data = json.loads(BACKGROUND.read_text(encoding="utf-8"))
    if (data["n"], data["fit_sha256"], data["model_sha256"]) != (4089, FIT_HASH, MODEL_HASH):
        raise ValueError("Incompatible SHAP background.")
    for values, block in zip(data["means"], model()["blocks"], strict=True):
        if len(values) != len(block["vocab"]) or not all(0 <= v <= 1 for v in values):
            raise ValueError("Bad SHAP reference vector.")
    return data


@lru_cache(maxsize=1)
def coordinates():
    """Index map for validation; keep equal names in different blocks distinct."""
    return tuple((b, key, mu, weights[1:]) for b, (block, means) in enumerate(
        zip(model()["blocks"], background()["means"], strict=True))
        for (key, weights), mu in zip(block["vocab"].items(), means, strict=True))


@lru_cache(maxsize=1)
def constants():
    """Cache exact reference sums for sparse evaluation, including absent features."""
    index = {}
    sums = [[[] for _ in BLOCKS] for _ in model()["labels"]]
    for b, key, mu, weights in coordinates():
        index[b, key] = mu, weights
        for j, w in enumerate(weights):
            sums[j][b].append(mu * w)
    return index, [[math.fsum(group) for group in row] for row in sums]


def all_values(text):
    """All 29,574 × 3 φ, including zero-valued x; rows in coordinates() order."""
    vec = vector(text)
    return [tuple(w * (vec.get((b, key), 0.0) - mu) for w in weights)
            for b, key, mu, weights in coordinates()]


def class_explanations(text, limit=5):
    """Positive φ lifts a class logit vs the fitted-data reference, not by probability points."""
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Batas fitur harus 1–20.")
    m = model()
    index, refs = constants()
    vec = vector(text)
    classes = {}
    logits = []
    for j, label in enumerate(m["labels"]):
        intercept = m["intercept"][j]
        baseline = math.fsum([intercept, *refs[j]])
        present = []
        blocks = [[] for _ in BLOCKS]
        for (b, key), x in vec.items():
            mu, weights = index[b, key]
            w = weights[j]
            blocks[b].append(w * x)
            present.append(dict(block=BLOCKS[b], feature=key, value=x,
                                background_mean=mu, weight=w, phi=w * (x - mu)))
        by_block = {name: math.fsum(blocks[b]) - refs[j][b] for b, name in enumerate(BLOCKS)}
        logit = math.fsum([intercept] + [math.fsum(v) for v in blocks])
        reconstructed = math.fsum([baseline, *by_block.values()])
        if abs(reconstructed - logit) > TOL:
            raise ArithmeticError("SHAP reconstruction mismatch.")
        top = heapq.nlargest(limit, present, key=lambda rec: abs(rec["phi"]))
        total_phi = math.fsum(by_block.values())
        other = total_phi - math.fsum(r["phi"] for r in top)
        logits.append(logit)
        classes[label] = dict(
            expected_logit=baseline, logit=logit, reconstructed_logit=reconstructed,
            sum_phi=total_phi, by_block=by_block, top_features=top, remainder=other,
            absent_phi=total_phi - math.fsum(r["phi"] for r in present),
            additive_error=abs(logit - reconstructed))
    exp = [math.exp(x - max(logits)) for x in logits]
    runtime_scores = core.scores(text, m)
    for label, val, p in zip(m["labels"], exp, runtime_scores, strict=True):
        if abs(val / sum(exp) - p) > TOL:
            raise ArithmeticError("The explained model does not match the classifier.")
        classes[label]["softmax"] = p
    return classes


def explain(text, limit=5):
    """No raw utterance is returned; displayed normalized features may still be sensitive."""
    if not isinstance(text, str) or not 0 < len(text) <= core.base.MAX_CHARS:
        raise ValueError("Teks tidak valid.")
    original = text
    text = unicodedata.normalize("NFKC", text).strip()
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise ValueError("Karakter tidak valid.")
    classes = class_explanations(text, limit)
    m = model()
    argmax = max(classes, key=lambda label: classes[label]["softmax"])
    thresholded = core.base.decide([c["softmax"] for c in classes.values()], m["thresholds"])
    after_v4 = core.gate(thresholded, core.event(text))
    if core.predict_intent(text)["intent"] != after_v4:
        raise ArithmeticError("V4 trace mismatch.")
    from ..ml.universal_intent import predict_intent
    out = predict_intent(original)
    if (not out["model_ready"] or out["prior_intent"] != after_v4
            or out["raw_intent"] != argmax or out["threshold_intent"] != thresholded):
        raise ArithmeticError("Cannot verify the universal decision against frozen V4.")
    decision = dict(raw_argmax=argmax, thresholds=dict(m["thresholds"]),
                    after_threshold=thresholded, v4_intent=after_v4,
                    final_intent=out["intent"], policy=out["policy"], reason=out["reason"],
                    threshold_changed=argmax != thresholded, v4_changed=thresholded != after_v4,
                    universal_changed=after_v4 != out["intent"])
    return dict(method="exact_interventional_linear_shap", units="class_logit_before_softmax",
                background_rows=background()["n"], model_sha256=MODEL_HASH,
                feature_count=len(coordinates()), decision=decision, classes=classes,
                scope="Penjelasan model dasar, bukan alasan aturan akhir, motif, atau kemampuan bayar.")


def main():
    import argparse
    p = argparse.ArgumentParser(description="SHAP untuk model bahasa dasar Antive; bukan keuangan.")
    p.add_argument("text", nargs="?", help="Kalimat fiktif; kosongkan untuk masukan satu baris.")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        t = args.text if args.text is not None else input()
        result = explain(t, args.limit)
    except (ValueError, EOFError, ArithmeticError, FileNotFoundError) as exc:
        p.error(str(exc))
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
        return
    print(result["scope"])
    d = result["decision"]
    print("Argmax {} -> setelah ambang {} -> aturan V4 {} -> akhir {} ({})".format(
        d["raw_argmax"], d["after_threshold"], d["v4_intent"], d["final_intent"], d["policy"]))
    print("Nilai dalam logit, bukan persen. Fitur yang terlihat diperingkat menurut |SHAP|.")
    for label, c in result["classes"].items():
        print(f"\n{label}: acuan {c['expected_logit']:+.6f} ditambah total "
              f"{c['sum_phi']:+.6f} = {c['logit']:+.6f}")
        for item in c["top_features"]:
            print(f"  {item['phi']:+.6f}  {item['block']}: {ascii(item['feature'])}")
        print(f"  {c['remainder']:+.6f}  fitur lain termasuk fitur tidak aktif")


if __name__ == "__main__":
    main()
