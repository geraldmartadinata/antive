"""READ-ONLY inference replay. No fit, external traffic or new holdout data."""
import csv
from collections import Counter
from datetime import date
from hashlib import sha256
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
import subprocess
from unittest.mock import patch

from fastapi.testclient import TestClient
from antive.ai import extract
from antive.ai.explain import antive_shap as shap
from antive.ai.ml import antive_intent as core
from antive.ai import currency_fx
from app import app
from research.fx_replay_reference import frozen_v4_fx

ROOT = Path(__file__).resolve().parents[3]
FILE = ROOT / 'research/intent-examples.csv'
LABELS = ('purchase','expense','clarify')
DAY = date(2026,12,26)
PROBES = {
    'sneakers': 'naksir sneakers 899k lagi flash sale',
    'serum': 'racun tiktok nih, serum 129k',
    'motor': 'nyicil motor 24 bulan 900rb per bulan',
    'helm': 'helm lunas lewat transfer sebesar 185 ribu',
    'dong': 'hitung dong',
    'jaket_dolar': 'mau beli jaket 50 dolar',
}

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def wilson(k, n, z=1.959963984540054):
    if not n: return None
    p = k / n
    den = 1+z*z/n
    mid = (p+z*z/(2*n))/den
    d = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,mid-d),min(1,mid+d)]

def summary(rows, key):
    count = Counter((x['gold'],x[key]) for x in rows if x[key] is not None)
    n = sum(count.values())
    nneg = sum(v for (gold,_),v in count.items() if gold!='expense')
    wrong = sum(v for (gold,pred),v in count.items() if gold!='expense' and pred=='expense')
    correct = sum(count[x,x] for x in LABELS)
    f1 = [2*count[x,x]/sum(count[x,y]+count[y,x] for y in LABELS) if sum(count[x,y]+count[y,x] for y in LABELS) else 0 for x in LABELS]
    return dict(n=n,correct=correct,accuracy=correct/n,accuracy_ci95=wilson(correct,n),macro_f1=sum(f1)/len(f1),wrong_expense=wrong,non_expense=nneg,wrong_expense_ci95=wilson(wrong,nneg),confusion=[[count[x,y] for y in LABELS] for x in LABELS])

def predict(client, text, case_id, gold=None):
    model = shap.model()
    raw_scores = core.scores(text, model)
    raw = model['labels'][max(range(len(raw_scores)),key=raw_scores.__getitem__)]
    threshold = core.base.decide(raw_scores,model['thresholds'])
    v4 = core.gate(threshold, core.event(text))
    direct = extract.predict_intent(text)['intent']
    trace = {}
    def observe(name, fn):
        def run(value):
            result = fn(value)
            trace[name]=result
            return result
        return run
    with (patch.object(extract,'predict_intent',observe('intent',extract.predict_intent)),patch.object(extract,'parse',observe('extract',extract.parse))):
        response = client.post('/api/parse',json={'text':text,'today':DAY.isoformat()})
    response.raise_for_status()
    payload=response.json(); d=payload['draft']; tr=trace.get('intent',{}); ex=trace.get('extract',{})
    assert d['intent']==payload['intent'] and d['requires_confirmation'] is True and d['transaction_written'] is False
    panel = (d.get('shap') or {}).get('decision',{}).get('final_intent')
    return dict(id=case_id,gold=gold,raw=raw,raw_scores=dict(zip(model['labels'],raw_scores)),threshold=threshold,v4=v4,guard_direct=direct,u1=tr.get('u1_intent'),u2=tr.get('u2_intent'),u3=tr.get('intent'),extract=ex.get('intent'),http=payload['intent'],panel=panel,fx_status=d.get('fx_status'),fx_reason=d.get('fx_reason'),model_reaches_http=bool(tr),item=d.get('item'),price=d.get('price'),http_reason=d.get('reason'),shap_additive_error=(d.get('shap') or {}).get('contrast',{}).get('additive_error'))

def run():
    with FILE.open(encoding='utf8',newline='') as f:
        all_rows=list(csv.DictReader(f))
    cases=[r for r in all_rows if r['split']=='test']; assert len(cases)==150
    with frozen_v4_fx(DAY), TestClient(app) as client:
        rows=[predict(client,r['text'],r['id'],r['label']) for r in cases]
        probes={key:predict(client,value,key) for key,value in PROBES.items() if key!='jaket_dolar'}
    # Fresh reference for FX diagnosis, separate from historically frozen fixture.
    with patch.object(currency_fx,'reference_day',lambda: DAY), TestClient(app) as client:
        probes['jaket_dolar']=predict(client,PROBES['jaket_dolar'],'jaket_dolar')
    blocks=Counter()
    for case in cases:
        classes=shap.class_explanations(case['text'],limit=1)
        target,foil=sorted(classes,key=lambda k:-classes[k]['softmax'])[:2]
        for key in shap.BLOCKS:
            blocks[key]+=abs(classes[target]['by_block'][key]-classes[foil]['by_block'][key])
    total=sum(blocks.values())
    shares={k:v/total for k,v in blocks.items()}
    stages={key:summary(rows,key) for key in ('raw','threshold','v4','guard_direct','u1','u2','u3','extract','http','panel')}
    lookup={x['id']:x['text'] for x in cases}
    mismatches=[{**r,'text':lookup[r['id']]} for r in rows if r['panel'] and r['panel']!=r['http']]
    fx_bypassed=[{**r,'text':lookup[r['id']]} for r in rows if r['fx_status']=='clarify']
    return dict(base_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),environment=dict(python=platform.python_version(),fastapi=version('fastapi'),httpx=version('httpx'),pydantic=version('pydantic')),fixture_sha256=digest(FILE),split_counts=dict(Counter(x['split'] for x in all_rows)),historical_fx_day=DAY.isoformat(),model_sha256=digest(core.MODEL),background_sha256=digest(shap.BACKGROUND),thresholds=shap.model()['thresholds'],stages=stages,shap_block_absolute_contrast_shares=shares,handcrafted_share=sum(shares[x] for x in ('ordered_cue','context','event')),probes=probes,panel_disagreements=mismatches,fx_held_cases=fx_bypassed,wilson_zero={str(n):wilson(0,n) for n in (48,80,100)},all_rows=rows)

if __name__=='__main__':
    print(json.dumps(run(),indent=2,ensure_ascii=False))
