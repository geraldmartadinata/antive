"""Independent archive-row, nested family split and ablation interval verifier."""
import argparse,csv,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from research.v5.audit.verify_fold import verify_plan,verify_checkpoint,argmax,group_hash,LABELS
from research.v5.audit.verify_calibration import sha,read,assert_eq

def metrics(m):
    tp=np.diagonal(m,axis1=-2,axis2=-1);gold=m.sum(axis=-1);pred=m.sum(axis=-2);n=gold.sum(axis=-1)
    div=lambda a,b:np.divide(a,b,out=np.zeros_like(a,dtype=float),where=b!=0)
    f1=div(2*tp,gold+pred);r=div(tp,gold);fe=pred[...,1]-tp[...,1]
    return {'macro_f1':f1.mean(axis=-1),'accuracy':div(tp.sum(axis=-1),n),'false_expense_count':fe,'false_expense_rate':div(fe,n-gold[...,1]),'coverage':div(pred[...,1]+pred[...,2],n),**{'recall_'+label:r[...,i] for i,label in enumerate(LABELS)}}

def main():
    if not __debug__:raise RuntimeError("Evidence checks require Python assertions enabled; do not run with -O")
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('repo','raw-root','ablation-root','report'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();ref=json.loads(a.report.read_bytes());assert ref['status']=='COMPLETE' and not ref['missing_checkpoints'];corpus=a.repo/'research/v5/data/intent_corpus.csv';protocol=a.repo/'docs/ai/EVAL_PROTOCOL.md';gold={r['id']:r for r in csv.DictReader(corpus.open(encoding='utf8'))}
    plans={k:json.loads((a.ablation_root/'plans'/f'{k}.json').read_bytes()) for k in ('base','LC10','LC25','LC50')};ph={k:sha(a.ablation_root/'plans'/f'{k}.json') for k in plans};base=plans['base'];verify_plan(base,gold)
    for index,part in enumerate(base['outer']):
        old=set()
        for key,n in [('LC10',120),('LC25',300),('LC50',600)]:
            plan=plans[key];x=plan['outer'][index];train=set(x['train_ids']);ev=set(x['eval_ids']);assert plan['base_plan_sha256']==ph['base'] and ev==set(part['eval_ids']) and old<=train<=set(part['train_ids']) and len(train)==n and not train&ev
            old=train
            groups={gold[i]['family_id'] for i in train};assert len(groups)==n//5 and groups==set(x['train_families']) and group_hash(groups)==x['train_group_sha256']
            assert not groups&set(x['eval_families']) and Counter(i for s in x['inner'] for i in s['eval_ids'])==Counter(x['train_ids'])
            for s in x['inner']:
                tr,te=set(s['train_ids']),set(s['eval_ids']);assert not tr&te and tr|te==train
                gf=lambda ids:{gold[i]['family_id'] for i in ids}
                assert not gf(tr)&gf(te) and gf(tr)==set(s['train_families']) and gf(te)==set(s['eval_families'])
    grouping=defaultdict(list)
    for i,f in base['id_family'].items():grouping[f].append(i)
    families=sorted(grouping);strata={k:[] for k in LABELS}
    for index,f in enumerate(families):
        labels={gold[i]['label'] for i in grouping[f]};assert len(labels)==1;strata[next(iter(labels))].append(index)
    rng=np.random.default_rng(20261230);weights=np.zeros((5000,len(families)),dtype=int)
    for idx in strata.values():
        weights[:,idx]=rng.multinomial(len(idx),np.repeat(1/len(idx),len(idx)),size=5000)
    points={};boot={};hashes={};checks=0
    expected={'L1','L2','L3','LC10','LC25','LC50','LC100',*(f'{a}_{b}' for a in ('only','drop') for b in ('word','character','sequence','context','event'))}
    assert set(ref['systems'])==expected
    for system in sorted(expected):
        if system=='LC100':continue
        root=a.raw_root if system=='L1' else a.ablation_root;key=system if system in ('LC10','LC25','LC50') else 'base';plan=plans[key]
        pred={};hashes[system]=[]
        for f in range(1,6):
            folder=root/system/f'outer_{f}'
            actual=verify_checkpoint(folder,plan,gold,ph[key],a.repo,sha(corpus),sha(protocol))
            marker=actual['marker_sha256'];assert marker==ref['folds'][system][f-1]['checkpoint_sha256'];hashes[system].append(marker)
            for row in read(folder/'outer_eval.jsonl'):
                assert row['id'] not in pred;pred[row['id']]=argmax(row)
        assert set(pred)==set(base['id_family'])
        mats=np.zeros((300,3,3),dtype=int)
        for i,f in enumerate(families):
            for ident in grouping[f]:mats[i,LABELS.index(gold[ident]['label']),LABELS.index(pred[ident])]+=1
        cm=mats.sum(axis=0);assert cm.tolist()==ref['systems'][system]['confusion_matrix']
        points[system]=metrics(cm);boot[system]=metrics((weights@mats.reshape(300,9)).reshape(-1,3,3))
    points['LC100']=points['L1'];boot['LC100']=boot['L1'];assert ref['systems']['LC100']==ref['systems']['L1']
    for system,r in ref['systems'].items():
        for k,val in points[system].items():
            assert_eq(float(val),r['metrics'][k]['estimate']);assert_eq(np.quantile(boot[system][k],[.025,.975]).tolist(),r['metrics'][k]['ci95'])
            assert_eq(float(val-points['L1'][k]),r['delta_vs_reference'][k]['estimate']);assert_eq(np.quantile(boot[system][k]-boot['L1'][k],[.025,.975]).tolist(),r['delta_vs_reference'][k]['ci95']);checks+=2
    print(json.dumps({'status':'PASS','n':1500,'families':300,'systems':len(expected),'raw_variant_folds':75,'reference_folds':5,'interval_checks':checks,'report_sha256':sha(a.report),'marker_sha256':hashes,'nested_lc':True},indent=2))
if __name__=='__main__':main()
