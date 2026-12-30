"""Post-G1 reproduction of reviewer T3/T4 on exposed historical fixtures only."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
import argparse
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

import joblib
import numpy as np
import scipy
import sklearn
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, recall_score
from sklearn.model_selection import StratifiedKFold, StratifiedGroupKFold
from threadpoolctl import threadpool_info, threadpool_limits

ROOT=Path(__file__).resolve().parents[4]
ARCHIVE=ROOT/"research/v5/wip/archive/v4"
sys.path.insert(0,str(ARCHIVE))
from antive_intent.signals import features, event, gate
from antive_intent.v3 import intent as base

LABELS=("clarify","expense","purchase")
BLOCKS=("character","word","ordered_cue","context","event")
SCALES=(.70,.95,1.30,1.05,1.15)
SEED=1216
C=2.
THRESHOLDS={"expense":.55,"purchase":.70}
FEATURES={"char_word":(0,1),"all_five":(0,1,2,3,4),"handcrafted_only":(2,3,4)}

def summary(y,p):
    y=list(y);p=list(p)
    n=len(y)
    return {"n":n,"correct":sum(a==b for a,b in zip(y,p,strict=True)),
            "macro_f1":float(f1_score(y,p,labels=LABELS,average="macro",zero_division=0)),
            "recall":dict(zip(LABELS,recall_score(y,p,labels=LABELS,average=None,zero_division=0).tolist(),strict=True)),
            "false_expense":sum(a!="expense" and b=="expense" for a,b in zip(y,p,strict=True)),
            "nonexpense_n":sum(a!="expense" for a in y),
            "confusion":confusion_matrix(y,p,labels=LABELS).tolist()}

def fit_and_predict(rows, fv, train_idx, test_idx, cols):
    train=list(train_idx);test=list(test_idx)
    fit_groups={rows[i]["scenario"] for i in train};eval_groups={rows[i]["scenario"] for i in test}
    overlap=fit_groups & eval_groups
    normalized_fit={base.normalized(rows[i]["text"]) for i in train}
    normalized_test={base.normalized(rows[i]["text"]) for i in test}
    train_blocks=[];test_blocks=[];counts={}
    for j in cols:
        train_docs=[fv[i][j] for i in train]; test_docs=[fv[i][j] for i in test]
        freq=Counter(k for row in train_docs for k in row)
        v=DictVectorizer()
        raw=v.fit_transform([{k:x for k,x in row.items() if freq[k]>=2} for row in train_docs])
        tf=TfidfTransformer(sublinear_tf=True)
        X=tf.fit_transform(raw);D=tf.transform(v.transform(test_docs))
        train_blocks.append(X*SCALES[j]);test_blocks.append(D*SCALES[j]);counts[BLOCKS[j]]=X.shape[1]
    X=hstack(train_blocks,format="csr");D=hstack(test_blocks,format="csr")
    y=[rows[i]["label"] for i in train]; gold=[rows[i]["label"] for i in test]
    m=LogisticRegression(C=C,max_iter=500,tol=1e-5,random_state=SEED)
    m.fit(X,y)
    assert tuple(m.classes_)==LABELS
    probs=m.predict_proba(D);raw=[LABELS[k] for k in probs.argmax(axis=1)]
    threshold=[base.decide(list(p),THRESHOLDS) for p in probs]
    guarded=[gate(label,event(rows[i]["text"])) for i,label in zip(test,threshold,strict=True)]
    predictions=[{"id":rows[i]["id"],"scenario":rows[i]["scenario"],"gold":g,"raw":r,"threshold":h,"guarded":v}
                 for i,g,r,h,v in zip(test,gold,raw,threshold,guarded,strict=True)]
    return {"train_n":len(train),"test_n":len(test),"train_groups":len(fit_groups),
            "test_groups":len(eval_groups),"overlap_groups":len(overlap),
            "test_rows_in_train_scenario":sum(rows[i]["scenario"] in overlap for i in test),
            "normalized_overlap":len(normalized_fit & normalized_test),
            "iterations":m.n_iter_.tolist(),"converged":bool(m.n_iter_.max()<m.max_iter),"vocabulary_counts":counts,
            "raw":summary(gold,raw),"fixed_threshold":summary(gold,threshold),"fixed_threshold_v4_gate":summary(gold,guarded),
            "predictions":predictions}

def write(path,data):
    temp=path.with_suffix(".writing")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    temp.replace(path)

def run(out):
    source=ROOT/"research/intent-examples.csv"
    rows=list(csv.DictReader(source.open(encoding="utf-8",newline="")))
    assert len(rows)==750
    fv=[features(row["text"]) for row in rows]
    fit=[j for j,r in enumerate(rows) if r["split"]=="train"]
    test=[j for j,r in enumerate(rows) if r["split"]=="test"]
    assert len(fit)==500 and len(test)==150
    out.mkdir(parents=True,exist_ok=True)
    report={"scope":"Exposed historical synthetic development regression; not a locked holdout or population estimate",
            "source_sha256":sha256(source.read_bytes()).hexdigest(),"seed":SEED,"scales":dict(zip(BLOCKS,SCALES)),
            "requirements":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"sklearn":sklearn.__version__,"joblib":joblib.__version__},
            "t3":{},"t4":{}}
    with threadpool_limits(limits=1):
        for name, cols in FEATURES.items():
            path=out/f"t3_{name}.json"
            r=fit_and_predict(rows,fv,fit,test,cols)
            write(path,r);report["t3"][name]={k:v for k,v in r.items() if k!="predictions"}
            write(out/"summary.json",report)
            print("T3",name,"raw",r["raw"],"threshold+gate",r["fixed_threshold_v4_gate"]["macro_f1"],flush=True)
        y=[r["label"] for r in rows];g=[r["scenario"] for r in rows]
        for name,splits in [
            ("row_random",StratifiedKFold(n_splits=5,shuffle=True,random_state=SEED).split(rows,y)),
            ("recorded_scenario_group",StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED).split(rows,y,g))]:
            pred=[];folds=[]
            for k,(i,j) in enumerate(splits,1):
                r=fit_and_predict(rows,fv,i,j,FEATURES["char_word"])
                if name=="recorded_scenario_group": assert r["overlap_groups"]==0
                write(out/f"t4_{name}_fold{k}.json",r)
                folds.append({q:v for q,v in r.items() if q!="predictions"});pred.extend(r["predictions"])
                print("T4",name,k,"raw F1",r["raw"]["macro_f1"],"scenario overlap",r["overlap_groups"],flush=True)
            assert len(pred)==750==len({r["id"] for r in pred})
            report["t4"][name]={"oof":summary([r["gold"] for r in pred],[r["raw"] for r in pred]),
                "folds":folds,"overlap_scenario_test_rows":sum(f["test_rows_in_train_scenario"] for f in folds)}
            write(out/"summary.json",report)
        report["threadpools"]=threadpool_info()
        write(out/"summary.json",report)
    return report
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",required=True,type=Path)
    args=parser.parse_args();run(args.output_dir)
