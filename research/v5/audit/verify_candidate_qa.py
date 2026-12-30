"""Recount archived open regression, SHAP markers and operational latency."""
import argparse,csv,gzip,hashlib,json,math,random,statistics
from pathlib import Path
from collections import Counter
import numpy as np
from research.v5.audit.verify_http import audit_stage,bootstrap_weights,sha,assert_eq,LABELS
from research.v5.audit.verify_http_pooled import stats

SETS={'old150':('research/intent-examples.csv','split','test','label','scenario',150),
'recovered466':('research/v5/wip/archive/v4/training/development.csv',None,None,'label','group',466),
'u3_120':('research/v5/wip/archive/replay/experiments/u3/blind3/intent.jsonl',None,None,'intent','contrast',120),
'new_dev150':('research/v5/data/intent_corpus.csv','split','dev','label','family_id',150)}
def wilson(k,n,z=1.96):
    p=k/n;c=(p+z*z/(2*n))/(1+z*z/n);h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [max(0,c-h),min(1,c+h)]
def descriptive(xs):
    mean=statistics.mean(xs);h=1.96*statistics.stdev(xs)/math.sqrt(len(xs));return {'n':len(xs),'mean':mean,'ci95':[mean-h,mean+h]}
def compare(a,b):
    for k,v in a.items():assert_eq(v,b[k])
def proportion(k,n):return {'n':n,'count':k,'proportion':k/n,'wilson_ci95':wilson(k,n)}
def timing(xs):
    rank=lambda x,q:sorted(x)[math.ceil(q*len(x))-1]
    rng=random.Random(1216); rep=[rank(rng.choices(xs,k=len(xs)),.95) for _ in range(1000)]
    return {'n':len(xs),'p50_ms':rank(xs,.5),'p95_ms':rank(xs,.95),'max_ms':max(xs),'p95_bootstrap_ci95_ms':[rank(rep,.025),rank(rep,.975)],'bootstrap_resamples':1000,'bootstrap_seed':1216}
def main():
    if not __debug__:raise RuntimeError("Evidence checks require Python assertions enabled; do not run with -O")
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('root','report-dir','candidate'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();d=a.report_dir;summary=json.loads((d/'open_regression_summary.json').read_bytes());full=gzip.decompress((d/'open_regression.json.gz').read_bytes());meta=summary['full_report'];assert sha(d/'open_regression.json.gz')==meta['sha256'] and len(full)==meta['uncompressed_bytes'] and hashlib.sha256(full).hexdigest()==meta['uncompressed_sha256'];reg=json.loads(full)
    qa=json.loads((d/'candidate_audit.json').read_bytes());model=a.candidate/'model_v5.json';bg=a.candidate/'background_v5.json';assert sha(model)==reg['candidate_model_sha256']==summary['candidate_model_sha256']==qa['candidate']['model_sha256']
    assert sha(bg)==qa['candidate']['model_files'][1]['sha256'];assert model.stat().st_size+bg.stat().st_size==qa['candidate']['total_model_bytes']
    assert sha(a.root/'research/v5/shap/audit_candidate.py')==qa['audit_source_sha256']
    assert sha(a.root/'research/v5/shap/perturbation_v4.py')==qa['template_source_sha256']
    results={};paired_checks=0
    for key,spec in SETS.items():
        source,filter_key,val,label,family,n=spec;path=a.root/source;assert sha(path)==reg['source_hashes'][key]
        expected=[json.loads(x) for x in path.read_bytes().splitlines()] if key=='u3_120' else list(csv.DictReader(path.open(encoding='utf8')))
        expected=[(r['id'],r[label],r[family]) for r in expected if not filter_key or r[filter_key]==val]
        report=reg['set_reports'][key];points={};boots={}
        for name in ('v4','v5'):
            rows=report['rows_'+name];assert len(rows)==n and [(r['id'],r['gold'],r['family_id']) for r in rows]==expected
            v=report[name];audit_stage(rows,'http',v);fe=[r['id'] for r in rows if r['gold']!='expense' and r['stages']['http']=='expense'];assert fe==v['false_expense_ids'];assert_eq(wilson(len(fe),v['gold_non_expense'],1.959963984540054),v['false_expense_ci95_wilson'])
            scored=[r for r in rows if r['model_scored']];exposed=[r for r in scored if r['shap_present']]
            sh={'model_scored':len(scored),'present':len(exposed),'additive':sum(r['shap_additive'] is True for r in exposed),'matching':sum(r['shap_label_matches'] is True for r in exposed),'bypasses':len(rows)-len(scored),'max_error':max((r['shap_error'] for r in exposed if r['shap_error'] is not None),default=None)};assert sh==v['shap']
            by={}
            for r in rows:
                m=by.setdefault(r['family_id'],np.zeros((3,3)));m[LABELS.index(r['gold']),LABELS.index(r['stages']['http'])]+=1
            mats=np.array(list(by.values()));points[name]=stats(mats.sum(axis=0));boots[name]=stats((bootstrap_weights(len(by))@mats.reshape(len(by),9)).reshape(-1,3,3))
        for k,r in report['paired'].items():
            if k in ('n','bootstrap'):continue
            delta=points['v5'][k]-points['v4'][k];sample=boots['v5'][k]-boots['v4'][k];assert_eq(float(delta),r['delta_v5_minus_v4']);assert_eq(np.quantile(sample[np.isfinite(sample)],[.025,.975]).tolist(),r['ci95']);paired_checks+=1
        result={'n':n,'nonexpense':report['v5']['gold_non_expense'],'v4_fe':report['v4']['false_expense'],'v5_fe':report['v5']['false_expense'],'v4_f1':report['v4']['macro_f1'],'v5_f1':report['v5']['macro_f1'],'shap':report['v5']['shap'],'new_false_expense_ids':sorted(set(report['v5']['false_expense_ids'])-set(report['v4']['false_expense_ids']))}
        assert result['new_false_expense_ids']==report['new_false_expense_ids'];assert (result['v5_fe']<=result['v4_fe'])==report['false_expense_no_increase']
        assert (result['shap']['model_scored']==result['shap']['present']==result['shap']['additive']==result['shap']['matching'])==report['shap_pass'];results[key]=result
    assert all(v['v5_fe']<=v['v4_fe'] for v in results.values())==reg['all_sets_false_expense_no_increase']==summary['all_sets_false_expense_no_increase']
    bench=list(csv.DictReader((d/'candidate_benchmark.csv').open()));assert len(bench)==250 and len({(r['case'],r['repeat']) for r in bench})==250
    for k,v in [('predictor','predictor_ms'),('local_http','local_http_ms')]:compare(timing([float(r[v]) for r in bench]),qa['benchmark'][k])
    pairs=list(csv.DictReader((d/'candidate_pairs.csv').open()));assert len(pairs)==200
    for kind in ('item','amount','negation','time'):
        rs=[r for r in pairs if r['kind']==kind];assert len(rs)==50
        for r in rs:
            assert_eq(abs(float(r['base_margin'])-float(r['altered_margin'])),float(r['abs_margin_delta']))
            assert int(r['raw_label_change'])==(r['raw_base']!=r['raw_altered']) and int(r['draft_label_change'])==(r['draft_base']!=r['draft_altered'])
        for k in ('abs_margin_delta','group_phi_l1'):compare(descriptive([float(r[k]) for r in rs]),qa['stability'][kind][k])
        for k in ('raw_label','draft_label'):compare(proportion(sum(int(r[k+'_change']) for r in rs),50),qa['stability'][kind][k+'_changes'])
    deletions=list(csv.DictReader((d/'candidate_deletion.csv').open()));assert len(deletions)==50
    for r in deletions:assert_eq(float(r['max_phi_deletion_drop'])-float(r['uniform_other_deletion_mean_drop']),float(r['paired_drop_difference']))
    for key,col in [('top_drop','max_phi_deletion_drop'),('random_other_drop','uniform_other_deletion_mean_drop'),('paired_difference','paired_drop_difference')]:compare(descriptive([float(r[col]) for r in deletions]),qa['deletion'][key])
    compare(proportion(sum(float(r['paired_drop_difference'])>0 for r in deletions),50),qa['deletion']['top_outperformed_random'])
    print(json.dumps({'status':'PASS_RECOUNT','release_false_expense_gate':reg['all_sets_false_expense_no_increase'],'regression_rows':results,'paired_checks':paired_checks,'candidate_audit_sha256':sha(d/'candidate_audit.json'),'regression_gzip_sha256':sha(d/'open_regression.json.gz'),'latency_n':250,'predictor_p95_ms':qa['benchmark']['predictor']['p95_ms'],'local_http_p95_ms':qa['benchmark']['local_http']['p95_ms'],'model_bytes':qa['candidate']['total_model_bytes'],'candidate_shap_operational':qa['http_shap_parity'],'note':'Recount recorded rows/latencies, no fresh inference. All failure rows retained; no locked data.'},indent=2))
if __name__=='__main__':main()
