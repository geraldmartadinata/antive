"""Independent recount of real HTTP fold report artifacts, never reruns inference."""
import argparse,csv,json,math,subprocess
from pathlib import Path
from collections import Counter
from random import Random
from functools import lru_cache
import numpy as np
from research.v5.audit.verify_calibration import LABELS,COST,sha,read,logits,probabilities,predict,matrix,hard,assert_eq

STAGES=('raw','threshold','v4_guard','u1','u2','u3','extract','draft','http')

@lru_cache(maxsize=8)
def bootstrap_weights(n):
    rng=Random(1216);weights=np.zeros((5000,n))
    for i in range(len(weights)):
        for _ in range(n):weights[i,rng.randrange(n)]+=1
    return weights

def bootstrap(rows,stage):
    by_family={}
    for r in rows:
        m=by_family.setdefault(r['family_id'],np.zeros(9));v=r['stages'][stage]
        if v is not None:m[3*LABELS.index(r['gold'])+LABELS.index(v)]+=1
    groups=list(by_family.values());weights=bootstrap_weights(len(groups))
    samples=(weights@np.array(groups)).reshape((-1,3,3));n=samples.sum(axis=(1,2)); tp=np.diagonal(samples,axis1=1,axis2=2);true=samples.sum(axis=2);pred=samples.sum(axis=1);den=true+pred
    div=lambda a,b:np.divide(a,b,out=np.full_like(a,np.nan,dtype=float),where=b!=0)
    f1=div(2*tp,den);covered=pred[:,:2].sum(axis=1)
    metrics={'macro_f1':np.where(n>0,np.nan_to_num(f1).mean(axis=1),np.nan),'mean_cost':div((samples*COST).sum(axis=(1,2)),n),'coverage':div(covered,n),'selective_risk':div(covered-tp[:,0]-tp[:,1],covered)}
    for i,k in enumerate(LABELS):metrics[k+'_precision']=div(tp[:,i],pred[:,i]);metrics[k+'_recall']=div(tp[:,i],true[:,i]);metrics[k+'_f1']=f1[:,i]
    return {k:np.quantile(v[np.isfinite(v)],[.025,.975]).tolist() if np.isfinite(v).any() else None for k,v in metrics.items()}

def confusion(rows,stage):
    m=np.zeros((3,3),int)
    for r in rows:
        v=r['stages'][stage]
        if v is not None:m[LABELS.index(r['gold']),LABELS.index(v)]+=1
    return m

def audit_stage(rows,stage,ref):
    h=hard(confusion(rows,stage));
    for k in ('n','correct','macro_f1','false_expense','gold_non_expense','confusion','mean_cost','coverage','false_expense_rate'):assert_eq(h[k],ref[k])
    assert_eq(h['risk'],ref['selective_risk']);assert_eq(ref['n_bypassed'],len(rows)-h['n']);m=np.asarray(h['confusion'])
    for i,k in enumerate(LABELS):
        tp=m[i,i];cg=m[i].sum();cp=m[:,i].sum();r=ref['per_class'][k]
        for field,num,den in [('precision',tp,cp),('recall',tp,cg),('f1',2*tp,cg+cp)]:assert_eq(num/den if den else None,r[field]['value'])
    # Recount independent 5000-family bootstrap CIs; same sorted-by-report-order family bucket semantics.
    ci=bootstrap(rows,stage)
    for k in ('macro_f1','mean_cost','coverage','selective_risk'):assert_eq(ci[k],ref[k+'_ci95'])
    for label in LABELS:
        for field in ('precision','recall','f1'):assert_eq(ci[label+'_'+field],ref['per_class'][label][field]['ci95'])
    return h

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--corpus',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--report',type=Path,action='append',required=True);p.add_argument('--raw-a1',type=Path,required=True);p.add_argument('--raw-a2',type=Path,required=True);p.add_argument('--calib',type=Path,required=True);p.add_argument('--source-repo',type=Path,required=True);a=p.parse_args();gold={r['id']:r for r in csv.DictReader(a.corpus.open(encoding='utf8'))};plan=json.loads(a.plan.read_bytes());all_rows={};reports=[];source_checks=set()
    for path in a.report:
        assert sha(path)==path.with_suffix('.sha256').read_text().strip();d=json.loads(path.read_bytes());ident=d['identity'];q,f=ident['system'],ident['fold'];rows=d['rows'];part=plan['outer'][f-1]
        assert ident['corpus_sha256']==sha(a.corpus) and ident['plan_sha256']==sha(a.plan) and len(rows)==ident['n_eval']==300 and len({r['family_id'] for r in rows})==60
        assert Counter(r['id'] for r in rows)==Counter(part['eval_ids'])
        src=ident['source_commit']
        for file,digest in ident['common_code_sha256'].items():
            key=(src,file,digest)
            if key not in source_checks:
                payload=subprocess.check_output(['git','-C',str(a.source_repo),'show',f'{src}:{file}']);assert __import__('hashlib').sha256(payload).hexdigest()==digest
                source_checks.add(key)
        raw_base=a.raw_a2 if q in ('L2','L3') else a.raw_a1;folder=raw_base/q/f'outer_{f}';assert sha(folder/'complete.json')==ident['checkpoint_sha256'];raw={r['id']:r for r in read(folder/'outer_eval.jsonl')};assert set(raw)=={r['id'] for r in rows}
        if q=='B1':
            expected={k:{'raw':max(('clarify','expense','purchase'),key=lambda name:v['logits'][v['labels'].index(name)]),'threshold':v['threshold_prediction']} for k,v in raw.items()}
            assert ident['baseline_commit']=='65cabdb553c9c162741453dcf3ae2f29c1e6fa25'
        else:
            calpath=a.calib/q/f'outer_{f}.json';cal=json.loads(calpath.read_bytes());assert sha(calpath)==ident['calibration']['report_sha256'];exp=json.loads(calpath.with_suffix('.export.json').read_bytes());assert exp['scaled_model_sha256']==ident['calibration']['model_sha256'] and exp['scaled_background_sha256']==ident['calibration']['background_sha256']
            expected={r['id']:{'raw':r['stages']['calibrated_raw'],'threshold':r['stages']['threshold']} for r in cal['outer_eval_predictions']}
        for r in rows:
            g=gold[r['id']];assert g['label']==r['gold']==raw[r['id']]['gold'] and g['family_id']==r['family_id']==raw[r['id']]['family_id'] and g['slice']==r['slice']
            assert r['family_id'] not in part['train_families'] and g['split']=='train'
            if r['oof_compare'] is not None:
                assert r['oof_compare']['raw_match']==(r['stages']['raw']==expected[r['id']]['raw']) and r['oof_compare']['threshold_match']==(r['stages']['threshold']==expected[r['id']]['threshold'])
            assert r['shap_additivity_ok']==(r['shap_additive_error'] is not None and 0<=r['shap_additive_error']<=1e-10)
            error=None
            if r['stages']['http']!=r['gold']:
                error='raw' if r['model_scored'] else 'bypass';previous=None
                for stage in STAGES:
                    value=r['stages'][stage]
                    if previous==r['gold'] and value!=r['gold']:error=stage
                    previous=value
            assert r['error_stage']==error
        computed={stage:audit_stage(rows,stage,d['summary']['stages'][stage]) for stage in STAGES}
        for before,after in zip(STAGES,STAGES[1:]):
            pairs=[r for r in rows if r['stages'][before] is not None and r['stages'][after] is not None];transition=dict(n_comparable=len(pairs),correct_to_wrong=sum(r['stages'][before]==r['gold'] and r['stages'][after]!=r['gold'] for r in pairs),wrong_to_correct=sum(r['stages'][before]!=r['gold'] and r['stages'][after]==r['gold'] for r in pairs),n_changed=sum(r['stages'][before]!=r['stages'][after] for r in pairs));assert transition==d['summary']['transitions'][before+'->'+after]
        assert dict(Counter(r['error_stage'] for r in rows if r['error_stage']))==d['summary']['error_stage_counts']
        scored=[r for r in rows if r['model_scored']];checked=[r for r in rows if r['oof_compare'] is not None];sh=d['summary']['shap'];assert sh['n_model_scored']==len(scored) and sh['n_present']==sum(r['shap_present'] for r in scored) and sh['n_additive']==sum(r['shap_additivity_ok'] for r in scored) and sh['n_final_matches_http']==sum(r['shap_final_matches_http'] for r in scored) and sh['mismatch_ids']==[r['id'] for r in scored if not (r['shap_additivity_ok'] and r['shap_final_matches_http'])]
        assert_eq(sh['max_additive_error'],max((r['shap_additive_error'] for r in scored if r['shap_additive_error'] is not None),default=None));par=d['summary']['oof_parity'];assert par['n_comparable']==len(checked) and par['n_bypassed']==len(rows)-len(scored) and par['n_fx_transformed']==sum(r['model_scored'] and r['fx_status']!='none' for r in rows)
        drift=[r['id'] for r in checked if not(r['oof_compare']['raw_match'] and r['oof_compare']['threshold_match']) or r['oof_compare']['confidence_delta'] is None or r['oof_compare']['confidence_delta']>1e-8];assert par['drift_ids']==drift
        assert_eq(par['max_confidence_delta'],max((r['oof_compare']['confidence_delta'] for r in checked if r['oof_compare']['confidence_delta'] is not None),default=None))
        all_rows.setdefault(q,[]).extend(rows)
        reports.append(dict(system=q,fold=f,report_sha256=sha(path),n=len(rows),stage_metrics=computed,shap_counts=sh,oof_parity=par,transitions=d['summary']['transitions']))
    pooled={}
    for q,rs in all_rows.items():
        ids=[r['id'] for r in rs];assert len(set(ids))==len(ids)
        if len(ids)==1500:assert set(ids)==set(plan['id_family'])
        pooled[q]={'n':len(rs),'n_families':len({r['family_id'] for r in rs}),'complete_five_folds':len(ids)==1500,'stages':{s:hard(confusion(rs,s)) for s in STAGES},'shap_final_matches':sum(r['shap_final_matches_http'] for r in rs),'shap_model_scored':sum(r['model_scored'] for r in rs),'transitions':{before+'->'+after:{'correct_to_wrong':sum(r['stages'][before]==r['gold'] and r['stages'][after] not in (r['gold'],None) for r in rs),'wrong_to_correct':sum(r['stages'][after]==r['gold'] and r['stages'][before] not in (r['gold'],None) for r in rs)} for before,after in zip(STAGES,STAGES[1:])},'http_macro_f1_ci95':bootstrap(rs,'http')['macro_f1']}
    print(json.dumps(dict(plan_sha256=sha(a.plan),checked_common_code_digests=len(source_checks),fold_reports=reports,pooled=pooled,status='PASS',scope='Independent recount of recorded HTTP row evidence; no fresh inference and no locked data. SHAP error/label check values from reported rows, not recomputed from absent contributions.'),indent=2,sort_keys=True))

if __name__=='__main__':main()
