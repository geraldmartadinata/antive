"""Independently reconstruct V4c E1 fixed plan from authorized private sources.

Read-only. Outputs aggregate/hash only, no plan rows, source text, validation
data or fitting. Must run in the same sklearn version as plan.
"""
import argparse,csv,io,json,hashlib,collections,pathlib,subprocess
from sklearn.model_selection import StratifiedGroupKFold
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--repo",required=True,type=pathlib.Path)
parser.add_argument("--runtime",required=True,type=pathlib.Path)
parser.add_argument("--plan-dir",required=True,type=pathlib.Path)
a=parser.parse_args()
root=a.repo.resolve()
rt=a.runtime.resolve()
p=a.plan_dir.resolve()
m=json.loads((p/"plan.json").read_bytes())
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def c(p):
    with p.open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))
def b(rows,fields):
    s=io.StringIO(newline="");w=csv.DictWriter(s,fieldnames=fields,extrasaction="ignore",lineterminator="\n");w.writeheader();w.writerows(rows);return s.getvalue().encode()
def digest(x):return hashlib.sha256(x).hexdigest()
srcs=[("legacy","research/v5/wip/archive/v4/training/fit.csv"),("human_dev","research/v4c/data/human_dev.csv"),("colloquial_train","research/v4c/data/colloquial_train.csv")]
allr=[]
for coh,path in srcs:
    for r in c(root/path):
        fam=("legacy:" if coh=="legacy" else "new:")+r["group" if coh=="legacy" else "family_id"]
        source=r["source"] if coh=="legacy" else coh
        allr.append({"id":r["id"],"family_id":fam,"gold":r["label"],"text":r["text"],"source":source,"cohort":coh,"sample_weight":3.0 if coh=="legacy" and source.startswith("ID_") else 1.0,"fold":0})
new=allr[4089:];g=[r["family_id"] for r in new];l=[r["gold"] for r in new]
for f,(tr,held) in enumerate(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=1216).split(l,l,g),1):
    assert not ({g[i] for i in tr}&{g[i] for i in held})
    for i in held:new[i]["fold"]=f
fields=("id","family_id","gold","source","fold")
csv_full=b(allr,fields);csv_selection=b(new,fields);fit=b(allr,("id","family_id","gold","text","source","cohort","sample_weight"))
groups=collections.defaultdict(set)
for r in new:groups[r["family_id"]].add(r["fold"])
fold_counts={str(f):collections.Counter(r["gold"] for r in new if r["fold"]==f) for f in range(1,6)}
fit_sizes={str(f):len(allr)-sum(fold_counts[str(f)].values()) for f in range(1,6)}
runtime_commit=subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"]).decode().strip()
checks={"source_hash_exact_all":all(sha(root/path)==m["source_hashes"][path] for _,path in srcs),"full_plan_exact_bytes":csv_full==(p/"plan.csv").read_bytes(),"selection_exact_bytes":csv_selection==(p/"selection_plan.csv").read_bytes(),"fit_hash_matches":digest(fit)==m["fit_sha256"],"full_plan_hash_exact":digest(csv_full)==m["plan_sha256"],"selection_hash_exact":digest(csv_selection)==m["selection_plan_sha256"],"protocol_hash_exact":sha(root/"docs/ai/V4C_PROTOCOL.md")==m["protocol"]["sha256"],"runner_hash_exact":sha(root/"research/v4c/src/train.py")==m["runner_sha256"],"manifest_hash_exact":sha(p/"plan.json")=="a74a0547770921b344ef463798d5c682cefe83dd900096c6d0e0bbc7300f2c6b","unique_all_ids":len({r["id"] for r in allr})==len(allr),"new_family_one_fold":len(groups)==240 and all(len(v)==1 and next(iter(v)) in range(1,6) for v in groups.values()),"all_labels_each_fold":all(set(x)=={"purchase","expense","clarify"} for x in fold_counts.values()),"legacy_all_fold0":len(allr[:4089])==4089 and all(r["cohort"]=="legacy" and r["fold"]==0 for r in allr[:4089]),"no_raw_validation_files":not any((root/"research/v4c/data"/x).exists() for x in ["human_val.csv","kalimat-manusia-120.csv"]),"runtime_pin":runtime_commit==m["runtime"]["commit"],"runtime_model_hash":sha(rt/"antive/ai/ml/antive_intent/model_v4.json")==m["runtime"]["v4_model_sha256"],"runtime_background_hash":sha(rt/"antive/ai/explain/background.json")==m["runtime"]["v4_background_sha256"],"runtime_core_hash":sha(rt/"antive/ai/ml/antive_intent/__init__.py")==m["runtime"]["core_sha256"],"runtime_signals_hash":sha(rt/"antive/ai/ml/antive_intent/signals.py")==m["runtime"]["signals_sha256"]}
out={"checks":checks,"plan_sha256":digest(csv_full),"selection_plan_sha256":digest(csv_selection),"fit_sha256":digest(fit),"manifest_sha256":sha(p/"plan.json"),"n":len(allr),"n_new":len(new),"families_new":len(groups),"held_fold_label_counts":fold_counts,"fit_n_by_fold":fit_sizes,"runtime_commit":runtime_commit,"manifest_recipe":m["recipe"],"source_hashes":m["source_hashes"]}
print(json.dumps(out,sort_keys=True));assert all(checks.values())
