"""Independent read-only audit of V5 fold artifacts. Does not import trainer or fit a model."""
from argparse import ArgumentParser
from collections import Counter
import csv,hashlib,json,math
from pathlib import Path

COST={('clarify','clarify'):0,('clarify','expense'):10,('clarify','purchase'):2,('expense','clarify'):1,('expense','expense'):0,('expense','purchase'):3,('purchase','clarify'):1,('purchase','expense'):10,('purchase','purchase'):0}
LABELS=('clarify','expense','purchase')
TIE=('clarify','purchase','expense')

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def group_hash(groups): return hashlib.sha256(''.join(x+'\n' for x in sorted(set(groups))).encode()).hexdigest()

def load_json(path): return json.loads(path.read_bytes())

def load_jsonl(path): return [json.loads(x) for x in path.read_bytes().splitlines()]

def argmax(row):
    logits=dict(zip(row['labels'],row['logits'],strict=True));assert set(logits)==set(LABELS) and all(math.isfinite(v) for v in logits.values()); m=max(logits.values())
    return next(x for x in TIE if logits[x]==m)

def metrics_confusion(m):
    n=sum(sum(x) for x in m)
    correct=sum(m[i][i] for i in range(3)); f1=[]
    for i in range(3):
        denom=sum(m[i])+sum(row[i] for row in m)
        f1.append(2*m[i][i]/denom if denom else 0.)
    return {'n':n,'correct':correct,'macro_f1':sum(f1)/3,'mean_cost':sum(m[i][j]*COST[a,b] for i,a in enumerate(LABELS) for j,b in enumerate(LABELS))/n,'false_expense':m[0][1]+m[2][1],'nonexpense':sum(m[0])+sum(m[2]),'labels':list(LABELS),'confusion':m}

def score(rows, predict):
    cm=Counter((r['gold'],predict(r)) for r in rows)
    return metrics_confusion([[cm[a,b] for b in LABELS] for a in LABELS])

def equal_metrics(expected,actual):
    for key,value in actual.items():
        if isinstance(value,float): assert math.isclose(expected[key],value,rel_tol=1e-13,abs_tol=1e-13),(key,expected[key],value)
        else: assert expected[key]==value,(key,expected[key],value)

def verify_plan(plan, gold):
    train={k:r for k,r in gold.items() if r['split']=='train'}
    assert plan['seed']==1216 and plan['outer_folds']==5 and plan['inner_folds']==3
    assert plan['id_family']=={k:r['family_id'] for k,r in train.items()}
    def partition(part, parent_ids):
        a,b=set(part['train_ids']),set(part['eval_ids']); assert len(a)==len(part['train_ids']) and len(b)==len(part['eval_ids']);assert not a&b and a|b==set(parent_ids)
        af={train[x]['family_id'] for x in a}; bf={train[x]['family_id'] for x in b};assert not af&bf and af==set(part['train_families']) and bf==set(part['eval_families'])
        assert group_hash(af)==part['train_group_sha256'] and group_hash(bf)==part['heldout_group_sha256']
        ac=Counter(train[x]['label'] for x in a);bc=Counter(train[x]['label'] for x in b)
        assert set(ac)==set(bc)==set(LABELS) and dict(ac)==part['train_classes'] and dict(bc)==part['eval_classes']
        return dict(fold=part['fold'],train=len(a),eval=len(b),train_families=len(af),eval_families=len(bf),train_classes=dict(ac),eval_classes=dict(bc))
    outer=[];all_eval=[]
    for part in plan['outer']:
        p=partition(part,train);all_eval.extend(part['eval_ids']);inner_eval=[];inners=[]
        for sub in part['inner']:
            inners.append(partition(sub,part['train_ids']));inner_eval.extend(sub['eval_ids'])
        assert Counter(inner_eval)==Counter(part['train_ids'])
        outer.append({**p,'inner':inners})
    assert Counter(all_eval)==Counter(train.keys())
    return outer

def verify_rows(rows,part,gold,plan_hash,phase,system):
    ids=[r['id'] for r in rows]; expected=part['eval_ids']
    assert Counter(ids)==Counter(expected)
    for r in rows:
        assert r['gold']==gold[r['id']]['label'] and r['family_id']==gold[r['id']]['family_id']
        assert r['fold_plan_sha256']==plan_hash and r['train_group_sha256']==part['train_group_sha256'] and r['heldout_group_sha256']==part['heldout_group_sha256']
        assert r['phase']==phase and r['system']==system
        assert r['family_id'] not in part['train_families'] and r['family_id'] in part['eval_families']
        if r['logits'] is not None: argmax(r)

def verify_checkpoint(folder,plan,gold,plan_hash,root,corpus_sha,protocol_sha):
    done=load_json(folder/'complete.json');ident=done['identity'];system=ident['system'];fold=ident['fold'];part=plan['outer'][fold-1]
    assert ident['plan_sha256']==plan_hash and ident['corpus_sha256']==corpus_sha and ident['protocol_sha256']==protocol_sha and ident['gate1_commit']=='710dc60a674f278e93ad538f01f9c7760bdea774'
    for name,sha in done['files'].items(): assert digest(folder/name)==sha,(folder,name)
    for name,sha in ident.get('source_sha256',{}).items(): assert digest(root/name)==sha,name
    grid=load_json(folder/'grid.json');outer=load_jsonl(folder/'outer_eval.jsonl');verify_rows(outer,part,gold,plan_hash,'outer_eval',system)
    assert all(r['outer_fold']==fold and r['inner_fold'] is None for r in outer)
    report=dict(system=system,fold=fold,marker_sha256=digest(folder/'complete.json'),source_files_checked=len(ident.get('source_sha256',{})),files_checked=len(done['files']))
    if system in ('B0','B1'):
        actual=score(outer,lambda r:r['prediction']);equal_metrics(grid['outer'],actual)
        report['stage']=grid['raw_or_guard_stage'];report['outer']=actual
        if system=='B0':assert all(r['logits'] is None for r in outer)
        else:report['raw_outer']=score(outer,argmax)
    else:
        assert grid['config']==ident
        inner=load_jsonl(folder/'inner_oof.jsonl')
        for sub in part['inner']:
            rows=[r for r in inner if r['inner_fold']==sub['fold']];verify_rows(rows,sub,gold,plan_hash,'inner_oof',system)
        assert len(inner)==len(part['train_ids']) and all(r['outer_fold']==fold for r in inner)
        actual=score(outer,argmax);equal_metrics(grid['raw_outer'],actual)
        for candidate in grid['grid']:equal_metrics(candidate,metrics_confusion(candidate['confusion']))
        chosen=min(grid['grid'],key=lambda c:(c['mean_cost'],-c['macro_f1'],c['C']));assert chosen['C']==grid['selected_C'];equal_metrics(chosen,score(inner,argmax))
        assert set(r['config_id'] for r in inner+outer)=={f"{system}-C{chosen['C']:g}"}
        art=grid['artifact'];model=load_json(folder/'model_raw.json');bg=load_json(folder/'background_raw.json')
        assert art['model_sha256']==digest(folder/'model_raw.json')==bg['model_sha256'];assert art['background_sha256']==digest(folder/'background_raw.json')
        assert bg['n']==len(part['train_ids']) and len(bg['means'])==len(model['blocks'])==5
        assert all(len(b['vocab'])==len(m) for b,m in zip(model['blocks'],bg['means'],strict=True))
        report.update(stage='raw_argmax',outer=actual,inner=score(inner,argmax),selected_C=chosen['C'],grid_confusions_checked=len(grid['grid']),model_bytes=art['model_bytes'],background_bytes=art['background_bytes'],reported_portable_max_logit_error=art['max_logit_error'])
    return report

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--folder',type=Path,action='append',required=True);args=p.parse_args()
    corpus=args.repo/'research/v5/data/intent_corpus.csv';proto=args.repo/'docs/ai/EVAL_PROTOCOL.md';gold={r['id']:r for r in csv.DictReader(corpus.open(encoding='utf8'))};plan=load_json(args.plan)
    assert len(gold)==1650
    plan_hash=digest(args.plan);corpus_sha=digest(corpus);proto_sha=digest(proto)
    assert corpus_sha=='dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878' and proto_sha=='49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5'
    checks=verify_plan(plan,gold)
    reports=[verify_checkpoint(f,plan,gold,plan_hash,args.repo,corpus_sha,proto_sha) for f in args.folder]
    print(json.dumps(dict(corpus_sha256=corpus_sha,protocol_sha256=proto_sha,plan_sha256=plan_hash,outer_partitions=checks,folds=reports),indent=2,sort_keys=True))

if __name__=='__main__':main()
