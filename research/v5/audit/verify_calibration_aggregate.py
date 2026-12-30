"""Independent pooled, never pooled-fit, calibration metrics on five held-out folds."""
import argparse,json
from pathlib import Path
from random import Random
import numpy as np
from research.v5.audit.verify_calibration import (LABELS,CUT,read,sha,logits,probabilities,predict,matrix,hard,sufficient,summary,assert_eq)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--system',required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--reports',type=Path,required=True);p.add_argument('--aggregate',type=Path,required=True);p.add_argument('--raw-root',type=Path,required=True);a=p.parse_args()
    x=json.loads(a.aggregate.read_bytes());plan=json.loads(a.plan.read_bytes());assert x['system']==a.system and x['fold_plan_sha256']==sha(a.plan)
    all_ids=set();g0={};g1={};hard_stages={k:np.zeros((3,3),int) for k in ('raw','calibrated_raw','threshold')};grids={(p,e):np.zeros((3,3),int) for p in CUT for e in CUT}
    for f in range(1,6):
        part=plan['outer'][f-1];raw=a.raw_root/a.system/f'outer_{f}';report=json.loads((a.reports/a.system/f'outer_{f}.json').read_bytes());rows=read(raw/'outer_eval.jsonl');ids={r['id'] for r in rows};assert ids==set(part['eval_ids']) and not ids&all_ids;all_ids|=ids
        assert report['input_sha256']['outer_eval']==sha(raw/'outer_eval.jsonl') and report['input_sha256']['fold_plan']==sha(a.plan)
        t=report['temperature_fit_inner_only']['temperature'];sel=report['threshold_fit_inner_only']['selected'];pi,ei=sel['purchase'],sel['expense'];z,y=logits(rows);raw_p,_=probabilities(z,1);post,_=probabilities(z,t)
        v0=sufficient(z,y,1.);v1=sufficient(z,y,t,pi,ei)
        for idx,row in enumerate(rows):
            key=row['family_id'];g0.setdefault(key,np.zeros(42));g1.setdefault(key,np.zeros(42));g0[key]+=v0[idx];g1[key]+=v1[idx]
        hard_stages['raw']+=matrix(y,predict(raw_p));hard_stages['calibrated_raw']+=matrix(y,predict(post));hard_stages['threshold']+=matrix(y,predict(post,pi,ei))
        for k in grids:grids[k]+=matrix(y,predict(post,*k))
    assert all_ids==set(plan['id_family']) and len(all_ids)==x['n']==1500 and len(g0)==len(g1)==x['n_families']==300
    for stage,m in hard_stages.items():
        ref=x['hard_pre_guard'][stage];h=hard(m)
        for field in ('n','correct','macro_f1','mean_cost','confusion','coverage','false_expense','gold_non_expense','false_expense_rate'):assert_eq(h[field],ref[field])
        assert_eq(h['risk'],ref['selective_risk'])
    for row in x['risk_coverage_grid_descriptive']:
        h=hard(grids[(row['purchase'],row['expense'])]);
        for field in ('n','cost_total','mean_cost','macro_f1','coverage','risk','false_expense','gold_non_expense','false_expense_rate'):assert_eq(h[field],row[field])
    ordered=sorted(g0);v0=np.array([g0[k] for k in ordered]);v1=np.array([g1[k] for k in ordered]);
    for name,v in [('before',v0),('after',v1)]:
        s=v.sum(axis=0);sv=summary(s.reshape(1,-1));ref=x['calibration']['probability'][name]
        for key in ('nll','brier','ece'):assert_eq(float(sv[key][0]),ref[key])
        for i in range(10):
            bin_=ref['reliability'][i];count=int(s[3+3*i]);assert_eq(count,bin_['n']);assert_eq(float(s[4+3*i]/count) if count else None,bin_['mean_confidence']);assert_eq(float(s[5+3*i]/count) if count else None,bin_['empirical_accuracy'])
    rng=Random(1216);weights=np.zeros((5000,len(ordered)))
    for i in range(len(weights)):
        for _ in ordered:weights[i,rng.randrange(len(ordered))]+=1
    va,vb=summary(weights@v0),summary(weights@v1);ci=x['calibration']['paired_metrics'];bounds=lambda a:np.quantile(a[np.isfinite(a)],[.025,.975]).tolist() if np.isfinite(a).any() else None
    for k in va:
        ref=ci[k];assert_eq(bounds(va[k]),ref['before_ci95']);assert_eq(bounds(vb[k]),ref['after_ci95']);assert_eq(bounds(vb[k]-va[k]),ref['paired_delta_ci95'])
    for name in ('reliability','risk_coverage'):assert x['csv_sha256'][name]==sha(a.aggregate.with_name(a.aggregate.stem+f'.{name}.csv'))
    print(json.dumps(dict(system=a.system,aggregate_sha256=sha(a.aggregate),n=1500,families=300,folds=5,grid_cells=100,paired_interval_checks=21,raw=hard(hard_stages['raw']),threshold=hard(hard_stages['threshold']),nll=x['calibration']['paired_metrics']['nll'],ece=x['calibration']['paired_metrics']['ece'],status='PASS'),indent=2))
if __name__=='__main__':main()
