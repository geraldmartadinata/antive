"""Generate a portable evaluation manifest for a pinned V4c model checkpoint."""
import argparse
import json
from pathlib import Path

from research.v4c import evaluate_locked as e
from research.v4c.runtime import checked_model

SOURCE_PINS=("research/v4c/runtime.py","research/v4c/evaluate_locked.py",
             "antive/ai/ml/antive_intent/signals.py","antive/ai/ml/antive_intent/__init__.py",
             "antive/ai/explain/antive_shap.py","antive/ai/explain/contrast.py",
             "antive/ai/extract.py","antive/ai/drafts.py","antive/ai/web.py")


def create(root,model,background,candidate,extra=()):
    if model==background:
        raise ValueError("Distinct model/background necessary")
    paths=sorted(set(SOURCE_PINS+(model,background,*extra)))
    refs={p:e.digest(e.artifact_path(root,p)) for p in paths}
    checked_model(json.loads((root/model).read_bytes()),json.loads((root/background).read_bytes()),refs[model])
    return {"candidate_id":candidate,"model_path":model,"background_path":background,
            "model_bytes":[model,background],"artifacts":[{"path":p,"sha256":refs[p]} for p in paths]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",required=True)
    p.add_argument("--background",required=True)
    p.add_argument("--candidate-id",required=True)
    p.add_argument("--pin",action="append",default=[],help="Additional relative protocol/training files")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    e.atomic_write(a.output,create(e.ROOT,a.model,a.background,a.candidate_id,a.pin))


if __name__=="__main__":
    main()
