"""V4c E0/E1/E2 fitting driver. Never opens human_val or the combined human file.

The five-block fit/export is adapted from the recovered V4 trainer, preserving
its chosen configuration rather than repeating selection against legacy dev.
Run each outer fold as a separate resumable process; only train after a committed
protocol hash has been supplied. No experiment selection happens here.
"""
from __future__ import annotations

import os

# Set before NumPy/SciPy import, as in the recovered V4 trainer.
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import argparse
import csv
import hashlib
import io
import json
import platform
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ORIGINAL = "research/v5/wip/archive/v4/training/fit.csv"
HUMAN_DEV = "research/v4c/data/human_dev.csv"
COLLOQUIAL = "research/v4c/data/colloquial_train.csv"
PROTOCOL = "docs/ai/V4C_PROTOCOL.md"
V4_MODEL = "antive/ai/ml/antive_intent/model_v4.json"
V4_BACKGROUND = "antive/ai/explain/background.json"
ORIGINAL_HASH = "4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b"
V4_MODEL_HASH = "e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032"
V4_BACKGROUND_HASH = "91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3"
LABELS = ("clarify", "expense", "purchase")
SCALES = (.7, .95, 1.3, 1.05, 1.15)
C = 2.0
SEED = 1216
THRESHOLDS = {"expense": .55, "purchase": .70}
N_FOLDS = 5
RECIPE = {
    "schema": "antive-id-v4.0",
    "scales": SCALES,
    "C": C,
    "seed": SEED,
    "min_document_frequency": 2,
    "max_iter": 500,
    "tol": 1e-5,
    "sample_weight_original_ID_prefix": 3.0,
    "sample_weight_other": 1.0,
    "tfidf": "sublinear_tf=True; L2 per block; fit only on fold training",
    "thresholds": THRESHOLDS,
    "group_folds": N_FOLDS,
    "fold_scope": "legacy V4 fit fixed; only new augmentation families held out",
}
PLAN_FIELDS = ("id", "family_id", "gold", "source", "fold")
PRED_FIELDS = (
    "id", "family_id", "gold", "fold", "top_label", "top_probability",
    "p_clarify", "p_expense", "p_purchase", "threshold_label", "v4_guard_label",
)


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def verify_sha(value: str, name: str, length: int = 64) -> str:
    if not re.fullmatch(r"[a-f0-9]{" + str(length) + "}", value):
        raise ValueError(f"{name} must be full lowercase hex ({length} digits)")
    return value


def git(path: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(path), *args])


def protocol_pin(expected_hash: str, expected_commit: str) -> dict:
    verify_sha(expected_hash, "protocol SHA-256")
    verify_sha(expected_commit, "protocol commit", 40)
    committed = git(ROOT, "show", f"{expected_commit}:{PROTOCOL}")
    local = (ROOT / PROTOCOL).read_bytes()
    if sha_bytes(committed) != expected_hash or sha_bytes(local) != expected_hash:
        raise ValueError("Protocol bytes do not match the approved committed hash")
    subprocess.check_call(
        ["git", "-C", str(ROOT), "merge-base", "--is-ancestor", expected_commit, "HEAD"]
    )
    return {"path": PROTOCOL, "sha256": expected_hash, "commit": expected_commit}


def runtime_pin(root: Path, commit: str, experiment: str) -> dict:
    verify_sha(commit, "runtime commit", 40)
    if git(root, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("Runtime checkout HEAD differs from pinned commit")
    # Untracked runtime files can also shadow the intended package.
    if git(root, "status", "--porcelain", "--", "antive", "backend", "app.py"):
        raise ValueError("Runtime checkout contains uncommitted application files")
    if sha(root / V4_MODEL) != V4_MODEL_HASH or sha(root / V4_BACKGROUND) != V4_BACKGROUND_HASH:
        raise ValueError("V4 production weights or background changed in runtime checkout")
    signals_hash = sha(root / "antive/ai/ml/antive_intent/signals.py")
    if experiment in ("E0", "E1") and signals_hash != "e4e9d204b9cf0637989207d18c4f9f3d80a8aaf56a5718e4bfbd4a0f455e6605":
        raise ValueError("E0/E1 must use the original five-block feature extractor")
    if experiment == "E2" and signals_hash == "e4e9d204b9cf0637989207d18c4f9f3d80a8aaf56a5718e4bfbd4a0f455e6605":
        raise ValueError("E2 must use its pinned changed feature extractor")
    return {
        "commit": commit,
        "core_sha256": sha(root / "antive/ai/ml/antive_intent/__init__.py"),
        "signals_sha256": signals_hash,
        "v4_model_sha256": V4_MODEL_HASH,
        "v4_background_sha256": V4_BACKGROUND_HASH,
    }


def runtime(root: Path):
    # Do not accidentally import feature code from the research checkout.
    sys.path.insert(0, str(root))
    from antive.ai.ml import antive_intent as core
    if not Path(core.__file__).resolve().is_relative_to(root.resolve()):
        raise ValueError("Feature module was imported from an unexpected checkout")
    if tuple(core.base.LABELS) != LABELS:
        raise ValueError("Unexpected runtime class order")
    return core


def checked_csv(path: str, digest: str) -> list[dict]:
    # An exact whitelist excludes both validation files, even if a caller edits
    # the CLI arguments. Symlinks are checked before opening the dataset.
    if path not in (ORIGINAL, HUMAN_DEV, COLLOQUIAL):
        raise ValueError("Training dataset is outside the fixed allow-list")
    verify_sha(digest, path)
    target = ROOT / path
    if target.resolve() != ROOT.resolve() / path:
        raise ValueError("Symlink dataset path is not permitted")
    raw = target.read_bytes()
    if sha_bytes(raw) != digest:
        raise ValueError(f"Unexpected dataset SHA: {path}")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))


def assemble(original: list[dict], human: list[dict], colloquial: list[dict], core) -> list[dict]:
    if len(original) != 4089 or any(not row.get("group") or not row.get("source") for row in original):
        raise ValueError("Recovered V4 fit corpus shape changed")
    if len(human) != 60 or any(row.get("split") != "human_dev" for row in human):
        raise ValueError("Expected exactly 60 human_dev rows")
    if len(colloquial) < 600 or any(row.get("split") == "human_val" for row in colloquial):
        raise ValueError("Expected at least 600 colloquial training rows")
    if set(Counter(row["label"] for row in colloquial)) != set(LABELS) or any(
        count < 200 for count in Counter(row["label"] for row in colloquial).values()
    ):
        raise ValueError("Colloquial training must contain >=200 rows per class")
    if len({row.get("family_id") for row in colloquial}) < 200:
        raise ValueError("Colloquial training must contain >=200 families")
    combined = []
    ids: set[str] = set()
    dup: dict[str, str] = {}
    for kind, data in (("legacy", original), ("human_dev", human), ("colloquial_train", colloquial)):
        for row in data:
            ident = row.get("id")
            family = row.get("group" if kind == "legacy" else "family_id")
            label = row.get("label")
            text = row.get("text")
            if not ident or not family or label not in LABELS or not text or not text.strip():
                raise ValueError(f"Invalid row metadata in {kind}")
            if len(text) > core.base.MAX_CHARS:
                raise ValueError(f"Overlong training row: {ident}")
            if ident in ids:
                raise ValueError(f"Duplicate row identifier: {ident}")
            ids.add(ident)
            # Derived human_dev rows share an exact family_id with their parent.
            # Legacy group names remain intact in a separate namespace.
            full_group = ("legacy:" if kind == "legacy" else "new:") + family
            norm = core.base.normalized(text)
            if not norm or norm in dup:
                raise ValueError(f"Duplicate/empty normalized fitting text: {ident}, {dup.get(norm)}")
            dup[norm] = ident
            source = row["source"] if kind == "legacy" else kind
            combined.append({
                "id": ident, "family_id": full_group, "gold": label, "text": text,
                "source": source, "cohort": kind,
                "sample_weight": 3.0 if kind == "legacy" and source.startswith("ID_") else 1.0,
            })
    return combined


def rows_csv(rows: list[dict], fields: tuple[str, ...]) -> bytes:
    target = io.StringIO(newline="")
    writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return target.getvalue().encode("utf-8")


def planned_rows(rows: list[dict]) -> list[dict]:
    from sklearn.model_selection import StratifiedGroupKFold

    splitter = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)
    # The original 4,089-row V4 corpus is fixed in every fold; only
    # augmentation families are held out. The E0 model has itself seen all
    # legacy rows, so only held new rows are eligible for threshold selection.
    new_indices = [i for i, r in enumerate(rows) if r["cohort"] != "legacy"]
    labels = [rows[i]["gold"] for i in new_indices]
    groups = [rows[i]["family_id"] for i in new_indices]
    assignment = [0 if r["cohort"] == "legacy" else -1 for r in rows]
    for fold, (train, held) in enumerate(splitter.split(labels, labels, groups), 1):
        train_groups = {groups[int(i)] for i in train}
        held_groups = {groups[int(i)] for i in held}
        if train_groups & held_groups or not held_groups:
            raise ValueError("Group leakage or empty fold")
        if {labels[int(i)] for i in held} != set(LABELS):
            raise ValueError("All labels must occur in every held fold")
        for i in held:
            original_index = new_indices[int(i)]
            if assignment[original_index] != -1:
                raise ValueError("Duplicate held-fold membership")
            assignment[original_index] = fold
    if any(assignment[i] not in range(1, N_FOLDS + 1) for i in new_indices):
        raise ValueError("Missing held-fold assignment")
    return [dict(row, fold=fold) for row, fold in zip(rows, assignment, strict=True)]


def canonical_fit_hash(rows: list[dict]) -> str:
    # An unambiguous reproducible fitting-input identifier, without writing
    # a redundant copy of the source texts into experiment outputs.
    material = rows_csv(rows, ("id", "family_id", "gold", "text", "source", "cohort", "sample_weight"))
    return sha_bytes(material)


def json_bytes(data: dict) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False, sort_keys=False) + "\n").encode("utf-8")


def require_pins(output: Path, pins: dict, rows: list[dict]) -> None:
    manifest = output / "plan.json"
    csv_path = output / "plan.csv"
    selection_path = output / "selection_plan.csv"
    encoded = rows_csv(rows, PLAN_FIELDS)
    selection = rows_csv([r for r in rows if r["cohort"] in ("human_dev", "colloquial_train")], PLAN_FIELDS)
    expected = dict(pins, plan_sha256=sha_bytes(encoded), selection_plan_sha256=sha_bytes(selection))
    if output.exists():
        if not manifest.is_file() or not csv_path.is_file() or not selection_path.is_file():
            raise ValueError("Output already exists without a complete plan; choose a new path")
        if (json.loads(manifest.read_bytes()) != json.loads(json_bytes(expected))
                or csv_path.read_bytes() != encoded or selection_path.read_bytes() != selection):
            raise ValueError("Plan/provenance differs from existing checkpoints")
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".plan-", dir=output.parent) as temp:
        staged = Path(temp) / "result"
        staged.mkdir()
        (staged / "plan.json").write_bytes(json_bytes(expected))
        (staged / "plan.csv").write_bytes(encoded)
        (staged / "selection_plan.csv").write_bytes(selection)
        staged.rename(output)


def artifact_manifest(path: Path, metadata: dict) -> None:
    artifacts = {
        p.name: {"bytes": p.stat().st_size, "sha256": sha(p)}
        for p in sorted(path.iterdir())
        if p.is_file() and p.name != "manifest.json"
    }
    (path / "manifest.json").write_bytes(json_bytes(dict(metadata, artifacts=artifacts)))


def checked_checkpoint(path: Path, expect: dict) -> bool:
    if not path.exists():
        return False
    manifest = json.loads((path / "manifest.json").read_bytes())
    if any(manifest.get(key) != value for key, value in expect.items()):
        raise ValueError("Checkpoint is from another experiment, fold or input")
    actual_files = {p.name for p in path.iterdir() if p.is_file() and p.name != "manifest.json"}
    if actual_files != set(manifest["artifacts"]):
        raise ValueError("Checkpoint file inventory mismatch")
    for name, info in manifest["artifacts"].items():
        artifact = path / name
        if not artifact.is_file() or sha(artifact) != info["sha256"] or artifact.stat().st_size != info["bytes"]:
            raise ValueError(f"Corrupt checkpoint artifact: {name}")
    return True


def fit_export(train: list[dict], held: list[dict], core, dest: Path) -> dict:
    # Imports are behind the protocol gate in main(); tests/plan never fit.
    import numpy as np
    from scipy.sparse import hstack
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.feature_extraction.text import TfidfTransformer
    from sklearn.linear_model import LogisticRegression

    # Exact five-block design from recovered original trainer. No vocabulary,
    # IDF, coefficients or background statistics learned from held rows.
    dictionaries = list(zip(*(core.features(r["text"]) for r in train), strict=True))
    held_dicts = list(zip(*(core.features(r["text"]) for r in held), strict=True)) if held else []
    if len(dictionaries) != 5 or (held and len(held_dicts) != 5):
        raise ValueError("Expected five feature blocks")
    vectorizers, tfs, transformed, held_transformed = [], [], [], []
    for ix, block_rows in enumerate(dictionaries):
        df = Counter(key for row in block_rows for key in row)
        vectorizer = DictVectorizer()
        counts = vectorizer.fit_transform([{k: v for k, v in row.items() if df[k] >= 2} for row in block_rows])
        tf = TfidfTransformer(sublinear_tf=True)
        transformed.append(tf.fit_transform(counts))
        if held:
            held_transformed.append(tf.transform(vectorizer.transform(held_dicts[ix])))
        vectorizers.append(vectorizer)
        tfs.append(tf)
    X = hstack([x * s for x, s in zip(transformed, SCALES, strict=True)], format="csr")
    classifier = LogisticRegression(C=C, max_iter=500, tol=1e-5, random_state=SEED)
    classifier.fit(X, [r["gold"] for r in train], sample_weight=np.array([r["sample_weight"] for r in train]))
    if tuple(classifier.classes_) != LABELS or classifier.n_iter_.max() >= classifier.max_iter:
        raise ArithmeticError("Unexpected classifier classes or non-convergence")
    offset, blocks, means = 0, [], []
    for vectorizer, tf, transformer, scale in zip(vectorizers, tfs, transformed, SCALES, strict=True):
        keys = vectorizer.feature_names_
        co = classifier.coef_[:, offset:offset + len(keys)].T * scale
        offset += len(keys)
        blocks.append({"vocab": {
            key: [float(idf), *weights.tolist()]
            for key, idf, weights in zip(keys, tf.idf_, co, strict=True)
        }})
        # Equal fitting-row weights, matching original V4 SHAP reference.
        means.append(np.asarray(transformer.mean(axis=0)).ravel().tolist())
    payload = {
        "schema": "antive-id-v4.0",
        "intercept": classifier.intercept_.tolist(),
        "blocks": blocks,
        "labels": LABELS,
        "thresholds": THRESHOLDS,
    }
    model_path = dest / "model_v4c.json"
    model_path.write_bytes((json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8"))
    model_hash = sha(model_path)
    fit_hash = canonical_fit_hash(train)
    background_path = dest / "background_v4c.json"
    background_path.write_bytes(json_bytes({"model_sha256": model_hash, "fit_sha256": fit_hash, "n": len(train), "means": means}))
    loaded = core.load_model(str(model_path))
    if held:
        D = hstack([x * s for x, s in zip(held_transformed, SCALES, strict=True)], format="csr")
        score_rows, predictions = held, classifier.predict_proba(D)
    else:
        # Final candidate portability check uses only the fitting corpus.
        score_rows, predictions = train, classifier.predict_proba(X)
    maximum_delta = 0.0
    out_rows = []
    for row, expected in zip(score_rows, predictions, strict=True):
        actual = core.scores(row["text"], loaded)
        maximum_delta = max(maximum_delta, max(abs(float(a) - float(b)) for a, b in zip(actual, expected, strict=True)))
        if maximum_delta >= 1e-10:
            raise ArithmeticError("Portable runtime probability parity failed")
        top = max(range(3), key=lambda i: actual[i])
        thresholded = core.base.decide(actual, loaded["thresholds"])
        guarded = core.gate(thresholded, core.event(row["text"]))
        if held:
            out_rows.append(dict(
                row, top_label=LABELS[top], top_probability=actual[top],
                p_clarify=actual[0], p_expense=actual[1], p_purchase=actual[2],
                threshold_label=thresholded, v4_guard_label=guarded,
            ))
    if held:
        (dest / "predictions.csv").write_bytes(rows_csv(out_rows, PRED_FIELDS))
    core.load_model.cache_clear()
    return {
        "fit_n": len(train), "held_n": len(held), "fit_sha256": fit_hash,
        "fit_family_count": len({r["family_id"] for r in train}),
        "held_family_count": len({r["family_id"] for r in held}),
        "fit_labels": dict(Counter(r["gold"] for r in train)),
        "held_labels": dict(Counter(r["gold"] for r in held)),
        "iterations": classifier.n_iter_.tolist(),
        "features_per_block": [len(b["vocab"]) for b in blocks],
        "portable_parity_n": len(score_rows), "portable_max_probability_delta": maximum_delta,
        "model_background_bytes": model_path.stat().st_size + background_path.stat().st_size,
    }


def run_checkpoint(output: Path, rows: list[dict], core, protocol: dict, runtime_info: dict, experiment: str, fold: int | None):
    plan_hash = sha(output / "plan.csv")
    if fold is None:
        for i in range(1, N_FOLDS + 1):
            meta = {"experiment": experiment, "fold": i, "plan_sha256": plan_hash,
                    "protocol": protocol, "runtime": runtime_info}
            if not checked_checkpoint(output / "folds" / f"fold-{i}", meta):
                raise ValueError(f"Fold {i} has not completed")
        train, held = rows, []
        target = output / "candidate"
    else:
        train = [r for r in rows if r["fold"] != fold]
        held = [r for r in rows if r["fold"] == fold]
        if {r["family_id"] for r in train} & {r["family_id"] for r in held}:
            raise ValueError("Group leakage in fold")
        target = output / "folds" / f"fold-{fold}"
    meta = {"experiment": experiment, "fold": fold, "plan_sha256": plan_hash,
            "protocol": protocol, "runtime": runtime_info}
    if checked_checkpoint(target, meta):
        print(json.dumps(dict(meta, status="verified_cached")))
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".fit-", dir=target.parent) as temp:
        staged = Path(temp) / "result"
        staged.mkdir()
        report = fit_export(train, held, core, staged)
        # This manifest is the resume checkpoint, not the separate evaluator
        # manifest generated after committing the candidate/runtime together.
        ident = f"{experiment}-fold-{fold}" if fold is not None else f"{experiment}-final"
        def external_path(filename):
            path = target / filename
            return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else filename
        artifact_manifest(staged, dict(
            meta, **report, candidate_id=ident,
            model_path=external_path("model_v4c.json"),
            background_path=external_path("background_v4c.json"),
            model_bytes=report["model_background_bytes"],
        ))
        staged.rename(target)
    print(json.dumps(dict(meta, **report, status="completed")))


def e0_manifest(output: Path, runtime_info: dict, protocol: dict, runtime_root: Path) -> None:
    target = output / "baseline"
    meta = {"experiment": "E0", "fit_performed": False, "runtime": runtime_info, "protocol": protocol}
    if checked_checkpoint(target, meta):
        print(json.dumps(dict(meta, status="verified_cached")))
        return
    with tempfile.TemporaryDirectory(prefix=".baseline-", dir=output) as temp:
        staged = Path(temp) / "result"
        staged.mkdir()
        # The evaluator uses this exact V4fix runtime checkout, not a V4c
        # weight file and not a refitted E0.
        (staged / "baseline.json").write_bytes(json_bytes({
            "model_path": V4_MODEL, "background_path": V4_BACKGROUND,
            "model_sha256": sha(runtime_root / V4_MODEL),
            "background_sha256": sha(runtime_root / V4_BACKGROUND),
            "thresholds": THRESHOLDS, "http_runtime_commit": runtime_info["commit"],
        }))
        artifact_manifest(staged, meta)
        staged.rename(target)
    print(json.dumps(dict(meta, status="completed")))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", required=True, choices=("E0", "E1", "E2"))
    parser.add_argument("--stage", required=True, choices=("plan", "baseline", "fold", "final"))
    parser.add_argument("--fold", type=int, choices=range(1, N_FOLDS + 1))
    parser.add_argument("--runtime-root", required=True, type=Path)
    parser.add_argument("--runtime-commit", required=True)
    parser.add_argument("--protocol-sha", required=True)
    parser.add_argument("--protocol-commit", required=True)
    parser.add_argument("--human-dev-sha")
    parser.add_argument("--colloquial-sha")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if (args.stage == "fold") != (args.fold is not None):
        parser.error("--fold is required only for --stage fold")
    if args.experiment == "E0" and args.stage not in ("plan", "baseline"):
        parser.error("E0 must not be fitted")
    if args.experiment != "E0" and args.stage == "baseline":
        parser.error("Baseline stage is only E0")
    protocol = protocol_pin(args.protocol_sha, args.protocol_commit)
    runtime_root = args.runtime_root.resolve()
    runtime_info = runtime_pin(runtime_root, args.runtime_commit, args.experiment)
    output = args.output.resolve()
    if args.stage == "baseline":
        # E0 inference/identity can proceed independently of E1 data generation.
        output.mkdir(parents=True, exist_ok=True)
        e0_manifest(output, runtime_info, protocol, runtime_root)
        return
    if not args.human_dev_sha or not args.colloquial_sha:
        parser.error("Pinned human_dev and colloquial hashes are required for plan/fit")
    core = runtime(runtime_root)
    original = checked_csv(ORIGINAL, ORIGINAL_HASH)
    human = checked_csv(HUMAN_DEV, args.human_dev_sha)
    colloquial = checked_csv(COLLOQUIAL, args.colloquial_sha)
    rows = planned_rows(assemble(original, human, colloquial, core))
    import numpy as np
    import scipy
    import sklearn
    if (np.__version__, scipy.__version__, sklearn.__version__) != ("2.3.5", "1.17.0", "1.8.0"):
        raise ValueError("Use the recovered V4 dependency pins")
    pins = {
        "experiment": args.experiment, "protocol": protocol, "runtime": runtime_info,
        "recipe": RECIPE, "runner_sha256": sha(Path(__file__)), "source_hashes": {
            ORIGINAL: ORIGINAL_HASH, HUMAN_DEV: args.human_dev_sha, COLLOQUIAL: args.colloquial_sha,
        },
        "fit_n": len(rows), "fit_sha256": canonical_fit_hash(rows),
        "cohorts": dict(Counter(r["cohort"] for r in rows)),
        "labels": dict(Counter(r["gold"] for r in rows)),
        "family_count": len({r["family_id"] for r in rows}),
        "fold_counts": dict(sorted(Counter(r["fold"] for r in rows).items())),
        "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
        "sklearn": sklearn.__version__,
    }
    if args.stage == "plan":
        require_pins(output, pins, rows)
        print(json.dumps(dict(pins, plan_sha256=sha(output / "plan.csv"), selection_plan_sha256=sha(output / "selection_plan.csv"))))
    else:
        if not output.exists():
            raise ValueError("Create a pinned plan before baseline/fold/final")
        require_pins(output, pins, rows)
        run_checkpoint(output, rows, core, protocol, runtime_info, args.experiment, args.fold)


if __name__ == "__main__":
    main()
