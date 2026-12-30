"""Independent check of calibration reports from existing OOF logits; no classifier fit."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import csv,hashlib,json,math,os
from pathlib import Path
from random import Random
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
import numpy as np

LABELS=('purchase','expense','clarify')
TIES=('clarify','purchase','expense')
COST=np.array([[0,10,1],[3,0,1],[2,10,0]])
CUT=[i/100 for i in range(50,96,5)]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):return [json.loads(x) for x in p.read_bytes().splitlines()]

def assert_eq(a,b):
    if isinstance(a,(float,np.floating)) or isinstance(b,(float,np.floating)):
        assert a is not None and b is not None and math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-9),(a,b)
    elif isinstance(a,(list,tuple,np.ndarray)):
        assert len(a)==len(b)
        for x,y in zip(a,b,strict=True):assert_eq(x,y)
    else: assert a==b,(a,b)

def logits(rows):
    return np.asarray([[r['logits'][r['labels'].index(k)] for k in LABELS] for r in rows],float),np.asarray([LABELS.index(r['gold']) for r in rows])

def probabilities(z,t):
    scaled=(z-z.max(axis=1,keepdims=True))/t
    logp=scaled-np.log(np.exp(scaled).sum(axis=1,keepdims=True))
    return np.exp(logp),logp

def predict(p,purchase=None,expense=None):
    order=np.array([2,0,1]);c=order[np.argmax(p[:,order],axis=1)]
    if purchase is not None:
        c[(c==0)&(p[:,0]<purchase)]=2
        c[(c==1)&(p[:,1]<expense)]=2
    return c

def matrix(y,p):
    return np.bincount(3*y+p,minlength=9).reshape((3,3))

def hard(m):
    n=int(m.sum()); covered=int(m[:,:2].sum()); wrong=int(m[0,1]+m[2,1]);non=int(m[0].sum()+m[2].sum()); denom=m.sum(axis=0)+m.sum(axis=1);f1=np.divide(2*np.diag(m),denom,out=np.zeros(3),where=denom!=0)
    return dict(n=n,correct=int(np.trace(m)),cost_total=int((m*COST).sum()),mean_cost=float((m*COST).sum()/n),macro_f1=float(f1.mean()),coverage=covered/n,risk=(covered-int(m[0,0]+m[1,1]))/covered if covered else None,false_expense=wrong,gold_non_expense=non,false_expense_rate=wrong/non if non else None,confusion=m.tolist())

def optimal_t(z,y):
    # NLL is convex in beta=1/T. Independent monotone derivative bisection.
    target=z[np.arange(len(y)),y]
    def grad(beta):
        p,_=probabilities(z,1/beta)
        return float(((p*z).sum(axis=1)-target).mean())
    lo,hi=math.exp(-4),math.exp(4)
    if grad(lo)>=0:return 1/lo
    if grad(hi)<=0:return 1/hi
    for _ in range(80):
        mid=(lo+hi)/2
        if grad(mid)>0:hi=mid
        else:lo=mid
    return 1/((lo+hi)/2)

def grid(z,y,t):
    pr,_=probabilities(z,t)
    result=[]
    for p in CUT:
        for e in CUT:
            result.append(dict(purchase=p,expense=e,**hard(matrix(y,predict(pr,p,e)))))
    return result

def sufficient(z,y,t,purchase=None,expense=None):
    p,logp=probabilities(z,t); raw=predict(p); pred=predict(p,purchase,expense)
    confidence=p.max(axis=1); correct=(raw==y); bins=np.minimum(9,np.floor(10*confidence).astype(int));target=np.eye(3)[y]
    vec=np.zeros((len(y),42));vec[:,0]=1;vec[:,1]=-logp[np.arange(len(y)),y];vec[:,2]=((p-target)**2).sum(axis=1)
    idx=np.arange(len(y));vec[idx,3+3*bins]=1;vec[idx,4+3*bins]=confidence;vec[idx,5+3*bins]=correct
    vec[idx,33+3*y+pred]=1
    return vec

def summary(v):
    n=v[:,0]; m=v[:,33:].reshape((-1,3,3)); covered=m[:,:,:2].sum(axis=(1,2)); denom=m.sum(axis=1)+m.sum(axis=2)
    f1=np.divide(2*np.diagonal(m,axis1=1,axis2=2),denom,out=np.zeros_like(denom),where=denom!=0).mean(axis=1)
    return dict(nll=v[:,1]/n,brier=v[:,2]/n,ece=np.abs(v[:,4:33:3]-v[:,5:33:3]).sum(axis=1)/n,mean_cost=(m*COST).sum(axis=(1,2))/n,coverage=covered/n,selective_risk=np.divide(covered-m[:,0,0]-m[:,1,1],covered,out=np.full_like(covered,np.nan),where=covered!=0),macro_f1=f1)

def audit(path,raw,plan):
    report=json.loads(path.read_bytes());inner_path=raw/'inner_oof.jsonl';outer_path=raw/'outer_eval.jsonl';inner=read(inner_path);outer=read(outer_path)
    assert report['input_sha256']=={'fold_plan':sha(plan),'inner_oof':sha(inner_path),'outer_eval':sha(outer_path)}
    z,y=logits(inner);xo,yo=logits(outer);t=report['temperature_fit_inner_only']['temperature'];t2=optimal_t(z,y)
    assert abs(math.log(t/t2))<1e-5,(t,t2)
    nll=lambda temp:float(-probabilities(z,temp)[1][np.arange(len(y)),y].mean())
    assert_eq(report['temperature_fit_inner_only']['fit_nll'],nll(t));assert_eq(report['temperature_fit_inner_only']['nll_at_one'],nll(1.))
    inner_grid=grid(z,y,t);selection=min(inner_grid,key=lambda c:(c['cost_total'],-c['macro_f1'],-c['expense'],-c['purchase']))
    p,e=(selection[k] for k in ('purchase','expense'))
    for key in ('purchase','expense','cost_total','mean_cost','macro_f1','coverage','risk','false_expense','n','gold_non_expense','false_expense_rate'):assert_eq(selection[key],report['threshold_fit_inner_only']['selected'][key])
    for reference,actual in [(report['threshold_fit_inner_only']['grid'],inner_grid),(report['outer_eval_risk_coverage'],grid(xo,yo,t))]:
        assert len(reference)==len(actual)==100
        for a,b in zip(reference,actual,strict=True):
            for key in ('purchase','expense','cost_total','mean_cost','macro_f1','coverage','risk','false_expense','n','gold_non_expense','false_expense_rate'):assert_eq(a[key],b[key])
    pr,_=probabilities(xo,1);post,_=probabilities(xo,t);stages={'raw':predict(pr),'calibrated_raw':predict(post),'threshold':predict(post,p,e)}
    given={r['id']:r for r in report['outer_eval_predictions']};assert len(given)==len(outer)
    for i,row in enumerate(outer):
        g=given[row['id']];assert g['gold']==row['gold'] and g['family_id']==row['family_id'];assert_eq(pr[i],g['raw_probabilities']);assert_eq(post[i],g['calibrated_probabilities'])
        for key,v in stages.items():assert g['stages'][key]==LABELS[v[i]]
    for key,v in stages.items():
        h=hard(matrix(yo,v));ref=report['outer_eval_hard'][key]
        for field in ('n','correct','macro_f1','mean_cost','confusion','coverage','false_expense','gold_non_expense','false_expense_rate'):assert_eq(h[field],ref[field])
        assert_eq(h['risk'],ref['selective_risk'])
    v0=sufficient(xo,yo,1.);v1=sufficient(xo,yo,t,p,e)
    for part,v in [('before',v0),('after',v1)]:
        s=v.sum(axis=0);ref=report['outer_eval_probability'][part]
        ag=summary(s.reshape(1,-1))
        for key in ('nll','brier','ece'):assert_eq(ref[key],float(ag[key][0]))
        for i in range(10):
            bin_=ref['reliability'][i];count=int(s[3+3*i]);assert_eq(bin_['n'],count)
            assert_eq(bin_['mean_confidence'],float(s[4+3*i]/count) if count else None);assert_eq(bin_['empirical_accuracy'],float(s[5+3*i]/count) if count else None)
    groups=sorted({r['family_id'] for r in outer});lookup={g:i for i,g in enumerate(groups)};g0=np.zeros((len(groups),42));g1=np.zeros_like(g0)
    for i,r in enumerate(outer):g0[lookup[r['family_id']]]+=v0[i];g1[lookup[r['family_id']]]+=v1[i]
    rng=Random(1216); weights=np.zeros((5000,len(groups)))
    for i in range(len(weights)):
        for _ in groups:weights[i,rng.randrange(len(groups))]+=1
    a,b=summary(weights@g0),summary(weights@g1); ci=report['outer_eval_paired_group_ci'];assert ci['n_families']==len(groups) and ci['replicates']==5000 and ci['seed']==1216
    bounds=lambda x:np.quantile(x[np.isfinite(x)],[.025,.975]).tolist() if np.isfinite(x).any() else None
    for k in a:
        r=ci['metrics'][k];assert_eq(bounds(a[k]),r['before_ci95']);assert_eq(bounds(b[k]),r['after_ci95']);assert_eq(bounds(b[k]-a[k]),r['paired_delta_ci95'])
    for name in ('reliability','risk_coverage'):assert report['csv_sha256'][name]==sha(path.with_name(path.stem+f'.{name}.csv'))
    # Independently reproduce scaled portable artifacts (not trained), preserving exact order.
    ex=json.loads(path.with_name(path.stem+'.export.json').read_bytes());raw_model=raw/'model_raw.json';raw_bg=raw/'background_raw.json'
    assert ex['source_checkpoint_sha256']==sha(raw/'complete.json') and ex['calibration_report_sha256']==sha(path)
    assert ex['raw_model_sha256']==sha(raw_model) and ex['raw_background_sha256']==sha(raw_bg)
    model=json.loads(raw_model.read_bytes());bg=json.loads(raw_bg.read_bytes());assert bg['model_sha256']==sha(raw_model)
    assert len(model['blocks'])==len(bg['means'])==5
    model['intercept']=[value/t for value in model['intercept']]
    for block,means in zip(model['blocks'],bg['means'],strict=True):
        assert len(block['vocab'])==len(means)
        for key,row in block['vocab'].items():block['vocab'][key]=[row[0],row[1]/t,row[2]/t,row[3]/t]
    model['thresholds']={'purchase':p,'expense':e};model['calibration']={'temperature':t,'original_logits_scaled':True,'exact_tie_order':list(TIES)}
    encode=lambda d:(json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode('utf8')
    data=encode(model);model_hash=hashlib.sha256(data).hexdigest();assert model_hash==ex['scaled_model_sha256'] and len(data)==ex['model_bytes']
    bg['model_sha256']=model_hash;data=encode(bg);bg_hash=hashlib.sha256(data).hexdigest();assert bg_hash==ex['scaled_background_sha256'] and len(data)==ex['background_bytes']
    return dict(scaled_model_sha256=model_hash,scaled_background_sha256=bg_hash,system=report['system'],fold=report['outer_fold'],report_sha256=sha(path),temperature_reported=t,temperature_derivative_bisection=t2,thresholds={'purchase':p,'expense':e},metric_grid_rows_checked=200,per_row_probabilities_checked=len(outer),family_bootstrap_ci_checked=7*3,outer_hard=report['outer_eval_hard']['threshold']['macro_f1'],outer_false_expense=report['outer_eval_hard']['threshold']['false_expense'],outer_nll_before=report['outer_eval_probability']['before']['nll'],outer_nll_after=report['outer_eval_probability']['after']['nll'],status='PASS')

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--raw',type=Path,required=True);args=p.parse_args();print(json.dumps(audit(args.report,args.raw,args.plan),indent=2))
if __name__=='__main__':main()
