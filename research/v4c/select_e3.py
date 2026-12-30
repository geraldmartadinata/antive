"""Reproduce E3 parent rank and 441-grid aggregate from private OOF metadata.

This command reads only held-new training replay CSV and provenance, never
human_val or source text. It writes public aggregate-only JSON/gzip. Do not run
more than one candidate-validation experiment; this is deterministic OOF replay.
"""
from pathlib import Path
import argparse
import gzip,hashlib,json
from research.v4c import thresholds as t

def require(condition, message):
    if not condition:
        raise ValueError(message)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol",type=Path,required=True)
    for candidate in ("e1","e2"):
     for name in ("plan","replay","provenance"):
      parser.add_argument(f"--{candidate}-{name}",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    protocol=args.protocol.read_bytes()
    expected='42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12'
    def sha(raw): return hashlib.sha256(raw).hexdigest()
    require(sha(protocol)==expected, 'Frozen protocol SHA mismatch')
    rows_by_parent={}
    raws={}
    metrics={}
    for parent in ('E1','E2'):
        tag=parent.lower()
        pr=t.strict_json(getattr(args,tag+"_provenance").read_bytes())
        raw=getattr(args,tag+"_replay").read_bytes()
        plan=getattr(args,tag+"_plan").read_bytes()
        require(pr['parent_experiment']==parent, 'Wrong parent experiment')
        hashes=t.verify_provenance(pr,protocol,plan,raw,expected)
        rows=t.load_rows(plan,raw)
        baseline=t.stats(t.confusion(rows,lambda r:r['e0_http']))
        original=t.stats(t.confusion(rows,lambda r:r['http_original']))
        # exact arithmetic and identical E0 row outcomes verified later
        rows_by_parent[parent]=rows
        raws[parent]=(pr,plan,raw)
        metrics[parent]=(baseline,original,hashes)
    e1,e2=rows_by_parent['E1'],rows_by_parent['E2']
    identity=lambda r:(r['id'],r['family_id'],r['gold'],r['source'],r['fold'],r['e0_http'])
    require([identity(r) for r in e1] == [identity(r) for r in e2], 'E0 comparison mismatch')
    require(metrics['E1'][2]['fold_plan_sha256']==metrics['E2'][2]['fold_plan_sha256'], 'Fold plan mismatch')
    require(raws['E1'][0]['v4fix_sha']==raws['E2'][0]['v4fix_sha']=='c359c31559994da42b400b2b0e9afc6de024addc', 'Baseline runtime mismatch')
    require(raws['E1'][0]['e0_predictions_sha256']==raws['E2'][0]['e0_predictions_sha256'], 'E0 replay identity mismatch')
    require(raws['E1'][0]['evaluation_day']==raws['E2'][0]['evaluation_day'], 'Replay date mismatch')
    ceiling=metrics['E1'][0]['false_expense']
    feasible=[p for p in ('E1','E2') if metrics[p][1]['false_expense'] <= ceiling]
    def rank(p):
        m=metrics[p][1]
        key=(m['expense_correct'],m['_exact_f1'],p=='E1')
        return key if feasible else (-m['false_expense'],)+key
    selected=max(feasible or ('E1','E2'),key=rank)
    parent_evidence={'selected_parent':selected,
                     'scope':'held-new family OOF only; original thresholds expense=.55 purchase=.70; no human_val',
                     'n':len(e1),'family_count':len({r['family_id'] for r in e1}),
                     'comparators_same_rows_e0':True,
                     'e0_fe_ceiling':ceiling,'e0':t.public(metrics['E1'][0]),
                     'original_candidates':{p:{'feasible':p in feasible,'http':t.public(metrics[p][1]),**metrics[p][2]} for p in ('E1','E2')},
                     'feasible_parents':feasible,'v4fix_sha':raws['E1'][0]['v4fix_sha'],
                     'e0_predictions_sha256':raws['E1'][0]['e0_predictions_sha256'],
                     'evaluation_day':raws['E1'][0]['evaluation_day']}
    pr,plan,raw=raws[selected]
    report=t.build_report(pr,protocol,plan,raw,expected)
    report['parent_choice']=parent_evidence
    report['direct_http_parity_status']='PENDING_A5_ALL_HELD_NEW'
    # No row IDs, texts, predictions vectors, private tables in aggregate JSON.
    raw_json=(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()
    archive=gzip.compress(raw_json,mtime=0)
    summary={k:v for k,v in report.items() if k!='grid'}
    summary['full_report_sha256']=sha(raw_json)
    summary['full_report_uncompressed_bytes']=len(raw_json)
    summary['full_report_gzip_sha256']=sha(archive)
    summary['full_report_gzip_bytes']=len(archive)
    summary['grid_rows']=len(report['grid'])
    summary['source_code_commit']='d09cbe17d394f1a4d8e99187c4d2d7f0d7e4d9f9'
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/"selection.json.gz").write_bytes(archive)
    (args.output/"selection_summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"parent":selected,"n":summary["n"],"selected":summary["selected"],"full_report_sha256":summary["full_report_sha256"],"full_report_gzip_sha256":summary["full_report_gzip_sha256"]},ensure_ascii=False,allow_nan=False))

if __name__ == '__main__':
    main()
