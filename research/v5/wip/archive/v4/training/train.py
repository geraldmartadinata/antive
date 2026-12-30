"""Deterministic training, development comparison and portable JSON export."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
import csv, json, sys, platform, hashlib, itertools
from pathlib import Path
from collections import Counter
from functools import partial
from tempfile import TemporaryDirectory
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression
import scipy, sklearn
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from antive_intent.v3 import intent as base
from antive_intent.signals import features,event,gate
LABELS=base.LABELS

def read(name):
    with (ROOT/name).open(encoding='utf8',newline='') as f: return list(csv.DictReader(f))

def extra(name):
    data=[]
    for raw in (ROOT/name).read_text(encoding="utf8").strip().splitlines():
        segment,group,*examples=raw.split("|")
        assert segment in ('student','worker') and len(examples)==3
        for label,text in zip(("purchase","expense","clarify"),examples,strict=True):
            data.append(dict(id=segment+'-'+group+'-'+label,group=group,source="ID_"+segment,label=label,text=text))
    return data

def write_csv(path,rows):
    with path.open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def score(y,p):
    m=np.bincount(y*3+p,minlength=9).reshape(3,3)
    tp=m.diagonal()
    pred=m.sum(axis=0)
    actual=m.sum(axis=1)
    n=len(y)
    fp=int(pred[1]-tp[1])
    return dict(n=n,macro_f1=round(float((2*tp/np.maximum(1,actual+pred)).mean()),6),
                accuracy=round(float(tp.sum()/n),6),wrong_expense=fp,nonexpense=int(n-actual[1]),
                fpr=round(float(fp/(n-actual[1])),6),recall=round(float(tp[1]/actual[1]),6),
                confusion=m.tolist())

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def train(dest):
    dest.mkdir(exist_ok=True,parents=True)
    fit=read('v3_train.csv')+extra('extra_train.psv')
    dev=read('v3_dev.csv')+extra('extra_dev.psv')
    seen={base.normalized(r['text']) for r in fit}
    assert not seen.intersection(base.normalized(r['text']) for r in dev)
    assert len(seen)==len(fit)
    write_csv(dest/'fit.csv',fit)
    write_csv(dest/'development.csv',dev)
    yt=[r["label"] for r in fit]
    y=np.array([LABELS.index(r["label"]) for r in dev])
    orig=np.array([LABELS.index(base.predict_intent(r["text"])) for r in dev])
    facts=[event(r["text"]) for r in dev]
    gate_map=np.array([[LABELS.index(gate(l,f)) for l in LABELS] for f in facts])
    ix={'all':np.arange(len(y)),'legacy_dev':np.arange(len(y)-60),
        **{s:np.array([j for j,r in enumerate(dev) if r['source']==s]) for s in ('ID_student','ID_worker')}}
    def evaluate(pred):
        return {key:score(y[i],pred[i]) for key,i in ix.items()}
    def rank(d):
        subsets=[d[k] for k in ('legacy_dev','ID_student','ID_worker')]
        worst=max(t["fpr"] for t in subsets)
        floor=min(t["recall"] for t in subsets)
        return (worst<=.05 and floor>=.7, round(.50*d['legacy_dev']['macro_f1']+.25*(d['ID_student']['macro_f1']+d['ID_worker']['macro_f1'])-.55*worst-.15*max(0,.75-floor),8),-worst,floor)
    tf=[];dt=[];tr=[];dv=[]
    a=list(zip(*(features(r['text']) for r in fit)))
    b=list(zip(*(features(r['text']) for r in dev)))
    for train_rows,dev_rows in zip(a,b,strict=True):
        c=Counter(k for row in train_rows for k in row)
        v=DictVectorizer()
        u=v.fit_transform([{k:value for k,value in row.items() if c[k]>=2} for row in train_rows])
        t=TfidfTransformer(sublinear_tf=True)
        tr.append(t.fit_transform(u))
        dv.append(t.transform(v.transform(dev_rows)))
        tf.append(t)
        dt.append(v)
    best=None
    runs=[]
    for scales in [(.55,.90,1.25,.85,1.45),(.55,.7,.95,.55,2.05),(.7,.95,1.3,1.05,1.15)]:
        X=hstack([x*s for x,s in zip(tr,scales)],format='csr')
        D=hstack([x*s for x,s in zip(dv,scales)],format='csr')
        for C in (2.,6.):
            model=LogisticRegression(C=C,max_iter=500,tol=1e-5,random_state=1216)
            model.fit(X,yt,sample_weight=np.array([3.0 if r['source'].startswith('ID_') else 1.0 for r in fit]))
            assert tuple(model.classes_)==LABELS and model.n_iter_.max()<model.max_iter
            p=model.predict_proba(D)
            for ex,pu in itertools.product((.55,.65,.72,.80,.85),(.4,.5,.6,.7)):
                raw=p.argmax(axis=1)
                raw[((raw==1)&(p[:,1]<ex))|((raw==2)&(p[:,2]<pu))]=0
                guarded=gate_map[np.arange(len(y)),raw]
                d=evaluate(guarded)
                rating=rank(d)
                row=dict(scales=scales,C=C,expense=ex,purchase=pu,eligible=rating[0],objective=rating[1],f1=d["all"]["macro_f1"],fp=d["all"]["wrong_expense"],recall=d["all"]["recall"])
                runs.append(row)
                if best is None or rating>best[0]:
                    best=(rating,row,model,p.copy(),guarded.copy(),raw.copy())
    _,cfg,model,expected,pred,raw=best
    write_csv(dest/'grid.csv',runs)
    blocks=[]
    offset=0
    for j,s in enumerate(cfg['scales']):
        keys=dt[j].feature_names_
        co=model.coef_[:,offset:offset+len(keys)].T*s
        offset+=len(keys)
        blocks.append({"vocab":{k:[float(idf),*w.tolist()] for k,idf,w in zip(keys,tf[j].idf_,co,strict=True)}})
    payload=dict(schema="antive-id-v4.0",intercept=model.intercept_.tolist(),blocks=blocks,labels=LABELS,
                 thresholds={k:cfg[k] for k in ("expense","purchase")})
    path=dest/'model_v4.json'
    path.write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
    report=dict(train_rows=len(fit),fit_by_source=dict(Counter(r["source"] for r in fit)),
            dev_rows=len(dev),legacy_v3=evaluate(orig),legacy_v3_event_guard=evaluate(gate_map[np.arange(len(y)),orig]),
            v4_before_guard=evaluate(raw),v4=evaluate(pred),config=cfg,
            model_sha256=sha(path),grid_size=len(runs),numpy=np.__version__,sklearn=sklearn.__version__,scipy=scipy.__version__,python=platform.python_version())
    (dest/'dev_metrics.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    write_csv(dest/'predictions_dev.csv',[dict(**row,v3=LABELS[r],before_guard=LABELS[b],candidate=LABELS[t])
                for row,r,b,t in zip(dev,orig,raw,pred,strict=True)])
    print(json.dumps({k:report[k] for k in ('config','v4','model_sha256')}))
    from antive_intent import load_model,scores
    frozen=load_model(str(path))
    for rec,prob,t in zip(dev,expected,pred,strict=True):
        actual=scores(rec['text'],frozen)
        assert max(abs(i-j) for i,j in zip(actual,prob))<1e-10
        assert gate(base.decide(actual,frozen['thresholds']),event(rec['text']))==LABELS[t]
    print("Runtime parity: %d/%d"% (len(dev),len(dev)))

if __name__=='__main__':
    import argparse
    args=argparse.ArgumentParser()
    args.add_argument('new_output',type=Path,help="New empty directory; never overwrites frozen files.")
    output=args.parse_args().new_output.resolve()
    if output.exists(): raise SystemExit("Specify a new output directory.")
    train(output)
