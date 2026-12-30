"""Independent corpus review tools: numbered sample without label/ID and pair audit."""
import argparse,csv,itertools,json,random,re,unicodedata
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

SEED=1216

def normalize(s): return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())

def mask(row, name):
    text=normalize(row['text']).replace(normalize(name),' item ')
    text=re.sub(r'\b(rp|idr)\s*(?=\d)','',text)
    text=re.sub(r'[0-9]+([.,][0-9]+)*\s*(ribu|juta|rb|jt|k|x|persen|%|rupiah|perak)?',' num ',text)
    text=re.sub(r'\b(nol|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|seratus|seribu|puluh|ratus|ribu|juta|setengah)\b',' num ',text)
    return set(re.findall('[a-z0-9]+',text))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('data',type=Path);p.add_argument('--sample',action='store_true');args=p.parse_args()
    file=args.data/'intent_corpus.csv'
    rows=list(csv.DictReader(file.open(encoding='utf8')))
    if args.sample:
        for idx,row in enumerate(random.Random(SEED).sample(rows,100),1): print(f"{idx:03d} {row['text']}")
        return
    fm={r['family_id']:r for r in csv.DictReader((args.data/'family_manifest.csv').open(encoding='utf8'))}
    by_id={r['id']:r for r in rows};groups=defaultdict(set)
    for r in rows:groups[r['family_id']].add(r['split'])
    masks=[mask(r,fm[r['family_id']]['masked_item']) for r in rows]
    pairs=[]
    for (i,a),(j,b) in itertools.combinations(enumerate(masks),2):
        if a|b and len(a&b)/len(a|b)>=.8:pairs.append((rows[i]['id'],rows[j]['id']))
    expected={(r['id_a'],r['id_b']) for r in csv.DictReader((args.data/'near_duplicate_pairs.csv').open(encoding='utf8'))}
    report=dict(sha256=sha256(file.read_bytes()).hexdigest(),n=len(rows),n_id=len(by_id),n_family=len(groups),exact_duplicates=len(rows)-len({r['text'] for r in rows}),normalized_duplicates=len(rows)-len({normalize(r['text']) for r in rows}),overlap_families=sum(len(v)>1 for v in groups.values()),near_pair_n=len(pairs),near_pairs_match_manifest=set(pairs)==expected,cross_family=sum(by_id[a]['family_id']!=by_id[b]['family_id'] for a,b in pairs),cross_split=sum(by_id[a]['split']!=by_id[b]['split'] for a,b in pairs),split_labels={s:dict(Counter(x['label'] for x in rows if x['split']==s)) for s in ('train','dev')},split_slices={s:dict(Counter(x['slice'] for x in rows if x['split']==s)) for s in ('train','dev')})
    print(json.dumps(report,indent=2,ensure_ascii=False))
    if report['exact_duplicates'] or report['normalized_duplicates'] or report['overlap_families'] or report['cross_family'] or report['cross_split'] or not report['near_pairs_match_manifest']:
        raise SystemExit(1)

if __name__=='__main__':main()
