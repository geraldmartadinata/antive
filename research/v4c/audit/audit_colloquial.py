"""Read-only V4c corpus QA against human_dev and nine historical public sets.

No human_val path, text output, fit, evaluation, or network. The val-overlap
count is separately supplied by A2's deterministic audit. This script prints
aggregate only, and exits nonzero on a failed invariant.
"""
import argparse,csv,hashlib,json,unicodedata,re,collections,sys,pathlib,itertools
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--repo",type=pathlib.Path,required=True)
p.add_argument("--human-dev",type=pathlib.Path,required=True)
p.add_argument("--corpus",type=pathlib.Path,required=True)
p.add_argument("--audit",type=pathlib.Path,required=True)
a=p.parse_args()
base=a.repo.resolve()
sys.path.insert(0,str(base))
from antive.ai.ml.antive_intent.v3.intent import normalized as v4norm
human=a.human_dev.resolve()
synth=a.corpus.resolve()
if human.name!="human_dev.csv" or synth.name!="colloquial_train.csv":
    raise ValueError("Only pinned human_dev and colloquial corpus paths accepted")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    if p.suffix==".jsonl":return [json.loads(x) for x in p.read_text().splitlines()]
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def norm(t):return " ".join(re.findall(r"\w+",unicodedata.normalize("NFKC",t).casefold()))
def tok(t):return set(norm(re.sub(r"\d+(?:[.,]\d+)*"," n ",t)).split())
def jac(a,b):return len(a&b)/len(a|b) if a|b else 0.0
if sha(human)!="5edac08e83d4fb96f165e3d20c5139ee61d1f73d35b35bae09e8f13379af04ee" or sha(synth)!="e317539405374e62242ff8e8cac0d028a43550bd7c67a74899b9d802234b8569":
    raise ValueError("Pinned human_dev/corpus hash mismatch")
dev=read(human);corpus=read(synth);allr=dev+corpus;d={r["family_id"]:r for r in dev};tags=[(r["family_id"],tok(r["text"])) for r in allr]
counts=collections.Counter(r["label"] for r in corpus); sources=collections.Counter(r["source"] for r in corpus)
derived=[r for r in corpus if r["source"]=="ai_from_human_dev"]; contrast=[r for r in corpus if r["source"]=="ai_scenario"]
rows_by_fam=collections.defaultdict(list)
for r in contrast:rows_by_fam[r["family_id"]].append(r)
checks={"sha_matches":sha(synth)=="e317539405374e62242ff8e8cac0d028a43550bd7c67a74899b9d802234b8569",
"dev_hash_matches":sha(human)=="5edac08e83d4fb96f165e3d20c5139ee61d1f73d35b35bae09e8f13379af04ee",
"min_rows":len(corpus)>=600,"min_families":len({r["family_id"] for r in corpus})>=200,"min_label_counts":all(counts[l]>=200 for l in ("purchase","expense","clarify")),
"ids_unique":len({r["id"] for r in allr})==len(allr),"normalized_unique":len({norm(r["text"]) for r in allr})==len(allr),
"v4_norm_unique":len({v4norm(r["text"]) for r in allr})==len(allr),"valid_lineage":all(r["family_id"]==r["derived_from_family_id"] and r["family_id"] in d and d[r["family_id"]]["label"]==r["label"] for r in derived),
"contrast_triplets":all(len(rr)==3 and {r["label"] for r in rr}=={"purchase","expense","clarify"} for rr in rows_by_fam.values()),"contrast_no_dev_family":not(set(rows_by_fam)&set(d)),
"all_ai":all(r["author_type"]=="synthetic_ai" for r in corpus),"all_expected_source":len(derived)+len(contrast)==len(corpus)}
pairs=0;near=0;mx=0.
for (a,x),(b,y) in itertools.combinations(tags,2):
    if a==b:continue
    j=jac(x,y);pairs+=1;near+=j>=.8;mx=max(mx,j)
checks["cross_family_near_zero"]=near==0
oldsrc=json.load(a.audit.open())["historical_sources"]; history={}
ctags=[tok(r["text"]) for r in corpus]; cnorm={v4norm(x["text"]) for x in corpus}; simple={norm(x["text"]) for x in corpus}
for p,rec in oldsrc.items():
    src=base/p; old=read(src); n={norm(x["text"]) for x in old}; v={v4norm(x["text"]) for x in old}; otags=[tok(x["text"]) for x in old]; near_count=0; maxj=0.
    for x in ctags:
        for y in otags:
            j=jac(x,y);near_count+=j>=.8; maxj=max(maxj,j)
    history[p]={"n":len(old),"sha_match":sha(src)==rec["sha256"],"v4_norm_overlap":len(v&cnorm),"norm_overlap":len(n&simple),"pairs":len(corpus)*len(old),"near_ge_0_8":near_count,"max_jaccard":maxj}
checks["history_no_overlap"]=all(x["sha_match"] and not(x["v4_norm_overlap"] or x["norm_overlap"] or x["near_ge_0_8"]) for x in history.values())
patterns={"email":r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b","phone":r"(?<!\d)(?:\+?62[\s.-]*8|08)(?:[\s.-]*\d){8,12}(?!\d)","labeled_identifier":r"(?i)\b(?:nim|nik|npwp|no(?:mor)?[ .]*(?:rekening|hp|telepon|telp)|ktp|paspor)\s*[:#= -]*\d{5,}","credential":r"(?i)\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|(?:api[_ -]?key|password|secret|token)\s*[:=]\s*[^\s]{8,})","address":r"(?i)\b(?:jalan|jl\.?|gang|komplek|perumahan)\s+[\w .-]{2,50}\s+(?:no\.?|nomor|blok|rt\b|rw\b)\s*\d+","card":r"(?<!\d)(?:\d[ -]?){15,18}(?!\d)","unlabeled_10digit":r"(?<!\d)\d{10}(?!\d)"}
priv={k:sum(bool(re.search(rgx,v)) for r in corpus for v in r.values()) for k,rgx in patterns.items()};checks["privacy_zero"]=not any(priv.values())
out={"checks":checks,"csv_sha256":sha(synth),"n_ai":len(corpus),"ai_by_label":counts,"ai_by_source":sources,"n_ai_families":len({r["family_id"] for r in corpus}),"n_new":len(allr),"n_new_families":len({r["family_id"] for r in allr}),"derived_families":len({r["family_id"] for r in derived}),"contrast_families":len(rows_by_fam),"cross_family":{"pairs":pairs,"near":near,"max":mx},"historical":history,"historical_pairs":sum(x["pairs"] for x in history.values()),"privacy_fields":priv}
print(json.dumps(out,sort_keys=True));assert all(checks.values())
