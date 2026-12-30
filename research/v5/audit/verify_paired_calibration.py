"""Recount calibration comparisons using independent paired family arrays."""
import argparse,json
from pathlib import Path
import numpy as np
from research.v5.audit.verify_http_pooled import stats
from research.v5.audit.verify_http import audit_stage,bootstrap_weights,read,sha,assert_eq,LABELS

def main():
    if not __debug__:raise RuntimeError("Evidence checks require Python assertions enabled; do not run with -O")
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('raw-a1','raw-a2','calib','report','plan'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();ref=json.loads(a.report.read_bytes());plan=json.loads(a.plan.read_bytes());assert sha(a.plan)==ref['fold_plan_sha256']
    rows={};points={};boot={}
    for q in ('B0','B1','B2','L1','L2','L3'):
        rs=[];root=a.raw_a2 if q in ('L2','L3') else a.raw_a1
        for f in range(1,6):
            path=root/q/f'outer_{f}'/'outer_eval.jsonl';raw=read(path)
            if q in ('B0','B1'):
                for r in raw:
                    stages={'raw':r['prediction']} if q=='B0' else {'raw':r['labels'][int(np.argmax(r['logits']))],'threshold':r['threshold_prediction'],'v4_guard':r['prediction']}
                    rs.append({**r,'stages':stages})
            else:
                r=json.loads((a.calib/q/f'outer_{f}.json').read_bytes());assert r['input_sha256']['outer_eval']==sha(path);rs.extend(r['outer_eval_predictions'])
        rs.sort(key=lambda r:r['id']); assert len(rs)==1500
        rows[q]=[(r['id'],r['gold'],r['family_id']) for r in rs];assert rows[q]==rows['B0']
        for stage in rs[0]['stages']:
            by={}
            for r in rs:
                m=by.setdefault(r['family_id'],np.zeros((3,3)));m[LABELS.index(r['gold']),LABELS.index(r['stages'][stage])]+=1
            assert len(by)==300;mats=np.array(list(by.values()))
            points[q,stage]=stats(mats.sum(axis=0));boot[q,stage]=stats((bootstrap_weights(300)@mats.reshape(300,9)).reshape(-1,3,3))
            name='B0_rules_only' if q=='B0' else f'{q}_{stage}'
            if name in ref['baseline_development']:audit_stage(rs,stage,ref['baseline_development'][name])
    checks=0
    for key,stages in ref['comparisons'].items():
        new,old=key.split('_minus_')
        for stage,reported in stages.items():
            for metric,v in reported.items():
                if metric in ('n','bootstrap'):continue
                delta=points[new,stage][metric]-points[old,stage][metric];sample=boot[new,stage][metric]-boot[old,stage][metric]
                assert_eq(float(delta),v['delta_v5_minus_v4']);assert_eq(np.quantile(sample[np.isfinite(sample)],[.025,.975]).tolist(),v['ci95']);checks+=1
    print(json.dumps({'status':'PASS','sha256':sha(a.report),'paired_interval_checks':checks,'n':1500,'families':300},indent=2))
if __name__=='__main__':main()
