"""Recount final crossfit calibration and verify exact portable candidate bytes."""
import argparse,csv,hashlib,json,math,zipfile,subprocess
from pathlib import Path
from collections import Counter
from random import Random
import numpy as np
from research.v5.audit.verify_calibration import sha,read,assert_eq,logits,probabilities,predict,matrix,hard,optimal_t,grid,sufficient,summary,TIES
from research.v5.audit.verify_fold import group_hash
from research.v5.audit.verify_http import audit_stage,LABELS

def restore_assembled(source,destination):
    manifest=json.loads((source/'assembled_raw.manifest.json').read_bytes());archive=source/'assembled_raw.zip'
    expected={'background_raw.json','complete.json','config.json','dev_raw.jsonl','final_plan.json','full_train_oof.jsonl','model_raw.json'}
    assert archive.stat().st_size==manifest['archive_bytes']<50_000_000 and sha(archive)==manifest['archive_sha256'] and set(manifest['members'])==expected
    destination.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist())==len(expected) and set(z.namelist())==expected
        for name in expected:
            info=z.getinfo(name);meta=manifest['members'][name];assert info.file_size==meta['bytes']<50_000_000;payload=z.read(name)
            assert hashlib.sha256(payload).hexdigest()==meta['sha256'];(destination/name).write_bytes(payload)
    for k in range(1,6):
        folder=source/f'crossfit_{k}';dest=destination/f'crossfit_{k}';dest.mkdir()
        for name in ('complete.json','config.json','final_oof.jsonl'):(dest/name).write_bytes((folder/name).read_bytes())
    return manifest['archive_sha256']

def check_final(raw,report_root,candidate,corpus,system,c):
    report=json.loads((report_root/'final_export_report.json').read_bytes());path=report_root/'full_train_calibration.json';cal=json.loads(path.read_bytes());plan=json.loads((raw/'final_plan.json').read_bytes());marker=json.loads((raw/'complete.json').read_bytes());identity=marker['identity']
    assert report['raw_complete_sha256']==sha(raw/'complete.json') and report['raw_identity']==identity and report['raw_files']==marker['files'] and report['calibration_report_sha256']==sha(path)
    assert all(sha(raw/name)==h for name,h in marker['files'].items()) and identity['system']==system and identity['C']==c and report['selection']['system']==system and report['selection']['C']==c
    assert sha(corpus)==report['selection']['corpus_sha256']==identity['corpus_sha256']
    repo=corpus.resolve().parents[3];selection=report['selection_commit'];assert selection==identity['selection_commit']
    selection_path='research/v5/configs/final_selection.json' if system=='L1' else 'research/v5/configs/final_selection_fallback_L2.json'
    subprocess.run(['git','-C',str(repo),'merge-base','--is-ancestor',selection,'HEAD'],check=True)
    blob=subprocess.check_output(['git','-C',str(repo),'show',f'{selection}:{selection_path}'])
    assert hashlib.sha256(blob).hexdigest()==identity['selection_sha256'] and json.loads(blob)==report['selection']
    assert sha(repo/'docs/ai/EVAL_PROTOCOL.md')==identity['protocol_sha256']==report['selection']['protocol_sha256']

    gold={r['id']:r for r in csv.DictReader(corpus.open(encoding='utf8'))};train={i:r for i,r in gold.items() if r['split']=='train'};dev={i:r for i,r in gold.items() if r['split']=='dev'}
    assert len(train)==1500 and len(dev)==150 and plan['id_family']=={i:r['family_id'] for i,r in train.items()}
    ph=sha(raw/'final_plan.json');assert ph==identity['final_plan_sha256']==report['final_plan_sha256']==cal['input_sha256']['fold_plan']
    combined=[]
    for k,part in enumerate(plan['folds'],1):
        tr,te=set(part['train_ids']),set(part['eval_ids']);assert not tr&te and tr|te==set(train)
        gf=lambda ids:{train[i]['family_id'] for i in ids}
        assert not gf(tr)&gf(te) and gf(tr)==set(part['train_families']) and gf(te)==set(part['eval_families'])
        assert (len(tr),len(te),len(gf(tr)),len(gf(te)))==(1200,300,240,60)
        assert group_hash(gf(tr))==part['train_group_sha256'] and group_hash(gf(te))==part['heldout_group_sha256']
        folder=raw/f'crossfit_{k}';cm=json.loads((folder/'complete.json').read_bytes());assert cm['identity']['plan_sha256']==ph and cm['identity']['fold']==k and cm['identity']['C']==c
        assert all(sha(folder/n)==h for n,h in cm['files'].items())
        file=folder/'final_oof.jsonl';assert sha(file)==identity['crossfit_fold_sha256'][str(k)];rows=read(file)
        assert Counter(r['id'] for r in rows)==Counter(part['eval_ids'])
        for r in rows:
            g=train[r['id']];assert (r['gold'],r['family_id'])==(g['label'],g['family_id']) and r['phase']=='final_oof' and r['system']==system and r['fold_plan_sha256']==ph
        combined.extend(rows)
    assert len(combined)==1500 and {r['id'] for r in combined}==set(train) and combined==read(raw/'full_train_oof.jsonl') and sha(raw/'full_train_oof.jsonl')==cal['input_sha256']['final_oof']
    z,y=logits(combined);t=report['temperature'];assert t==cal['temperature_fit_final_oof']['temperature'] and abs(math.log(t/optimal_t(z,y)))<1e-5
    nll=lambda temp:float(-probabilities(z,temp)[1][np.arange(len(y)),y].mean())
    assert_eq(nll(1),cal['temperature_fit_final_oof']['nll_at_one']);assert_eq(nll(t),cal['temperature_fit_final_oof']['fit_nll'])
    g=grid(z,y,t);selected=min(g,key=lambda x:(x['cost_total'],-x['macro_f1'],-x['expense'],-x['purchase']))
    for ref in (cal['threshold_fit_final_oof']['grid'],cal['final_oof_risk_coverage_training_only']):
        assert len(ref)==100
        for row,computed in zip(ref,g,strict=True):
            for key in ('purchase','expense','cost_total','mean_cost','macro_f1','coverage','risk','false_expense','n','gold_non_expense','false_expense_rate'):assert_eq(row[key],computed[key])
    p,e=selected['purchase'],selected['expense'];assert report['thresholds']=={'purchase':p,'expense':e}
    for key in ('n','false_expense','mean_cost','macro_f1'):assert_eq(selected[key],cal['threshold_fit_final_oof']['selected'][key])
    model=json.loads((raw/'model_raw.json').read_bytes());bg=json.loads((raw/'background_raw.json').read_bytes());assert bg['model_sha256']==sha(raw/'model_raw.json')
    model['intercept']=[v/t for v in model['intercept']]
    for bblock,means in zip(model['blocks'],bg['means'],strict=True):
        assert len(bblock['vocab'])==len(means)
        for key,row in bblock['vocab'].items():bblock['vocab'][key]=[row[0],row[1]/t,row[2]/t,row[3]/t]
    model['thresholds']={'purchase':p,'expense':e};model['calibration']={'temperature':t,'original_logits_scaled':True,'exact_tie_order':list(TIES)}
    encode=lambda x:(json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
    modeled=encode(model);mh=hashlib.sha256(modeled).hexdigest();bg['model_sha256']=mh;background=encode(bg);bh=hashlib.sha256(background).hexdigest()
    export=json.loads((candidate/'calibration_export.json').read_bytes());assert export==report['export'];assert modeled==(candidate/'model_v5.json').read_bytes() and background==(candidate/'background_v5.json').read_bytes()
    assert mh==export['scaled_model_sha256'] and bh==export['scaled_background_sha256'] and len(modeled)+len(background)==report['total_candidate_model_and_background_bytes']<10_000_000
    drows=sorted(read(raw/'dev_raw.jsonl'),key=lambda r:r['id']);assert len(drows)==150 and {r['id'] for r in drows}==set(dev)
    for r in drows:
        g=dev[r['id']];assert (r['gold'],r['family_id'])==(g['label'],g['family_id']) and r['phase']=='dev_raw'
    dz,dy=logits(drows);dh=report['dev_descriptive'];assert sha(raw/'dev_raw.jsonl')==dh['dev_raw_sha256']
    for label,prob,pred in [('raw',probabilities(dz,1)[0],None),('threshold',probabilities(dz,t)[0],(p,e))]:
        h=hard(matrix(dy,predict(prob,*pred) if pred else predict(prob)));ref=dh['hard_pre_guard'][label]
        for key in ('n','correct','false_expense','confusion','macro_f1','mean_cost','coverage'):assert_eq(h[key],ref[key])
        pred_values=predict(prob,*pred) if pred else predict(prob)
        scored=[{**row,'stages':{label:LABELS[int(v)]}} for row,v in zip(drows,pred_values,strict=True)]
        audit_stage(scored,label,ref)

    for rows,z,y,v0,v1,r0,r1 in ((combined,z,y,sufficient(z,y,1),sufficient(z,y,t,p,e),cal['final_oof_probability_training_only']['before'],cal['final_oof_probability_training_only']['after']),(drows,dz,dy,sufficient(dz,dy,1),sufficient(dz,dy,t,p,e),dh['probability_before'],dh['probability_after'])):
        for vect,ref in ((v0,r0),(v1,r1)):
            result=summary(vect.sum(axis=0,keepdims=True))
            for key in ('nll','brier','ece'):assert_eq(float(result[key][0]),ref[key])
            total=vect.sum(axis=0)
            for i,bin_ in enumerate(ref['reliability']):
                count=int(total[3+3*i]);assert_eq(count,bin_['n'])
                assert_eq(float(total[4+3*i]/count) if count else None,bin_['mean_confidence'])
                assert_eq(float(total[5+3*i]/count) if count else None,bin_['empirical_accuracy'])
    for key in ('reliability','risk_coverage'):
        assert cal['csv_sha256'][key]==sha(path.with_name(path.stem+f'.{key}.csv'))

    groups=sorted({r['family_id'] for r in drows});lookup={g:i for i,g in enumerate(groups)};a=np.zeros((30,42));b=np.zeros_like(a)
    for r,x,w in zip(drows,sufficient(dz,dy,1),sufficient(dz,dy,t,p,e),strict=True):a[lookup[r['family_id']]]+=x;b[lookup[r['family_id']]]+=w
    rng=Random(1216);weights=np.zeros((5000,30))
    for i in range(5000):
        for _ in groups:weights[i,rng.randrange(30)]+=1
    aa,bb=summary(weights@a),summary(weights@b)
    for key in aa:
        ref=dh['paired_family_ci']['metrics'][key]
        for k,v in [('before_ci95',aa[key]),('after_ci95',bb[key]),('paired_delta_ci95',bb[key]-aa[key])]:assert_eq(np.quantile(v[np.isfinite(v)],[.025,.975]).tolist(),ref[k])
    return {'status':'PASS','raw_complete_sha256':sha(raw/'complete.json'),'calibration_sha256':sha(path),'n_train_oof':1500,'families':300,'dev_n':150,'dev_families':30,'grid_cells':200,'dev_paired_ci_checks':21,'temperature':t,'thresholds':report['thresholds'],'scaled_model_sha256':mh,'scaled_background_sha256':bh,'candidate_bytes':len(modeled)+len(background),'dev_raw':dh['hard_pre_guard']['raw']['macro_f1'],'dev_threshold':dh['hard_pre_guard']['threshold']['macro_f1']}
def main():
    if not __debug__:raise RuntimeError("Evidence checks require Python assertions enabled; do not run with -O")
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('archive','destination','reports','candidate','corpus'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--system',choices=('L1','L2'),default='L1');p.add_argument('--c',type=float,default=2.)
    a=p.parse_args();archive=restore_assembled(a.archive,a.destination);r=check_final(a.destination,a.reports,a.candidate,a.corpus,a.system,a.c);r['archive_sha256']=archive;print(json.dumps(r,indent=2))
if __name__=='__main__':main()
