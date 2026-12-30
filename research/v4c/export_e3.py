"""Derive the one predeclared E3 candidate from the verified E1 full export.

No training, reserialization of model weights, human_val, private OOF rows, or
network. Exact byte reversal demonstrates only the two threshold values and
the SHAP hash binding change. The parent model and all fitted values remain.
"""
import argparse
import copy
import gzip
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCE = {
    "model_v4c.json": "330ec584ebdd6b5e6844c0be2e3f94cf0527424c9d7c483df609f966e4dba349",
    "background_v4c.json": "9bdaf0f7afd6ba1252f63621f7c3171c1f1d5247eda6824ce71c62131193b09f",
    "manifest.json": "d653c5c75fb0018a6e1154db41168b9a49265796ea70f0a863b8780a6d293067",
}
PROTOCOL = "42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12"
SELECTION = "075ec56be7764d37e41396c0281e31ad35c2576108f75d414edead5212388aaa"
SELECTION_GZIP = "ba50512947b043170268ff7d235c108a221e5d35278243adacbf6149de9f29fd"
PARENT_ARTIFACT_COMMIT = "9139adc8"
OLD = b'"thresholds":{"expense":0.55,"purchase":0.7}'
NEW = b'"thresholds":{"expense":0.6,"purchase":0.5}'
THRESHOLDS = {"expense": .60, "purchase": .50}


def digest(raw):
    return sha256(raw).hexdigest()


def parse(raw):
    def no_duplicates(pairs):
        result = {}
        for k,v in pairs:
            if k in result:
                raise ValueError("Duplicate JSON key")
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=no_duplicates,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Nonfinite JSON value")))


def single_replace(raw, old, new):
    if raw.count(old) != 1 or new in raw:
        raise ValueError("Unexpected source byte pattern")
    result = raw.replace(old, new, 1)
    if result.count(new) != 1 or result.replace(new, old, 1) != raw:
        raise ArithmeticError("Byte-level inverse mismatch")
    return result


def selection_report(archive):
    if digest(archive) != SELECTION_GZIP:
        raise ValueError("Selection archive hash mismatch")
    raw = gzip.decompress(archive)
    if digest(raw) != SELECTION:
        raise ValueError("Selection report hash mismatch")
    report = parse(raw)
    if (report["experiment"] != "E3" or report["parent_experiment"] != "E1"
            or report["parent_choice"]["selected_parent"] != "E1"
            or report["protocol_sha256"] != PROTOCOL
            or report["stage"] != "threshold_selection_grouped_http_oof"
            or report["temperature"] != 1 or report["n"] != 707
            or report["status"] != "SELECTED_DEVELOPMENT_ONLY"
            or report["selected"]["thresholds"] != THRESHOLDS
            or report["selected"]["false_expense"] > report["e0"]["false_expense"]
            or not report["selected"]["feasible"] or len(report["grid"]) != 441):
        raise ValueError("Not the pinned threshold-only E3 selection")
    return report


def derive(source, selection_archive):
    report = selection_report(selection_archive)
    original = {name: (source/name).read_bytes() for name in SOURCE}
    if any(digest(raw) != SOURCE[name] for name,raw in original.items()):
        raise ValueError("Not the three pinned E1 full artifacts")
    old_model = parse(original["model_v4c.json"])
    old_bg = parse(original["background_v4c.json"])
    parent = parse(original["manifest.json"])
    if (old_model["thresholds"] != {"expense": .55, "purchase": .70}
            or old_model["labels"] != ["clarify","expense","purchase"]
            or old_bg["model_sha256"] != SOURCE["model_v4c.json"]
            or parent["experiment"] != "E1" or parent["fold"] is not None
            or parent["protocol"]["sha256"] != PROTOCOL
            or parent["fit_n"] != 4796):
        raise ValueError("Source model or provenance incompatible")
    for filename in ("model_v4c.json","background_v4c.json"):
        if parent["artifacts"][filename] != {"sha256": SOURCE[filename], "bytes": len(original[filename])}:
            raise ValueError("Parent manifest artifact identity mismatch")
    new_model_raw = single_replace(original["model_v4c.json"], OLD, NEW)
    new_model_sha = digest(new_model_raw)
    new_model = parse(new_model_raw)
    new_bg_raw = single_replace(original["background_v4c.json"],
                                SOURCE["model_v4c.json"].encode(),new_model_sha.encode())
    new_bg = parse(new_bg_raw)
    # The equality checks include every feature name, IDF, coefficient, intercept,
    # original data-fit digest and all SHAP means, not just a sampled comparison.
    model_other_equal = {k:v for k,v in old_model.items() if k!="thresholds"} == {k:v for k,v in new_model.items() if k!="thresholds"}
    bg_other_equal = {k:v for k,v in old_bg.items() if k!="model_sha256"} == {k:v for k,v in new_bg.items() if k!="model_sha256"}
    if not (model_other_equal and bg_other_equal and new_model["thresholds"] == THRESHOLDS
            and new_bg["model_sha256"] == new_model_sha):
        raise ArithmeticError("Unexpected coefficient, vocabulary, mean or metadata change")
    manifest = copy.deepcopy(parent)
    files = {"model_v4c.json": new_model_raw, "background_v4c.json": new_bg_raw}
    total = sum(map(len,files.values()))
    manifest.update(experiment="E3",candidate_id="E3-final",model_background_bytes=total,
                    model_path="research/v4c/results/E3/candidate/model_v4c.json",
                    background_path="research/v4c/results/E3/candidate/background_v4c.json",
                    model_bytes=total,artifacts={name:{"bytes":len(raw),"sha256":digest(raw)}
                                                for name,raw in sorted(files.items())})
    manifest["derived_from"]={"experiment":"E1", "artifact_commit": PARENT_ARTIFACT_COMMIT,
                              "sha256":SOURCE, "fit_reused":True,
                              "note":"Training metadata inherited verbatim from E1; no fit occurred in E3."}
    manifest["threshold_selection"]={"report_sha256":SELECTION,"gzip_sha256":SELECTION_GZIP,
                                      "protocol_sha256":PROTOCOL,"n":report["n"],
                                      "fold_plan_sha256":report["fold_plan_sha256"],
                                      "oof_predictions_sha256":report["predictions_sha256"],
                                      "temperature":1,"thresholds":THRESHOLDS,
                                      "direct_oof_parity":"pending external A5 receipt"}
    manifest["strict_diff"]={"model_byte_inverse_exact":True,"background_byte_inverse_exact":True,
                             "model_values_except_thresholds_equal":model_other_equal,
                             "background_values_except_model_sha256_equal":bg_other_equal,
                             "features_per_block":[len(b["vocab"]) for b in new_model["blocks"]],
                             "changed_fields":["thresholds.expense","thresholds.purchase","background.model_sha256"],
                             "new_fit":False}
    files["manifest.json"]=(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    return files, manifest


def write(files, output, archive):
    output.mkdir(parents=True,exist_ok=False)
    for name,raw in files.items():
        (output/name).write_bytes(raw)
    archive.parent.mkdir(parents=True,exist_ok=True)
    # Deterministic, ordinary ZIP; only model weights, means, and manifest.
    with ZipFile(archive,"x",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name in sorted(files):
            info = ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr=0o100600 << 16
            z.writestr(info,files[name],compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert sorted(z.namelist())==sorted(files)
        assert all(z.read(name)==raw for name,raw in files.items())


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--selection-gzip",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--archive",type=Path,required=True)
    args=parser.parse_args(argv)
    files,manifest=derive(args.source,args.selection_gzip.read_bytes())
    write(files,args.output,args.archive)
    result={"sha256":{k:digest(v) for k,v in files.items()},
            "bytes":{k:len(v) for k,v in files.items()},"strict_diff":manifest["strict_diff"],
            "archive_sha256":digest(args.archive.read_bytes()),"archive_bytes":args.archive.stat().st_size,
            "members":sorted(files)}
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
