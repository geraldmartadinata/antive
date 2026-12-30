"""Raw OOF paired-cluster metrics for M2.2 (no fitting).

Every system must predict the identical held-out IDs. Bootstrap one set of
family multiplicities and reuse it across systems; no paraphrase row-level
resampling. Stratify by gold label for homogeneous-family V5 corpus.
"""
from __future__ import annotations
from collections import defaultdict
import numpy as np

LABELS=("clarify","expense","purchase")
INDEX={label:i for i,label in enumerate(LABELS)}
DEFAULT_SEED=20261230
DEFAULT_BOOTSTRAPS=5000

def _ratio(n,d):
    return np.divide(n,d,out=np.zeros_like(n,dtype=np.float64),where=d>0)

def _metrics(cm):
    cm=np.asarray(cm,dtype=np.int64)
    diagonal=np.diagonal(cm,axis1=-2,axis2=-1)
    rows=cm.sum(axis=-1)
    cols=cm.sum(axis=-2)
    total=cm.sum(axis=(-2,-1))
    f1=_ratio(2*diagonal,rows+cols)
    recall=_ratio(diagonal,rows)
    nonexpense=rows[...,0]+rows[...,2]
    false=cm[...,0,1]+cm[...,2,1]
    result={"macro_f1":f1.mean(axis=-1),"accuracy":_ratio(diagonal.sum(axis=-1),total),
            "false_expense_count":false,"false_expense_rate":_ratio(false,nonexpense),
            "coverage":_ratio(cols[...,1]+cols[...,2],total)}
    result.update({f"recall_{label}":recall[...,i] for i,label in enumerate(LABELS)})
    return result

def paired_report(rows, predictions, reference="L1", seed=DEFAULT_SEED, n_boot=DEFAULT_BOOTSTRAPS):
    """rows has id,family_id,label; predictions maps system -> {id: label}."""
    if len({r["id"] for r in rows})!=len(rows) or not rows:
        raise ValueError("Need nonempty distinct held-out IDs")
    if reference not in predictions:
        raise ValueError(f"Reference not predicted: {reference}")
    if n_boot<100:
        raise ValueError("At least 100 replicates (production default 5000)")
    ids={r["id"] for r in rows}
    for system,p in predictions.items():
        if set(p)!=ids or set(p.values())-set(LABELS):
            raise ValueError(f"{system}: unmatched or invalid predictions")
    grouped=defaultdict(list)
    for row in rows:
        if row["label"] not in INDEX or not row["family_id"]:
            raise ValueError("Unknown gold label or empty family")
        grouped[row["family_id"]].append(row)
    families=sorted(grouped)
    strata={label:[] for label in LABELS}
    for i,fid in enumerate(families):
        gold={r["label"] for r in grouped[fid]}
        if len(gold)!=1:
            raise ValueError("Expected single-label family; change protocol before mixed-family input")
        strata[next(iter(gold))].append(i)
    if any(len(v)<2 for v in strata.values()):
        raise ValueError("At least two families per class needed for stratified bootstrap")
    rng=np.random.default_rng(seed)
    weights=np.zeros((n_boot,len(families)),dtype=np.int64)
    for indices in strata.values():
        n=len(indices)
        weights[:,indices]=rng.multinomial(n,np.full(n,1/n),size=n_boot)
    samples={}; records={}
    for system,p in predictions.items():
        family_cm=np.zeros((len(families),3,3),dtype=np.int64)
        for i,fid in enumerate(families):
            for r in grouped[fid]:
                family_cm[i,INDEX[r["label"]],INDEX[p[r["id"]]]]+=1
        point_cm=family_cm.sum(axis=0)
        point=_metrics(point_cm)
        boot_cm=(weights@family_cm.reshape(len(families),9)).reshape(n_boot,3,3)
        samples[system]=_metrics(boot_cm)
        records[system]={"confusion_matrix":point_cm.tolist(),"metrics":{key:{
            "estimate":float(value),
            "ci95":np.percentile(samples[system][key],[2.5,97.5]).tolist()
        } for key,value in point.items()}}
    for system,record in records.items():
        reference_record=records[reference]["metrics"]
        record["delta_vs_reference"]={key:{
            "estimate":record["metrics"][key]["estimate"]-reference_record[key]["estimate"],
            "ci95":np.percentile(samples[system][key]-samples[reference][key],[2.5,97.5]).tolist()
        } for key in record["metrics"]}
    return {"n":len(rows),"n_families":len(families),
            "families_by_gold":{key:len(v) for key,v in strata.items()},
            "label_order":list(LABELS),"n_bootstrap":n_boot,"seed":seed,
            "bootstrap":"paired percentile; cluster multiplicities sampled within single-label family strata",
            "reference":reference,"systems":records}

def selftest():
    rows=[{"id":f"{label}-{i}-{j}","family_id":f"{label}-{i}","label":label}
          for label in LABELS for i in range(2) for j in range(2)]
    perfect={r["id"]:r["label"] for r in rows}
    wrong={key:("expense" if val=="clarify" else val) for key,val in perfect.items()}
    report=paired_report(rows,{"L1":perfect,"test":wrong},n_boot=100)
    assert report["n"]==12 and report["n_families"]==6
    assert report["systems"]["L1"]["metrics"]["macro_f1"]["estimate"]==1
    assert report["systems"]["test"]["metrics"]["false_expense_count"]["estimate"]==4
    assert report["systems"]["test"]["metrics"]["false_expense_rate"]["estimate"]==.5
    d=report["systems"]["test"]["delta_vs_reference"]["macro_f1"]
    assert d["ci95"][0]==d["estimate"]==d["ci95"][1]
    assert paired_report(rows,{"L1":perfect,"test":wrong},n_boot=100)==report
    try:
        paired_report(rows,{"L1":perfect,"missing":{k:v for k,v in wrong.items() if k!=rows[0]["id"]}},n_boot=100)
    except ValueError: pass
    else: raise AssertionError("Missing IDs must fail")
    print("PASS paired family bootstrap structural tests (toy predictions; no model trained)")

if __name__=="__main__":selftest()
