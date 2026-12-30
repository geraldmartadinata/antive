"""Compare exact archived V4 training output; do not replace frozen model files."""
import os
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
import argparse
import csv
import json
import hashlib
from pathlib import Path
import platform
import sys
import numpy as np
import scipy
import sklearn
import joblib
import threadpoolctl

ROOT=Path(__file__).resolve().parents[4]
ARCHIVE=ROOT/'research/v5/wip/archive/v4'

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def compare(dest):
    files={}
    for name in ['fit.csv','development.csv','grid.csv','predictions_dev.csv','dev_metrics.json','model_v4.json']:
        a=ARCHIVE/('antive_intent' if name=='model_v4.json' else 'training')/name;b=dest/name
        files[name]={'original_sha256':digest(a),'reproduced_sha256':digest(b),'byte_equal':a.read_bytes()==b.read_bytes(),'original_size':a.stat().st_size,'reproduced_size':b.stat().st_size}
    old=json.load((ARCHIVE/'training/dev_metrics.json').open());new=json.load((dest/'dev_metrics.json').open())
    changed_fields=[k for k in old if old[k]!=new[k]]
    a=json.load((ARCHIVE/'antive_intent/model_v4.json').open());b=json.load((dest/'model_v4.json').open())
    assert a['labels']==b['labels'] and a['thresholds']==b['thresholds']
    intercept=max(abs(x-y) for x,y in zip(a['intercept'],b['intercept']))
    coef=[];idf=[];counts=[]
    for x,y in zip(a['blocks'],b['blocks'],strict=True):
        assert list(x['vocab'])==list(y['vocab'])
        vals=np.asarray(list(x['vocab'].values()));out=np.asarray(list(y['vocab'].values()))
        idf.append(float(np.max(np.abs(vals[:,0]-out[:,0]))));coef.append(float(np.max(np.abs(vals[:,1:]-out[:,1:]))));counts.append(len(vals))
    sys.path.insert(0,str(ARCHIVE))
    from antive_intent import scores
    dev=list(csv.DictReader((ARCHIVE/'training/development.csv').open()))
    pmax=0
    for r in dev:
        px=scores(r['text'],a);py=scores(r['text'],b);pmax=max(pmax,max(abs(p-q) for p,q in zip(px,py)))
    return {'scope':'exact archived script rerun in isolated temporary output. Development only, not independent holdout',
            'source_gate':'710dc60a674f278e93ad538f01f9c7760bdea774','files':files,'changed_report_fields':changed_fields,
            'max_intercept_abs_diff':intercept,'max_coef_abs_diff_by_block':coef,'max_idf_abs_diff_by_block':idf,
            'vocabulary_counts':counts,'max_dev_probability_difference':pmax,
            'old_dev_metrics':old['v4'],'new_dev_metrics':new['v4'],'new_config':new['config'],
            'environment':{'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__,'joblib':joblib.__version__,'threadpoolctl':threadpoolctl.__version__,'threadpools':threadpoolctl.threadpool_info()},
            'original_script_sha256':digest(ARCHIVE/'training/train.py'),
            'runtime_parity':'Verify 466/466 from original script stdout; this checker provides independent probability comparison.'}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retrained-dir',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.write_text(json.dumps(compare(args.retrained_dir),ensure_ascii=False,indent=2,sort_keys=True)+'\n')
