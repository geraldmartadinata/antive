"""Independently reproduce pooled HTTP points and paired family confidence intervals."""
import argparse,json
from pathlib import Path
import numpy as np
from research.v5.audit.verify_http import audit_stage,bootstrap_weights,confusion,sha,assert_eq,LABELS,COST

def stats(m):
    tp=np.diagonal(m,axis1=-2,axis2=-1); gold=m.sum(axis=-1); pred=m.sum(axis=-2); n=gold.sum(axis=-1)
    div=lambda a,b:np.divide(a,b,out=np.full_like(a,np.nan,dtype=float),where=b!=0)
    f1=np.nan_to_num(div(2*tp,gold+pred)).mean(axis=-1)
    recall=div(tp,gold)
    return {'macro_f1':f1,'accuracy':div(tp.sum(axis=-1),n),'mean_cost':div((m*COST).sum(axis=(-2,-1)),n),'false_expense_rate':div(pred[...,1]-tp[...,1],n-gold[...,1]),**{label+'_recall':recall[...,i] for i,label in enumerate(LABELS)}}

def main():
    if not __debug__:raise RuntimeError("Evidence checks require Python assertions enabled; do not run with -O")
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);a=p.parse_args()
    report=a.root/'pooled_http.json';assert sha(report)==report.with_suffix('.sha256').read_text().strip();ref=json.loads(report.read_bytes())
    rows={};points={};sim={}
    for q in ('B1','B2','L1','L2','L3'):
        all_rows=[]
        for f in range(1,6):
            path=a.root/q/f'outer_{f}.json';assert sha(path)==path.with_suffix('.sha256').read_text().strip()==ref['fold_sha256'][q][str(f)]
            all_rows.extend(json.loads(path.read_bytes())['rows'])
        all_rows.sort(key=lambda r:r['id']); assert len({r['id'] for r in all_rows})==1500
        rows[q]=[(r['id'],r['gold'],r['family_id']) for r in all_rows];assert rows[q]==rows['B1']
        audit_stage(all_rows,'http',ref['pooled_http'][q])
        by={}
        for r in all_rows:
            m=by.setdefault(r['family_id'],np.zeros((3,3)));m[LABELS.index(r['gold']),LABELS.index(r['stages']['http'])]+=1
        assert len(by)==300; mats=np.array(list(by.values()))
        points[q]=stats(mats.sum(axis=0));sim[q]=stats((bootstrap_weights(300)@mats.reshape(300,9)).reshape(-1,3,3))
    d={}
    for q in ('B2','L1','L2','L3'):
        d[q]={}
        for k in points[q]:
            before,after=float(points['B1'][k]),float(points[q][k]);delta=after-before
            s=sim[q][k]-sim['B1'][k];ci=np.quantile(s[np.isfinite(s)],[.025,.975]).tolist()
            actual=ref['paired_vs_B1'][q]['metrics'][k];assert_eq(before,actual['B1']);assert_eq(after,actual['candidate']);assert_eq(delta,actual['candidate_minus_B1']);assert_eq(ci,actual['paired_ci95'])
            d[q][k]={'delta':delta,'ci95':ci}
    print(json.dumps({'status':'PASS','pooled_sha256':sha(report),'paired_checks':28,'pooled_checks':5,'n_per_system':1500,'families':300,'paired':d},indent=2))
if __name__=='__main__':main()
