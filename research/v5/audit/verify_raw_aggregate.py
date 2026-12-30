"""Independently recount primary raw aggregate and paired bootstrap from five complete OOF folds."""
import argparse,json,math
from pathlib import Path
import numpy as np
from research.v5.audit.verify_fold import LABELS,COST,TIE,group_hash,argmax,metrics_confusion
from research.v5.audit.verify_calibration import assert_eq,sha,read

def metrics(m):
    m=np.asarray(m,float);diag=np.diagonal(m,axis1=-2,axis2=-1);a=m.sum(axis=-1);p=m.sum(axis=-2);n=m.sum(axis=(-1,-2));
    div=lambda x,y:np.divide(x,y,out=np.zeros_like(x,dtype=float),where=y!=0)
    f1=div(2*diag,a+p);return dict(accuracy=div(diag.sum(axis=-1),n),macro_f1=f1.mean(axis=-1),mean_cost=div((m*np.asarray([[COST[x,y] for y in LABELS]for x in LABELS])).sum(axis=(-1,-2)),n),false_expense_rate=div(p[...,1]-diag[...,1],n-a[...,1]),precision=div(diag,p),recall=div(diag,a),f1=f1)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True);p.add_argument('--raw',type=Path,required=True);p.add_argument('--summary',type=Path);a=p.parse_args();plan=json.loads(a.plan.read_bytes());ids=set(plan['id_family']);groups=sorted(set(plan['id_family'].values()));g_index={g:i for i,g in enumerate(groups)};weights=np.random.default_rng(1216).multinomial(len(groups),np.repeat(1/len(groups),len(groups)),size=5000);all_rows={};hashes={'fold_plan.json':sha(a.plan)}
    systems=('B0','B1','B2','L1') if a.summary else ('L2','L3')
    for q in systems:
        rows=[]
        for fold in range(1,6):
            file=a.raw/q/f'outer_{fold}'/'outer_eval.jsonl';hashes[file.relative_to(a.raw).as_posix()]=sha(file);r=read(file);assert {x['id'] for x in r}==set(plan['outer'][fold-1]['eval_ids']);rows.extend(r)
        assert len(rows)==1500 and {x['id'] for x in rows}==ids;all_rows[q]=rows
    stages={}
    if a.summary:
        stages['B0_rules']=(all_rows['B0'],lambda x:x['prediction']);stages['B1_raw']=(all_rows['B1'],lambda x:LABELS[int(np.argmax(x['logits']))]);stages['B1_threshold']=(all_rows['B1'],lambda x:x['threshold_prediction']);stages['B1_v4_guard']=(all_rows['B1'],lambda x:x['prediction'])
        for q in ('B2','L1'):stages[q+'_raw']=(all_rows[q],argmax)
    else:
        for q in systems:stages[q+'_raw']=(all_rows[q],argmax)
    reports={};boots={}
    for stage,(rows,fn) in stages.items():
        mats=np.zeros((len(groups),3,3),int)
        for r in rows:assert plan['id_family'][r['id']]==r['family_id'];mats[g_index[r['family_id']],LABELS.index(r['gold']),LABELS.index(fn(r))]+=1
        mat=mats.sum(axis=0);h=metrics_confusion(mat.tolist());obs=metrics(mat);boot=metrics((weights@mats.reshape(len(groups),9)).reshape(-1,3,3));boots[stage]=boot
        reports[stage]={'confusion':h['confusion'],'n':h['n'],'correct':h['correct'],'false_expense':h['false_expense'],'nonexpense':h['nonexpense'],'point':{k:np.asarray(v).tolist() for k,v in obs.items()},'ci95':{k:np.quantile(v,[.025,.975],axis=0).tolist() for k,v in boot.items()}}
    if a.summary:
        ref=json.loads(a.summary.read_bytes());assert ref['source_sha256']==hashes and ref['n']==1500 and ref['n_families']==300
        for stage,r in reports.items():
            v=ref['systems'][stage]
            for k in ('confusion','n','correct','false_expense','nonexpense'):assert_eq(r[k],v[k])
            for k,val in r['point'].items():assert_eq(val,v['point'][k]);assert_eq(r['ci95'][k],v['cluster_ci95'][k])
        for name,metrics_ in ref['paired_deltas'].items():
            new,old=name.split('_minus_')
            for k,r in metrics_.items():assert_eq(reports[new]['point'][k]-reports[old]['point'][k],r['point']);assert_eq(np.quantile(boots[new][k]-boots[old][k],[.025,.975]).tolist(),r['cluster_ci95'])
    print(json.dumps(dict(systems=reports,summary_sha256=sha(a.summary) if a.summary else None,source_sha256=hashes,status='PASS'),indent=2,sort_keys=True))
if __name__=='__main__':main()
