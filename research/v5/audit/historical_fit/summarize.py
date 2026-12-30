"""Package all historical diagnostic folds; exploratory recorded-scenario intervals."""
import os
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
import argparse
import json
import math
from pathlib import Path
import numpy as np

LABELS=("clarify","expense","purchase")
def wilson(k,n):
    z=1.959963984540054;p=k/n;c=(p+z*z/(2*n))/(1+z*z/n)
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [max(0,c-h),min(1,c+h)]

def f1(m):
    tp=np.diagonal(m,axis1=-2,axis2=-1);den=m.sum(axis=-1)+m.sum(axis=-2)
    return (2*tp/np.maximum(1,den)).mean(axis=-1)

def clustered(systems):
    aligned={name:{r['id']:r for r in rows} for name,rows in systems.items()}
    names=list(aligned);gold=aligned[names[0]]
    assert all(set(a)==set(gold) for a in aligned.values())
    groups=sorted({r['scenario'] for r in gold.values()})
    gmap={g:i for i,g in enumerate(groups)}
    matrices=np.zeros((len(groups),len(names),3,3),dtype=np.int64)
    for i,name in enumerate(names):
        for rid,r in aligned[name].items():
            ref=gold[rid];assert (r['gold'],r['scenario'])==(ref['gold'],ref['scenario'])
            matrices[gmap[r['scenario']],i,LABELS.index(r['gold']),LABELS.index(r['raw'])]+=1
    rng=np.random.default_rng(1216);samples=rng.multinomial(len(groups),np.ones(len(groups))/len(groups),size=5000)
    confusion=(samples@matrices.reshape(len(groups),-1)).reshape(5000,len(names),3,3)
    vals=f1(confusion);point=f1(matrices.sum(axis=0))
    ci=lambda v:[float(x) for x in np.quantile(v,[.025,.975])]
    result={'n_rows':len(gold),'n_recorded_scenarios':len(groups),'seed':1216,'resamples':5000,'per_model':{},'paired':{}}
    for i,name in enumerate(names):
        n=sum(r['gold']!='expense' for r in aligned[name].values());k=sum(r['gold']!='expense' and r['raw']=='expense' for r in aligned[name].values())
        result['per_model'][name]={'macro_f1':float(point[i]),'exploratory_scenario_bootstrap_ci95':ci(vals[:,i]),'false_expense':k,'nonexpense_n':n,'wilson_ci95_descriptive':wilson(k,n)}
        for j in range(i):
            result['paired'][name+' minus '+names[j]]={'delta':float(point[i]-point[j]),'exploratory_scenario_bootstrap_ci95':ci(vals[:,i]-vals[:,j])}
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(); p=args.input_dir;out=args.output_dir;out.mkdir(parents=True,exist_ok=True)
    def dump(name,data):(out/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),sort_keys=True)+'\n')
    summary=json.load((p/'summary.json').open())
    runs={f.stem:json.load(f.open()) for f in sorted(p.glob('t*.json'))}
    dump('diagnostic_runs.json',runs);dump('diagnostic_summary.json',summary)
    t3={name:runs['t3_'+name]['predictions'] for name in ['char_word','all_five','handcrafted_only']}
    t4={name:[r for k in range(1,6) for r in runs[f't4_{name}_fold{k}']['predictions']] for name in ['row_random','recorded_scenario_group']}
    result={'note':'Supplemental exploratory scenario-cluster intervals, not preregistered and not population confidence bounds; shared author templates and fold overlap remain, group identity is not independent family.',
            't3':clustered(t3),'t4':clustered(t4)}
    dump('descriptive_intervals.json',result)
if __name__=='__main__': main()
