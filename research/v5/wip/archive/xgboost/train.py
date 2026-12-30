"""Regenerate portable XGBoost demo from fixed fictional scenarios. No network calls."""
import argparse, csv, hashlib, json, sys, platform
from itertools import product
from pathlib import Path

import numpy as np
import sklearn
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, roc_auc_score, f1_score
import scipy
import xgboost as xgb

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import risk
FIELDS = risk.FIELDS
SEED = 2913
PARAMS = dict(objective='binary:logistic', max_depth=2, eta=.15, min_child_weight=2,
              reg_lambda=2.0, max_bin=16, base_score=.5, nthread=1,
              seed=SEED, tree_method='hist', device='cpu')
ROUNDS = 18


def matrix(keys):
    return np.array([[float(c) if c != '?' else np.nan for c in k] for k in keys], dtype='float32')


def dm(x, y=None):
    return xgb.DMatrix(x, label=y, feature_names=list(FIELDS), nthread=1)


def fit(x, y):
    return xgb.train(PARAMS, dm(x, y), num_boost_round=ROUNDS)


def indicator(x):
    # Missing is a distinct state, not a silent "no".
    return np.concatenate([np.nan_to_num(x, nan=.5), np.isnan(x).astype(float)], axis=1)


def rule(key):
    return int(key[0]=='0' and '1' in key[1:3])


def metrics(y, p):
    y = np.array(y)
    p = np.array(p)
    pred = p >= .5
    tn, fp, fn, tp = (int(n) for n in confusion_matrix(y, pred, labels=[0, 1]).ravel())
    frac = lambda a,b: a/b if b else None
    bins = []
    ece = 0.
    for i in range(5):
        mask = np.minimum((p*5).astype(int),4) == i
        if mask.any():
            s, t = float(p[mask].mean()), float(y[mask].mean())
            ece += float(mask.mean()) * abs(s - t)
            bins.append(dict(bin=i, n=int(mask.sum()), score=s, observed=t))
    return dict(n=len(y), confusion=[[tn,fp],[fn,tp]], correct=tn+tp,
                precision=frac(tp,tp+fp), recall=frac(tp,tp+fn),
                false_positive_rate=frac(fp,tn+fp),
                macro_f1=float(f1_score(y,pred,average='macro')),
                auc=float(roc_auc_score(y,p)) if len(set(y))>1 else None,
                brier=float(np.mean((p-y)**2)), ece_5bins=ece, bins=bins)


def evaluate(keys, y, x):
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    groups = np.array(keys)
    scores = {name: np.full(len(y), np.nan) for name in ('rule', 'logistic', 'xgb')}
    abstain = np.ones(len(y), bool)
    folds = np.zeros(len(y), int)
    details = []
    for fid,(tr,te) in enumerate(splitter.split(x, y, groups), 1):
        assert set(groups[tr]).isdisjoint(groups[te])
        model = fit(x[tr], y[tr])
        logistic = LogisticRegression(random_state=SEED, max_iter=2000).fit(indicator(x[tr]),y[tr])
        scores['logistic'][te] = logistic.predict_proba(indicator(x[te]))[:,1]
        scores['rule'][te] = [rule(keys[i]) for i in te]
        scores['xgb'][te] = model.predict(dm(x[te]))
        for i in te:
            flag = risk._band(scores['xgb'][i])
            completions = matrix(risk._completions(keys[i]))
            if flag is not None and all(risk._band(p) == flag for p in model.predict(dm(completions))):
                abstain[i] = False
        folds[te] = fid
        details.append({'fold':fid, 'train':len(tr),'test':len(te),
                        'unseen_signature_count':len(set(groups[te])),
                        'signature_overlap':0, 'scores':{k:metrics(y[te],p[te]) for k,p in scores.items()}})
    assert all(folds) and all(np.isfinite(p).all() for p in scores.values())
    reported = ~abstain
    total = int(np.count_nonzero(y))
    stats = {'folds':details,'oof':{k:metrics(y,p) for k,p in scores.items()},
             'selective':{'n_reported':int(reported.sum()), 'coverage':float(reported.mean()),
                          'n_abstained':int(abstain.sum()), 'abstained_positive':int(y[abstain].sum()),
                          'positive_recall_all':float(np.sum(reported & (y==1) & (scores['xgb']>=risk.HIGH))/total),
                          'reported_only':metrics(y[reported],scores['xgb'][reported]) if reported.any() else None},
             'rows':[{'row':i+1,'group':keys[i], 'fold':int(folds[i]),'synthetic_truth':int(y[i]),
                      'abstain':bool(abstain[i]), **{k:float(p[i]) for k,p in scores.items()}} for i in range(len(keys))]}
    return stats


def export(model, dest):
    # Exhaustive domain includes None, even where inference is blocked by policy.
    keys = [''.join(v) for v in product('01?', repeat=len(FIELDS))]
    d = dm(matrix(keys))
    logits = model.predict(d, output_margin=True)
    native = model.predict(d)
    shap = model.predict(d, pred_contribs=True, approx_contribs=False)
    assert np.isfinite(shap).all()
    trees = [risk._compact(json.loads(x)) for x in model.get_dump(dump_format='json')]
    portable = np.array([risk._margin(trees, k) for k in keys])
    errs = dict(raw_vs_portable=float(np.max(abs(logits-portable))),
                prob_vs_portable=float(np.max(abs(native - 1/(1+np.exp(-portable))))),
                shap_vs_raw=float(np.max(abs(shap.astype(float).sum(axis=1)-logits))),
                shap_vs_portable=float(np.max(abs(shap.astype(float).sum(axis=1)-portable))))
    if max(errs.values()) > 1e-5:
        raise AssertionError(errs)
    obj = {'model_tag':risk.MODEL_TAG, 'fields':list(FIELDS), 'trees':trees,
           'tree_shap':{k:[float(row[-1]), *[float(x) for x in row[:-1]]] for k,row in zip(keys,shap) if risk._eligible(k)}}
    path=dest/'portable.json'
    path.write_bytes(json.dumps(obj, allow_nan=False, separators=(',',':')).encode('ascii'))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (dest/'portable.sha256').write_bytes((digest+'\n').encode('ascii'))
    model.save_model(dest/'xgb_model.json')
    return {'grid':len(keys), 'eligible':len(obj['tree_shap']), 'comparison_max_absolute_error':errs, 'portable_sha256':digest}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True,help='new or empty output folder, separate from bundled data')
    args=parser.parse_args()
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        parser.error('output folder must be new or empty')
    args.out.mkdir(parents=True,exist_ok=True)
    src=ROOT/'scenarios.tsv'
    with src.open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    keys=[r['signals'] for r in rows]
    assert all(len(k)==6 and set(k)<=set('01?') and risk._eligible(k) for k in keys)
    y=np.array([int(r['after_label']) for r in rows])
    assert set(y)=={0,1}
    x=matrix(keys)
    results={'version':risk.MODEL_TAG,'source':'hand-authored synthetic vignettes, not human data',
             'python':platform.python_version(),'numpy':np.__version__,'sklearn':sklearn.__version__,
             'scipy':scipy.__version__,'xgboost':xgb.__version__,
             'input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'parameters':PARAMS, 'rounds':ROUNDS,
             'n_fictional':len(rows),'n_positive':int(y.sum()),'n_groups':len(set(keys)),
             'bands':[risk.LOW, risk.HIGH], 'seed':SEED,
             'validation':'5-fold StratifiedGroupKFold exact signature; descriptive OOF only'}
    results.update(evaluate(keys,y,x))
    results['export']=export(fit(x,y),args.out)
    (args.out/'evaluation.json').write_text(json.dumps(results,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps({k:v for k,v in results.items() if k not in {'folds','rows'}},indent=2))


if __name__=='__main__':
    main()
