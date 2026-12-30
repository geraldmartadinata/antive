"""V5 grouped nested development fit; never read the owner's locked CSV.

All learned vectorizer/IDF/classifier state is fold-local. Raw OOF artifacts are
calibrated by the separate A3 implementation. Entry points require an explicit
G1 commit and the exact corpus + protocol hashes. Importing this module fits nothing.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import date
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import unicodedata

# Avoid BLAS oversubscription during nested fits; preserve CPU-only reproducibility.
for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import numpy as np
import scipy
from scipy import sparse
import sklearn
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.svm import LinearSVC

from antive.ai.ml.antive_intent.signals import features

LABELS = ("clarify", "expense", "purchase")
BLOCKS = ("character", "word", "sequence", "context", "event")
SCALES = (0.7, 0.95, 1.3, 1.05, 1.15)
SEED = 1216
C_GRID = (0.1, 0.5, 1.0, 2.0, 5.0, 10.0)
SYSTEMS = {
    "B2": ("lr", (0, 1)), "L1": ("lr", (0, 1, 2, 3, 4)),
    "L2": ("lr", (2, 3, 4)), "L3": ("svm", (0, 1, 2, 3, 4)),
}
# This matrix is ordered LABELS, an exact permutation of EVAL_PROTOCOL.md.
COST = np.array([[0, 10, 2], [1, 0, 3], [1, 10, 0]])
REQUIRED = {"id", "text", "label", "sub_reason", "family_id", "source", "author_type", "slice", "split"}
ROOT = Path(__file__).resolve().parents[3]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def group_digest(groups) -> str:
    return digest(("".join(g + "\n" for g in sorted(set(groups)))).encode("utf-8"))


def json_bytes(value) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def atomic_bytes(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def atomic_json(path: Path, obj):
    atomic_bytes(path, json_bytes(obj))


def atomic_jsonl(path: Path, rows):
    atomic_bytes(path, b"".join(json_bytes(r) for r in rows))


def _normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def load_rows(path: Path | str) -> list[dict]:
    # Deliberately reject locked evaluator CSV, whose fields do not match corpus.
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if set(reader.fieldnames or ()) != REQUIRED:
            raise ValueError("Expected development corpus schema; locked input is not accepted")
        rows = list(reader)
    if not rows:
        raise ValueError("Empty corpus")
    ids = [r["id"] for r in rows]
    texts = [_normalized(r["text"]) for r in rows]
    if len(set(ids)) != len(ids) or len(set(texts)) != len(texts):
        raise ValueError("Duplicate IDs or normalized texts")
    if any(not r["id"] or not r["family_id"] or not r["source"] or not r["author_type"] or not _normalized(r["text"]) or len(r["text"]) > 500 or r["label"] not in LABELS or r["split"] not in {"train", "dev"} for r in rows):
        raise ValueError("Invalid corpus row")
    groups = {}
    for row in rows:
        groups.setdefault(row["family_id"], set()).add(row["split"])
    if any(len(v) != 1 for v in groups.values()):
        raise ValueError("Family crosses train/dev split")
    train = [r for r in rows if r["split"] == "train"]
    if len(train) < 1500 or len({r["family_id"] for r in train}) < 300:
        raise ValueError("Training corpus fails G1 minimum")
    if set(r["label"] for r in train) != set(LABELS):
        raise ValueError("Missing class")
    return rows


def _checked_partition(rows, tr, te, fold):
    a = [rows[i] for i in tr]; b = [rows[i] for i in te]
    ga = sorted({r["family_id"] for r in a}); gb = sorted({r["family_id"] for r in b})
    if set(ga) & set(gb) or set(r["label"] for r in a) != set(LABELS) or set(r["label"] for r in b) != set(LABELS):
        raise ValueError(f"Invalid group/class partition at fold {fold}")
    return {"fold": fold, "train_ids": sorted(r["id"] for r in a), "eval_ids": sorted(r["id"] for r in b),
            "train_families": ga, "eval_families": gb, "train_group_sha256": group_digest(ga),
            "heldout_group_sha256": group_digest(gb), "train_classes": dict(Counter(r["label"] for r in a)),
            "eval_classes": dict(Counter(r["label"] for r in b))}


def make_fold_plan(rows, *, outer_folds=5, inner_folds=3, seed=SEED):
    rows = list(rows)
    if any(r.get("split", "train") != "train" for r in rows):
        raise ValueError("Fold planner accepts only train rows")
    y = [r["label"] for r in rows]; groups = [r["family_id"] for r in rows]
    outer = []
    for k, (tr, te) in enumerate(StratifiedGroupKFold(n_splits=outer_folds, shuffle=True, random_state=seed).split(np.zeros(len(rows)), y, groups), 1):
        p = _checked_partition(rows, tr, te, k)
        subset = [rows[i] for i in tr]
        sy = [r["label"] for r in subset]; sg = [r["family_id"] for r in subset]
        p["inner"] = [_checked_partition(subset, a, b, i) for i, (a, b) in enumerate(
            StratifiedGroupKFold(n_splits=inner_folds, shuffle=True, random_state=seed).split(np.zeros(len(subset)), sy, sg), 1)]
        for field, parts in [("eval_ids", [q["eval_ids"] for q in p["inner"]])]:
            counts = Counter(x for part in parts for x in part)
            if set(counts) != set(p["train_ids"]) or any(v != 1 for v in counts.values()):
                raise ValueError("Inner OOF is not an exact partition")
        outer.append(p)
    counts = Counter(x for p in outer for x in p["eval_ids"])
    if set(counts) != {r["id"] for r in rows} or any(v != 1 for v in counts.values()):
        raise ValueError("Outer OOF is not an exact partition")
    return {"schema": 1, "seed": seed, "outer_folds": outer_folds, "inner_folds": inner_folds, "id_family": {r["id"]: r["family_id"] for r in rows}, "outer": outer}


def rows_for(ids, by_id):
    return [by_id[k] for k in ids]


def count_features(texts):
    return [tuple(features(t)) for t in texts]


@dataclass
class BlockState:
    vectorizer: DictVectorizer | None
    tfidf: TfidfTransformer | None
    train: sparse.csr_matrix
    valid: sparse.csr_matrix


@dataclass
class FeatureFit:
    states: list[BlockState]
    selected: tuple[int, ...]
    scales: tuple[float, ...]

    def matrix(self, part="train", blocks=None):
        if part not in ("train", "valid"):
            raise ValueError("Invalid part")
        chosen = self.selected if blocks is None else tuple(blocks)
        if not chosen or len(set(chosen)) != len(chosen) or any(i not in self.selected for i in chosen):
            raise ValueError("Requested block was not fit")
        mats = [getattr(self.states[i], part) * self.scales[i] for i in chosen]
        if sum(m.shape[1] for m in mats) == 0:
            raise ValueError("No usable fold-local feature")
        return sparse.hstack(mats, format="csr")


def fit_feature_counts(train_counts, valid_counts, blocks=(0, 1, 2, 3, 4), scales=SCALES, min_df=2):
    if not train_counts or not valid_counts or not blocks or len(set(blocks)) != len(blocks) or tuple(sorted(blocks)) != tuple(blocks):
        raise ValueError("Invalid feature input")
    if len(scales) != 5 or any(not math.isfinite(x) or x <= 0 for x in scales) or any(i not in range(5) for i in blocks):
        raise ValueError("Invalid block scales")
    states = []
    for i in range(5):
        a, b = [row[i] for row in train_counts], [row[i] for row in valid_counts]
        df = Counter(k for row in a for k in row)
        allowed = {k for k, n in df.items() if n >= min_df} if i in blocks else set()
        if not allowed:
            states.append(BlockState(None, None, sparse.csr_matrix((len(a), 0)), sparse.csr_matrix((len(b), 0))))
            continue
        vectorizer = DictVectorizer(sort=True, sparse=True)
        x = vectorizer.fit_transform([{k: v for k, v in row.items() if k in allowed} for row in a])
        # Transform receives all keys; unseen ones are silently dropped by DictVectorizer.
        bx = vectorizer.transform(b)
        tfidf = TfidfTransformer(norm="l2", use_idf=True, smooth_idf=True, sublinear_tf=True)
        states.append(BlockState(vectorizer, tfidf, tfidf.fit_transform(x).tocsr(), tfidf.transform(bx).tocsr()))
    return FeatureFit(states, tuple(blocks), tuple(scales))


def fit_features(train_texts, valid_texts, blocks=(0, 1, 2, 3, 4), scales=SCALES, min_df=2):
    """Shared A1/A2 API; vocabulary & IDF are learned from train_texts only."""
    return fit_feature_counts(count_features(train_texts), count_features(valid_texts), blocks, scales, min_df)


def fit_linear(fit: FeatureFit, labels, *, C, kind="lr", blocks=None):
    if set(labels) != set(LABELS) or not math.isfinite(C) or C <= 0:
        raise ValueError("Missing label or invalid C")
    if kind == "lr":
        model = LogisticRegression(C=C, solver="lbfgs", max_iter=1000, tol=1e-5, random_state=SEED)
    elif kind == "svm":
        model = LinearSVC(C=C, dual="auto", max_iter=10000, tol=1e-5, random_state=SEED)
    else:
        raise ValueError("Unsupported estimator")
    model.fit(fit.matrix("train", blocks), labels)
    if tuple(model.classes_) != LABELS or np.max(model.n_iter_) >= model.max_iter:
        raise ValueError("Estimator classes changed or failed convergence")
    return model


def predict_logits(model, matrix):
    logit = np.asarray(model.decision_function(matrix), dtype=float)
    if logit.ndim != 2 or logit.shape[1] != 3 or not np.isfinite(logit).all():
        raise ValueError("Invalid multiclass logits")
    return logit


def softmax(logits, temperature=1.0):
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("Invalid temperature")
    z = np.asarray(logits, dtype=float) / temperature
    if not np.isfinite(z).all() or z.ndim != 2 or z.shape[1] != 3:
        raise ValueError("Invalid logit array")
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def argmax(logits):
    # Exact ties conservative: clarify > purchase > expense.
    z = np.asarray(logits)
    priority = np.array([0, 2, 1])
    return priority[np.argmax(z[:, priority], axis=1)]


def threshold_predictions(probabilities, expense=0.55, purchase=0.70):
    a = np.asarray(probabilities)
    y = argmax(a)
    y[(y == 1) & (a[:, 1] < expense)] = 0
    y[(y == 2) & (a[:, 2] < purchase)] = 0
    return y


def metrics(gold, predicted):
    y = np.array([LABELS.index(x) if isinstance(x, str) else int(x) for x in gold])
    p = np.array([LABELS.index(x) if isinstance(x, str) else int(x) for x in predicted])
    if len(y) != len(p) or not len(y):
        raise ValueError("Invalid metrics input")
    m = confusion_matrix(y, p, labels=(0, 1, 2))
    return {"n": len(y), "correct": int((y == p).sum()), "macro_f1": float(f1_score(y, p, labels=[0, 1, 2], average="macro", zero_division=0)),
            "mean_cost": float(COST[y, p].mean()), "false_expense": int(((p == 1) & (y != 1)).sum()),
            "nonexpense": int((y != 1).sum()), "labels": list(LABELS), "confusion": m.tolist()}


def portable(model, fit: FeatureFit, *, blocks=None, temperature=1., thresholds=None):
    chosen = fit.selected if blocks is None else tuple(blocks)
    if tuple(sorted(chosen)) != chosen or not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("Invalid portable config")
    offset = 0; bdata = []; means = []
    for i, state in enumerate(fit.states):
        if i not in chosen or state.vectorizer is None:
            bdata.append({"vocab": {}}); means.append([]); continue
        names = state.vectorizer.get_feature_names_out()
        n = len(names)
        coef = model.coef_[:, offset:offset+n].T * fit.scales[i] / temperature
        offset += n
        rows = {str(k): [float(w), *map(float, v)] for k, w, v in zip(names, state.tfidf.idf_, coef, strict=True)}
        bdata.append({"vocab": rows})
        means.append(np.asarray(state.train.mean(axis=0)).ravel().tolist())
    if offset != model.coef_.shape[1]:
        raise ValueError("Coefficient export mismatch")
    payload = {"schema": "antive-id-v4.0", "labels": list(LABELS), "blocks": bdata, "intercept": (model.intercept_ / temperature).tolist(),
               "thresholds": thresholds or {"expense": .55, "purchase": .70}}
    return payload, means


def portable_logits(text, payload):
    out = list(payload["intercept"])
    for counts, block in zip(features(text), payload["blocks"], strict=True):
        matches = [((1 + math.log(c)) * v[0], v) for k, c in counts.items() if (v := block["vocab"].get(k)) is not None]
        norm = math.sqrt(sum(x*x for x, _ in matches))
        if norm:
            for x, v in matches:
                for j in range(3):
                    out[j] += x*v[j+1]/norm
    return out


def write_model(dirpath, model, fit, valid_rows, *, blocks=None, temperature=1., thresholds=None, source_matrix=None):
    payload, means = portable(model, fit, blocks=blocks, temperature=temperature, thresholds=thresholds)
    actual = np.asarray([portable_logits(r["text"], payload) for r in valid_rows])
    expected = predict_logits(model, fit.matrix("valid", blocks) if source_matrix is None else source_matrix) / temperature
    error = float(np.max(np.abs(actual-expected)))
    if error > 1e-9:
        raise ValueError(f"Portable export parity failed {error}")
    # Do not sort model vocab independently: background means align to insertion order.
    model_bytes = (json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n").encode("utf-8")
    model_path = dirpath / "model_raw.json"; background_path = dirpath / "background_raw.json"
    atomic_bytes(model_path, model_bytes)
    bg = {"model_sha256": digest(model_bytes), "n": fit.states[0].train.shape[0], "means": means}
    atomic_json(background_path, bg)
    return {"model_sha256": digest(model_bytes), "background_sha256": digest(background_path.read_bytes()),
            "model_bytes": len(model_bytes), "background_bytes": background_path.stat().st_size, "max_logit_error": error}


def oof_rows(rows, values, system, outer, inner, phase, config, plan_hash, part):
    if values is None:
        raise ValueError("No logits may be invented for rules-only B0")
    return [{"id": r["id"], "family_id": r["family_id"], "gold": r["label"],
             "logits": list(map(float, v)), "labels": list(LABELS), "system": system, "outer_fold": outer,
             "inner_fold": inner, "phase": phase, "config_id": config, "fold_plan_sha256": plan_hash,
             "train_group_sha256": part["train_group_sha256"], "heldout_group_sha256": part["heldout_group_sha256"]}
            for r, v in zip(rows, values, strict=True)]


def environment():
    return {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "sklearn": sklearn.__version__,
            "seed": SEED, "cpu": platform.processor() or platform.machine()}


def check_gate(gate_commit, corpus, corpus_sha, protocol_sha):
    """Only coordinator-approved post-G1 SHA, already merged into this worktree."""
    actual = digest(corpus.read_bytes())
    if actual != corpus_sha or len(gate_commit) != 40 or any(c not in "0123456789abcdef" for c in gate_commit):
        raise ValueError("Missing or mismatched frozen G1 corpus/commit")
    protocol = ROOT / "docs/ai/EVAL_PROTOCOL.md"
    if digest(protocol.read_bytes()) != protocol_sha:
        raise ValueError("Protocol hash changed")
    subprocess.run(["git", "merge-base", "--is-ancestor", gate_commit, "HEAD"], cwd=ROOT, check=True)
    for path, expected in [(corpus, corpus_sha), (protocol, protocol_sha)]:
        rel = path.resolve().relative_to(ROOT.resolve()).as_posix()
        frozen = subprocess.check_output(["git", "show", f"{gate_commit}:{rel}"], cwd=ROOT)
        if digest(frozen) != expected:
            raise ValueError("G1 commit does not contain frozen bytes")
    return {"gate1_commit": gate_commit, "corpus_sha256": actual, "protocol_sha256": protocol_sha}


def source_identity():
    sources = [Path(__file__), ROOT/"antive/ai/ml/antive_intent/signals.py", ROOT/"antive/ai/ml/antive_intent/v3/intent.py", ROOT/"research/v5/configs/training.json"]
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in sources}


def _check_checkpoint(folder, identity):
    marker = folder / "complete.json"
    if not marker.exists():
        return False
    done = json.loads(marker.read_text(encoding="utf-8"))
    if done["identity"] != identity or any(digest((folder / n).read_bytes()) != h for n, h in done["files"].items()):
        raise ValueError(f"Checkpoint mismatch {folder}; do not overwrite")
    return True


def _complete(folder, identity, names):
    atomic_json(folder / "complete.json", {"identity": identity, "files": {n: digest((folder/n).read_bytes()) for n in names}})


def run_fold(system, part, by_id, counts, plan_hash, out, identity, *, blocks=None, kind=None, c_grid=C_GRID):
    default = SYSTEMS.get(system)
    kind = kind or (default[0] if default else None)
    blocks = tuple(blocks if blocks is not None else default[1])
    if kind not in ("lr", "svm"):
        raise ValueError("No estimator")
    config = {**identity, "system": system, "fold": part["fold"], "plan_sha256": plan_hash, "blocks": list(blocks),
              "kind": kind, "c_grid": list(c_grid), "scales": list(SCALES), "environment": environment(), "source_sha256": source_identity()}
    if _check_checkpoint(out, config):
        return
    outer = part["fold"]
    # Reuse only fold-local vectorizer fits across C values, never across a partition.
    candidates = {C: [] for C in c_grid}
    for ip in part["inner"]:
        train = rows_for(ip["train_ids"], by_id); val = rows_for(ip["eval_ids"], by_id)
        ff = fit_feature_counts([counts[r["id"]] for r in train], [counts[r["id"]] for r in val], blocks)
        train_y = [r["label"] for r in train]
        for C in c_grid:
            model = fit_linear(ff, train_y, C=C, kind=kind)
            logits = predict_logits(model, ff.matrix("valid"))
            candidates[C].extend(oof_rows(val, logits, system, outer, ip["fold"], "inner_oof", f"{system}-C{C:g}", plan_hash, ip))
    grid = []
    for C, p in candidates.items():
        if len({r["id"] for r in p}) != len(part["train_ids"]) or {r["id"] for r in p} != set(part["train_ids"]):
            raise ValueError("Inner OOF rows mismatched plan")
        m = metrics([r["gold"] for r in p], argmax([r["logits"] for r in p]))
        grid.append({"C": C, **m})
    chosen = min(grid, key=lambda x: (x["mean_cost"], -x["macro_f1"], x["C"]))["C"]
    config_id = f"{system}-C{chosen:g}"
    tr = rows_for(part["train_ids"], by_id); te = rows_for(part["eval_ids"], by_id)
    ff = fit_feature_counts([counts[r["id"]] for r in tr], [counts[r["id"]] for r in te], blocks)
    model = fit_linear(ff, [r["label"] for r in tr], C=chosen, kind=kind)
    raw = predict_logits(model, ff.matrix("valid"))
    out.mkdir(parents=True, exist_ok=True)
    atomic_jsonl(out/"inner_oof.jsonl", candidates[chosen])
    atomic_jsonl(out/"outer_eval.jsonl", oof_rows(te, raw, system, outer, None, "outer_eval", config_id, plan_hash, part))
    # Raw weights are provisional and cannot be used as the final calibrated model.
    art = write_model(out, model, ff, te)
    atomic_json(out/"grid.json", {"config": config, "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "selected_C": chosen, "selection_stage": "inner_oof_raw_argmax",
                "grid": grid, "raw_outer": metrics([r["label"] for r in te], argmax(raw)), "artifact": art})
    _complete(out, config, ["inner_oof.jsonl", "outer_eval.jsonl", "grid.json", "model_raw.json", "background_raw.json"])


def baseline_fold(system, part, by_id, out, plan_hash, baseline_root, identity):
    # Frozen separate worktree avoids silent dependency on later M3 changes.
    baseline_commit = subprocess.check_output(["git","rev-parse","HEAD"], cwd=baseline_root, text=True).strip()
    if baseline_commit != "65cabdb553c9c162741453dcf3ae2f29c1e6fa25":
        raise ValueError("B0/B1 baseline checkout must be exact production commit")
    if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"], cwd=baseline_root, text=True).strip():
        raise ValueError("Baseline worktree modified")
    config = {**identity,"system":system,"fold":part["fold"],"plan_sha256":plan_hash,"baseline_commit":baseline_commit}
    if _check_checkpoint(out, config):
        return
    # Pure raw scorer/rule layer, never writes transactions or calls network.
    trcode = r'''
import json,sys,math,datetime
sys.path.insert(0,sys.argv[1])
from antive.ai.ml.antive_intent import load_model,features,event,gate
from antive.ai.ml.antive_intent.v3.intent import decide
from antive.parser import preview
m = load_model() if sys.argv[2]=="B1" else None
for row in json.load(sys.stdin):
 t=row["text"]
 if m is None:
  pred=preview(t,datetime.date(2026,12,30))["intent"] or "clarify"
  print(json.dumps({"id":row["id"],"prediction":pred,"logits":None}))
 else:
  a=list(m["intercept"])
  for count,block in zip(features(t),m["blocks"],strict=True):
   matches=[((1+math.log(c))*v[0],v) for k,c in count.items() if (v:=block["vocab"].get(k)) is not None]
   norm=math.sqrt(sum(x*x for x,v in matches))
   if norm:
    for x,v in matches:
     for j in range(3):a[j]+=x*v[j+1]/norm
  e=[math.exp(x-max(a)) for x in a];p=[x/sum(e) for x in e]
  threshold=decide(p,m["thresholds"]); print(json.dumps({"id":row["id"],"logits":a,"threshold_prediction":threshold,"prediction":gate(threshold,event(t))}))
'''
    te = rows_for(part["eval_ids"], by_id)
    results = subprocess.run([sys.executable, "-I", "-B", "-c", trcode, str(baseline_root.resolve()), system],
                             input=json.dumps(te), capture_output=True, text=True, check=True)
    p = [json.loads(line) for line in results.stdout.splitlines()]
    if [r["id"] for r in p] != [r["id"] for r in te]:
        raise ValueError("Baseline ID mismatch")
    if system == "B0":
        rows = [{"id":r["id"],"family_id":r["family_id"],"gold":r["label"],"labels":list(LABELS),"logits":None,
                 "system":system,"outer_fold":part["fold"],"inner_fold":None,"phase":"outer_eval","config_id":system,
                 "fold_plan_sha256":plan_hash,"train_group_sha256":part["train_group_sha256"],
                 "heldout_group_sha256":part["heldout_group_sha256"],"prediction":q["prediction"]} for r,q in zip(te,p,strict=True)]
    else:
        rows = oof_rows(te,[q["logits"] for q in p],system,part["fold"],None,"outer_eval",system,plan_hash,part)
        for r,q in zip(rows,p,strict=True):
            r.update(prediction=q["prediction"],threshold_prediction=q["threshold_prediction"])
    atomic_jsonl(out/"outer_eval.jsonl", rows)
    atomic_json(out/"grid.json", {"config":config,"raw_or_guard_stage":"rules_only" if system=="B0" else "V4_guard",
        "outer":metrics([r["gold"] for r in rows],[r["prediction"] for r in rows])})
    _complete(out,config,["outer_eval.jsonl","grid.json"])


def final_raw_fit(system, C, plan, plan_hash, rows, dev_rows, counts, out, identity):
    """Full-train grouped crossfit for final calibration, once architecture/C chosen.

    This does not promote/freeze; A3 scales output using full-train OOF, then A5
    validates the complete frozen manifest. Development rows stay outside fit.
    """
    if system not in SYSTEMS or C not in C_GRID:
        raise ValueError("Final architecture/C must be a predeclared candidate")
    kind, blocks = SYSTEMS[system]
    by_id = {r["id"]: r for r in rows}
    config_id = f"{system}-C{C:g}"
    config = {**identity, "system": system, "C": C, "plan_sha256": plan_hash, "blocks": list(blocks),
              "source_sha256": source_identity(), "environment": environment(), "phase": "final_raw"}
    if _check_checkpoint(out, config):
        return
    oof = []
    for part in plan["outer"]:
        train = rows_for(part["train_ids"], by_id); val = rows_for(part["eval_ids"], by_id)
        ff = fit_feature_counts([counts[r["id"]] for r in train], [counts[r["id"]] for r in val], blocks)
        model = fit_linear(ff, [r["label"] for r in train], C=C, kind=kind)
        logit = predict_logits(model, ff.matrix("valid"))
        oof.extend(oof_rows(val, logit, system, part["fold"], None, "final_oof", config_id, plan_hash, part))
    if len(oof) != len(rows) or {r["id"] for r in oof} != set(by_id):
        raise ValueError("Full-train OOF coverage mismatch")
    val = dev_rows or rows[:min(20,len(rows))]
    ff = fit_features([r["text"] for r in rows], [r["text"] for r in val], blocks)
    model = fit_linear(ff, [r["label"] for r in rows], C=C, kind=kind)
    art = write_model(out, model, ff, val)
    atomic_jsonl(out/"full_train_oof.jsonl", oof)
    names = ["full_train_oof.jsonl", "model_raw.json", "background_raw.json", "config.json"]
    # Dev is assessed descriptively; never use it to choose temperature/threshold.
    if dev_rows:
        vals = predict_logits(model, ff.matrix("valid"))
        atomic_jsonl(out/"dev_raw.jsonl", [{"id":r["id"],"family_id":r["family_id"],"gold":r["label"],"logits":list(map(float,v)),
             "labels":list(LABELS),"system":system,"config_id":config_id,"phase":"dev_raw"}
             for r,v in zip(dev_rows,vals,strict=True)])
        names.append("dev_raw.jsonl")
    atomic_json(out/"config.json", {"identity":config,"artifact":art,"config_id":config_id})
    _complete(out,config,names)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--corpus-sha256", required=True); p.add_argument("--protocol-sha256", required=True)
    p.add_argument("--gate1-commit", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--systems", default="B0,B1,B2,L1,L2,L3")
    p.add_argument("--outer-fold", type=int, choices=range(1,6))
    p.add_argument("--baseline-root", type=Path)
    p.add_argument("--final-system", choices=SYSTEMS)
    p.add_argument("--final-c", type=float, choices=C_GRID)
    a=p.parse_args(); identity=check_gate(a.gate1_commit,a.input,a.corpus_sha256,a.protocol_sha256)
    all_rows=load_rows(a.input)
    rows=[r for r in all_rows if r["split"]=="train"]
    by_id={r["id"]:r for r in rows}
    plan=make_fold_plan(rows); plan_data=json_bytes(plan); plan_hash=digest(plan_data)
    plan_path=a.output/"fold_plan.json"
    if plan_path.exists() and plan_path.read_bytes()!=plan_data:
        raise ValueError("Fold plan changed; new output needed")
    atomic_bytes(plan_path,plan_data)
    if a.final_system:
        if a.final_c is None or a.outer_fold:
            raise ValueError("Final raw requires both architecture and C, no outer-fold selector")
        counts={r["id"]:c for r,c in zip(rows,count_features([r["text"] for r in rows]),strict=True)}
        final_raw_fit(a.final_system,a.final_c,plan,plan_hash,rows,[r for r in all_rows if r["split"]=="dev"],counts,
                      a.output/"final_raw"/a.final_system,identity)
        return
    selected=a.systems.split(",")
    if not selected or len(set(selected))!=len(selected) or any(s not in {*SYSTEMS,"B0","B1"} for s in selected):
        raise ValueError("Unknown system")
    if any(s in ("B0","B1") for s in selected) and a.baseline_root is None:
        raise ValueError("B0/B1 require frozen baseline root")
    counts={r["id"]:c for r,c in zip(rows,count_features([r["text"] for r in rows]),strict=True)} if any(s in SYSTEMS for s in selected) else {}
    for part in plan["outer"]:
        if a.outer_fold and part["fold"]!=a.outer_fold:continue
        for system in selected:
            out=a.output/system/f"outer_{part['fold']}"
            if system in SYSTEMS:
                run_fold(system,part,by_id,counts,plan_hash,out,identity)
            else:
                baseline_fold(system,part,by_id,out,plan_hash,a.baseline_root,identity)
            print(f"checkpoint {system}/outer_{part['fold']} complete",flush=True)

if __name__=="__main__":
    main()
