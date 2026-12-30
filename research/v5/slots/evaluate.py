"""Evaluate development-only explicit slot extraction. Run from repo root."""
import argparse
import csv
from collections import defaultdict
from datetime import date
import hashlib
import json
from math import sqrt
from pathlib import Path
from fastapi.testclient import TestClient
from app import app
from antive.ai.extract import fields_only
from antive.ai.currency_fx import inspect_fx
from research.fx_replay_reference import frozen_v4_fx
from .generate import KEYS, TARGET

DAY = date(2026,12,20)
RAW = dict(zip(KEYS,('item','price_idr','method','term_months','interest_pct','dp_idr','fees_oneoff_idr','installment_idr','recurring_idr'),strict=True))

def normalized(key, value):
    if value is None or value == '':
        return None
    if key in ('item','method'):
        return str(value).casefold().strip()
    return float(value) if key=='interest' else int(value)

def slot_status(want, got):
    if want == got:
        return 'exact' if want is not None else 'correct_empty'
    return 'wrong' if got is not None else 'empty'

def wilson(k,n):
    if not n: return None
    z=1.959963984540054; p=k/n; h=z/(1+z*z/n)*sqrt(p*(1-p)/n+z*z/(4*n*n))
    c=(p+z*z/(2*n))/(1+z*z/n)
    return [round(max(0,c-h),6),round(min(1,c+h),6)]

def summarize(records):
    grouped=defaultdict(list)
    for r in records:
        for key,test in r['slots'].items():
            for scope in ('ALL',r['slice']):
                grouped[(scope,key)].append(test)
    result={}
    for (scope,key),pairs in grouped.items():
        n=len(pairs); positive=[v for v in pairs if v['gold'] is not None]
        pos=len(positive); exact=sum(v['status']=='exact' for v in positive)
        wrong=sum(v['status']=='wrong' for v in pairs); empty=sum(v['status']=='empty' for v in pairs)
        correct_empty=sum(v['status']=='correct_empty' for v in pairs)
        result.setdefault(scope,{})[key]=dict(n=n,positive_n=pos,exact=exact,correct_empty=correct_empty,empty=empty,wrong=wrong,
            positive_exact_rate=round(exact/pos,6) if pos else None,positive_exact_ci95=wilson(exact,pos),
            wrong_rate=round(wrong/n,6),wrong_ci95=wilson(wrong,n))
    return result

def run(source=TARGET):
    with source.open(encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
    if len(rows)<150 or len({r['id'] for r in rows})!=len(rows): raise ValueError('malformed dev fixture')
    raw_records=[]; http_records=[]
    with frozen_v4_fx(DAY),TestClient(app) as client:
        for row in rows:
            s=row['text']; gold={k:normalized(k,row[k]) for k in KEYS}
            fx=inspect_fx(s)
            normalized_text=(s[:fx['start']]+f"Rp{fx['quote']['idr']}"+s[fx['end']:]) if fx['status']=='ok' else s
            f=fields_only(normalized_text)
            raw={k:f[internal]['value'] if f[internal]['status']=='known' else None for k,internal in RAW.items()}
            response=client.post('/api/parse',json={'text':s,'today':DAY.isoformat()})
            response.raise_for_status()
            d=response.json()['draft']
            if not d.get('requires_confirmation') or d.get('transaction_written') is not False: raise AssertionError(row['id'])
            terms=d.get('installment') or {}; costs=d.get('costs') or {}
            http=dict(item=d['item'],price=d['price'],method=d['payment_method'],months=terms.get('months'),
                      dp=costs.get('down_payment_idr'),fees=costs.get('one_off_fees_idr'),
                      payment=terms.get('payment'),recurring=costs.get('recurring_idr'))
            # Interest is field-only: there is no interest output in the current HTTP DTO.
            for dst, got in [(raw_records,raw),(http_records,http)]:
                scores={}
                for k,v in got.items():
                    v=normalized(k,v); want=gold[k]
                    scores[k]=dict(gold=want,observed=v,status=slot_status(want,v))
                dst.append(dict(id=row['id'],slice=row['slice'],slots=scores))
    return dict(dataset_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),n=len(rows),set='synthetic development, not holdout',
                fx_replay_day=DAY.isoformat(),raw_summary=summarize(raw_records),http_summary=summarize(http_records),
                raw=raw_records,http=http_records,unexposed_http_fields=['interest'])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,default=TARGET);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args(); r=run(args.input);args.output.write_text(json.dumps(r,separators=(",",":"),ensure_ascii=False)+'\n',encoding='utf-8')
    for layer in ('raw_summary','http_summary'):
        print(layer)
        for k,v in r[layer]['ALL'].items(): print(k,v['positive_n'],v['exact'],v['empty'],v['wrong'],v['correct_empty'])
if __name__=='__main__': main()
