"""One-command, no-fit evidence replay using only tracked synthetic checkpoints.

Run from repository root; writes only to a new directory outside the checkout.
No locked file, network, model training, fresh inference or Vercel call.
"""
import argparse,gzip,hashlib,json,os,subprocess,sys
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
GATE='710dc60a674f278e93ad538f01f9c7760bdea774'
CORPUS='dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878'
PROTOCOL='49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5'
PLAN='5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def main():
    if not __debug__:raise RuntimeError("Evidence checks require Python assertions enabled; do not run with -O")
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--available',action='store_true',help='Explicit partial replay while development is in progress; not final acceptance');a=p.parse_args()
    out=a.output.resolve()
    if out.is_relative_to(ROOT) or out.exists():p.error('output must be a new path outside the checkout')
    out.mkdir(parents=True)
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONOPTIMIZE':'0','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
    checks={};missing=[]
    def run(name,module,*args):
        cmd=[sys.executable,'-B','-m',module,*map(str,args)]
        target=out/(name+'.json')
        with target.open('xb') as f:subprocess.run(cmd,cwd=ROOT,env=env,stdout=f,check=True)
        checks[name]={'sha256':sha(target),'command':cmd}
    def require(name,condition):
        if not condition:
            missing.append(name)
            if not a.available:raise ValueError(f'Missing evidence: {name}')
        return condition
    def exact(p,q):assert p.read_bytes()==q.read_bytes(),f'File replay mismatch: {p.name}'
    res=ROOT/'research/v5/results';ocr=ROOT/'research/v5/ocr/results';regret=ROOT/'research/v5/regret';http=ROOT/'research/v5/shap/folds'; corpus=ROOT/'research/v5/data/intent_corpus.csv';proto=ROOT/'docs/ai/EVAL_PROTOCOL.md';plan=res/'oof/fold_plan.json'
    assert sha(corpus)==CORPUS and sha(proto)==PROTOCOL and sha(plan)==PLAN
    raw=out/'raw';ab=out/'ablation';cal=out/'calibration';fig=out/'figures'
    from research.v5.src import ablation_checkpoint,calibration_archive,ablation
    for source,dest in ((res/'oof/checkpoints',raw),(res/'ablation/checkpoints',ab)):
        archives=sorted(source.glob('*.zip'));require(source.name+str(source.parent.name),bool(archives))
        for file in archives:ablation_checkpoint.restore(dest,file)
        checks['restore_'+dest.name]={'n':len(archives),'archives':{x.name:sha(x) for x in archives}}
    manifests=sorted((res/'calibration/checkpoints').glob('*.manifest.json'));require('20 calibration fold archives',len(manifests)==20)
    for path in manifests:calibration_archive.restore(cal,path)
    checks['restore_calibration']={'n':len(manifests),'manifests':{x.name:sha(x) for x in manifests}}
    groups={'B0':raw,'B1':raw,'B2':raw,'L1':raw,'L2':ab,'L3':ab}
    folders=[base/s/f'outer_{k}' for s,base in groups.items() for k in range(1,6)]
    if require('30 primary raw checkpoints',all((x/'complete.json').is_file() for x in folders)):
        run('raw_folds','research.v5.audit.verify_fold','--repo',ROOT,'--plan',plan,*[v for x in folders for v in ('--folder',x)])
        run('raw_primary','research.v5.audit.verify_raw_aggregate','--plan',plan,'--raw',raw,'--summary',res/'oof/primary_summary.json')
        run('raw_l2_l3','research.v5.audit.verify_raw_aggregate','--plan',plan,'--raw',ab)
    for q in ('B2','L1','L2','L3'):
        for k in range(1,6):
            report=cal/q/f'outer_{k}.json';folder=groups[q]/q/f'outer_{k}'
            if require(f'calibration {q}/{k}',report.is_file() and folder.is_dir()):
                run(f'calibration_{q}_{k}','research.v5.audit.verify_calibration','--plan',plan,'--report',report,'--raw',folder)
        aggregate=res/'calibration'/f'aggregate_{q}.json'
        if require(f'aggregate {q}',aggregate.is_file() and all((cal/q/f'outer_{k}.json').is_file() for k in range(1,6))):
            run(f'aggregate_{q}','research.v5.audit.verify_calibration_aggregate','--plan',plan,'--system',q,'--raw-root',groups[q],'--reports',cal,'--aggregate',aggregate)
    paired=res/'calibration/paired_development.json'
    if require('paired calibration',paired.is_file() and len(manifests)==20):
        run('calibration_paired','research.v5.audit.verify_paired_calibration','--plan',plan,'--raw-a1',raw,'--raw-a2',ab,'--calib',cal,'--report',paired)
    reports=[http/q/f'outer_{k}.json' for q in ('B1','B2','L1','L2','L3') for k in range(1,6)]
    if require('25 HTTP fold reports + aggregate',all(x.is_file() for x in reports) and (http/'pooled_http.json').is_file()):
        run('http_folds','research.v5.audit.verify_http','--corpus',corpus,'--plan',plan,'--raw-a1',raw,'--raw-a2',ab,'--calib',cal,'--source-repo',ROOT,*[v for x in reports for v in ('--report',x)])
        run('http_pooled','research.v5.audit.verify_http_pooled','--root',http)
    # Baseline comparison uses the same immutable primary fold plan.
    (raw/'fold_plan.json').write_bytes(plan.read_bytes())
    expected=[ab/q/f'outer_{k}'/'complete.json' for q in ablation.VARIANTS for k in range(1,6)]
    if require('75 ablation variant checkpoints (LC100 reuses L1)',all(x.is_file() for x in expected)):
        run('ablation_replay','research.v5.src.ablation','--summarize','--gate1-commit',GATE,'--corpus-sha256',CORPUS,'--protocol-sha256',PROTOCOL,'--input',corpus,'--output',ab,'--reference-output',raw,'--figure-dir',fig)
        reconstructed=read(ab/'raw_ablation_results.json');assert reconstructed['status']=='COMPLETE' and not reconstructed['missing_checkpoints']
        expected_report=res/'ablation/raw_ablation_results.json'
        if require('published ablation summary',expected_report.is_file()):
            original=read(expected_report)
            # Context/source hashes separately checked by archive/gate; exact numeric tables.
            for key in ('systems','n','n_families','folds','missing_checkpoints'):assert original[key]==reconstructed[key],key
            for name in ('ablation_summary.csv','learning_curve.csv'):exact(ROOT/'research/v5/figures'/name,fig/name)
            run('ablation_independent','research.v5.audit.verify_ablation','--repo',ROOT,'--raw-root',raw,'--ablation-root',ab,'--report',expected_report)
            run('baseline_layer_replay','research.v5.src.ablation_baseline_comparison','--gate1-commit',GATE,'--corpus-sha256',CORPUS,'--protocol-sha256',PROTOCOL,'--input',corpus,'--oof',raw,'--ablation',ab,'--figures',fig)
            exact(res/'ablation/baseline_layer_comparison.json',ab/'baseline_layer_comparison.json')
            exact(ROOT/'research/v5/figures/baseline_layers.csv',fig/'baseline_layers.csv')
    # Both candidates retain separate release decisions; a failed gate is valid negative evidence.
    candidate_reviews={}
    for system,c,location in (('L1',2.,'final'),('L2',.5,'final_fallback_L2')):
        finalraw=res/'final_raw'/system;finalreport=res/location;candidate=finalreport/'candidate';qa=ROOT/'research/v5/shap'/('final_'+system.lower())
        if require(f'{system} final crossfit/raw archive and calibrated candidate',all((finalraw/x).is_file() for x in ('assembled_raw.zip','assembled_raw.manifest.json')) and (finalreport/'final_export_report.json').is_file() and (candidate/'model_v5.json').is_file()):
            run('final_calibrated_'+system,'research.v5.audit.verify_final','--archive',finalraw,'--destination',out/('final_raw_'+system),'--reports',finalreport,'--candidate',candidate,'--corpus',corpus,'--system',system,'--c',c)
        if require(f'{system} open regression and operational QA',all((qa/x).is_file() for x in ('open_regression.json.gz','open_regression_summary.json','candidate_audit.json','candidate_benchmark.csv','candidate_pairs.csv','candidate_deletion.csv')) and (candidate/'model_v5.json').is_file()):
            run('candidate_qa_'+system,'research.v5.audit.verify_candidate_qa','--root',ROOT,'--report-dir',qa,'--candidate',candidate)
            candidate_reviews[system]=read(out/('candidate_qa_'+system+'.json'))['release_false_expense_gate']
    if require('slot extraction six archived reports',(ROOT/'research/v5/slots/final.json').is_file()):
        run('slots','research.v5.audit.verify_slots','--root',ROOT/'research/v5/slots')
    if require('OCR synthetic raw log',all((ocr/x).is_file() for x in ('checkpoint.jsonl','fixture_manifest.json','summary.json'))):
        meta,*rows=[json.loads(s) for s in (ocr/'checkpoint.jsonl').read_text().splitlines()];manifest=read(ocr/'fixture_manifest.json');summary=read(ocr/'summary.json');assert sha(ocr/'fixture_manifest.json')==meta['dataset_sha256'] and meta==summary['metadata']
        keys={(x['id'],x['angle']):(x['sha256'],x['total']) for x in manifest};assert len(keys)==len(rows)==280
        assert {(x['id'],x['angle']):(x['sha256'],x['gold']) for x in rows}==keys
        state=lambda v,g:'empty' if v is None else 'correct' if v==g else 'wrong'
        for x in rows:
            for k in ('before','after'):assert state(x[k],x['gold'])==x[k+'_status']
        checks['ocr']={'sha256':sha(ocr/'checkpoint.jsonl'),'angles':{str(angle):{'n':sum(r['angle']==angle for r in rows),**{key:dict(Counter(r[key] for r in rows if r['angle']==angle)) for key in ('before_status','after_status')}} for angle in (0,-2,2,-5,5,-10,10)}}
        assert checks['ocr']['angles']==summary['checks'] and summary['acceptance'] is True
    if require('Regret Lab simulator and raw sessions',(regret/'sessions.csv.gz').is_file()):
        target=out/'regret';target.mkdir()
        subprocess.run(['node',str(regret/'simulate.cjs'),str(target)],cwd=ROOT,env=env,check=True)
        for name in ('results.json','summary.csv','sensitivity.csv'):exact(regret/name,target/name)
        assert gzip.decompress((regret/'sessions.csv.gz').read_bytes())==(target/'sessions.csv').read_bytes()
        checks['regret']={'sha256':sha(target/'results.json'),'sessions_sha256':sha(target/'sessions.csv')}
    summary={'status':'PARTIAL' if missing else 'PASS','source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'scope':'archived synthetic evidence, no fresh model inference or refit','candidate_open_false_expense_gate':candidate_reviews,'checks':checks,'missing':missing}
    (out/'reproduction.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({'status':summary['status'],'output':str(out),'verified':len(checks),'missing':missing},indent=2))
if __name__=='__main__':main()
