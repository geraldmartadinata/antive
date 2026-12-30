"""Compile and audit the V5 fictional corpus; stdlib only, no model training.

Run: python -m research.v5.src.data_build --check
To regenerate committed outputs: python -m research.v5.src.data_build
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

SEED = 20261230
LABELS = ("purchase", "expense", "clarify")
COLS = ("id", "text", "label", "sub_reason", "family_id", "source", "author_type", "slice", "split")
REQUIRED = {"promo/FOMO","paylater/cicilan","negasi","slang/typo","tanpa_kata_kerja","pembayaran_gagal","pihak_ketiga","di_luar_topik"}
SUBREASONS = {"ambigu","di_luar_topik","tanya_informasi","transaksi_campuran"}
REPLACEMENTS = [["aku","gw"],["gue","gw"],["sudah","udah"],["belum","blm"],["tadi","td"],["barusan","brsn"],["kemarin","kmrn"],["ingin","pgn"],["pengen","pgn"],["mau","mw"],["sedang","lg"],["lagi","lg"],["untuk","buat"],["karena","krn"],["dengan","pake"],["uangku","duitku"],["rekeningku","rek ku"],["membayar","bayar"],["pembayaran","byran"],["biaya","ongkos"],["bagaimana","gmn"],["kenapa","knp"],["berapa","brp"],["harga","hrg"],["satu","1"],["bulan","bln"],["minggu","mgg"],["teman","temen"],["tidak","gak"],["terima","trm"],["saldo","sld"],["bukan","bkn"],["rencana","plan"],["pertimbangkan","timbang"],["transaksi","trx"],["keluar","kluar"],["transfer","tf"]]
TAGS = ["nih","ya","deh","sih","kok","btw","eh","oh","iya","oke"]

def fnv(text):
    h=2166136261
    # FNV-1a over UTF-16 little-endian code units, fixed seeded split.
    data=text.encode("utf-16-le")
    for i in range(0,len(data),2):
        h=((h ^ (data[i] | data[i+1]<<8))*16777619)&0xffffffff
    return h

def norm(text):
    return " ".join(unicodedata.normalize("NFKC",text).lower().split())

def augment(template, fid, variant):
    matches=[(a,b) for a,b in REPLACEMENTS if re.search(r"\b"+re.escape(a)+r"\b",template,re.I)]
    matches.sort(key=lambda p:(fnv(f"{SEED}|{fid}|{variant}|{p[0]}"),p[0]))
    out=template
    for a,b in matches[:2]:
        out=re.sub(r"\b"+re.escape(a)+r"\b",b,out,count=1,flags=re.I)
    tag=TAGS[fnv(f"{SEED}|tag|{fid}|{variant}")%len(TAGS)]
    if tag in {"btw","eh","oh","iya","oke"}:
        return tag+", "+out[0].lower()+out[1:]
    if out[-1] in "?.!":
        return out[:-1]+" "+tag+out[-1]
    return out+" "+tag

def decode_families(sources, excluded):
    all_families=[]
    for label in LABELS:
        for line_no,line in enumerate(sources[label].splitlines(),1):
            fields=line.split("\t")
            expected=6 if label=="clarify" else 5
            if len(fields)!=expected:
                raise ValueError(f"{label}:{line_no}: {len(fields)} fields; expected {expected}")
            slice_,item,*phrases=fields
            sub=phrases.pop() if label=="clarify" else ""
            if label=="clarify" and sub not in SUBREASONS:
                raise ValueError(f"{label}:{line_no}: sub_reason {sub}")
            fid=label[0].upper()+f"{line_no:03d}"
            if len(set(phrases))!=3 or any("{item}" not in phrase for phrase in phrases):
                raise ValueError(f"{fid}: authorship variants not unique or undeclared item")
            family=dict(fid=fid,label=label,slice=slice_,item=item,sub_reason=sub,phrases=phrases)
            all_families.append(family)
    all_ids={f["fid"] for f in all_families}
    assert set(excluded)<=all_ids
    families=[f for f in all_families if f["fid"] not in excluded]
    assert Counter(f["label"] for f in families)=={label:110 for label in LABELS}
    return families,all_families

def csv_bytes(rows, fields):
    buf=io.StringIO(newline="")
    writer=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n",extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")

def token_mask(row,item):
    text=norm(row["text"]).replace(norm(item)," ITEM ")
    text=re.sub(r"\b(?:rp|idr)\s*(?=\d)","",text,flags=re.I)
    text=re.sub(r"\d+(?:[.,]\d+)*\s*(?:ribu|juta|rb|jt|k|x|persen|%|rupiah|perak)?"," NUM ",text,flags=re.I)
    text=re.sub(r"\b(?:nol|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|seratus|seribu|puluh|ratus|ribu|juta|setengah)\b"," NUM ",text,flags=re.I)
    return frozenset(re.findall(r"[a-z0-9]+",text.lower()))

def build(sources, excluded):
    families,all_families=decode_families(sources,excluded)
    rows=[]
    fm=[]
    items={}
    for label in LABELS:
        # SHA-256 ranking avoids correlated neighboring FNV identifiers. Reserve slice diversity
        # within each label first; mandatory slices take precedence, then fill from all families.
        def rank(f):
            return (hashlib.sha256(f"{SEED}|split|{f['fid']}".encode()).digest(),f["fid"])
        group=sorted((f for f in families if f["label"]==label),key=rank)
        by_slice=defaultdict(list)
        for f in group:
            by_slice[f["slice"]].append(f)
        representatives=[v[0] for v in by_slice.values()]
        representatives.sort(key=lambda f:(f["slice"] not in REQUIRED,rank(f)))
        dev={f["fid"] for f in representatives[:10]}
        for f in group:
            if len(dev)>=10: break
            dev.add(f["fid"])
        for f in (f for f in families if f["label"]==label):
            fid=f["fid"]; family_id="v5-"+fid.lower(); split="dev" if fid in dev else "train"
            items[family_id]=f["item"]
            phrases=f["phrases"]+[augment(f["phrases"][0],fid,4),augment(f["phrases"][1],fid,5)]
            fm.append(dict(family_id=family_id,label=label,sub_reason=f["sub_reason"],slice=f["slice"],masked_item=f["item"],split=split,authored_rows=3,augmented_rows=2,source_file=f"research/v5/data/{label}_families.tsv",source_line=int(fid[1:])))
            for i,t in enumerate(phrases,1):
                rows.append(dict(id=f"{fid}-{i}",text=t.replace("{item}",f["item"]),label=label,sub_reason=f["sub_reason"],family_id=family_id,source="a2_synthetic_v1",author_type="synthetic_ai",slice=f["slice"],split=split))
    # Exact text and normalized duplicate check.
    assert len(set(r["id"] for r in rows))==len(rows)
    assert len({r["text"] for r in rows})==len(rows)
    assert len({norm(r["text"]) for r in rows})==len(rows)
    groups=defaultdict(set)
    for r in rows:
        groups[r["family_id"]].add(r["split"])
    assert len(groups)==330 and all(len(s)==1 for s in groups.values())
    train=[r for r in rows if r["split"]=="train"]; dev=[r for r in rows if r["split"]=="dev"]
    assert len(train)==1500 and len(dev)==150
    assert len({r["family_id"] for r in train})==300 and len({r["family_id"] for r in dev})==30
    assert Counter(r["label"] for r in train)=={label:500 for label in LABELS}
    assert Counter(r["label"] for r in dev)=={label:50 for label in LABELS}
    assert REQUIRED<={r["slice"] for r in rows}
    assert REQUIRED<={r["slice"] for r in dev}
    assert all(1<=len(r["text"])<=500 for r in rows)
    assert not any(re.search(r"@|\b(?:\+?62|08)\d{8,}\b|\b\d{10,}\b",r["text"]) for r in rows)
    masks=[token_mask(r,items[r["family_id"]]) for r in rows]
    pairs=[]
    for i,j in combinations(range(len(rows)),2):
        a,b=masks[i],masks[j]
        al,bl=len(a),len(b)
        if not max(al,bl) or min(al,bl)*5<max(al,bl)*4: continue
        inter=len(a&b); union=al+bl-inter
        if inter*5<union*4: continue
        ri,rj=rows[i],rows[j]
        same=ri["family_id"]==rj["family_id"]
        pairs.append(dict(id_a=ri["id"],id_b=rj["id"],jaccard=f"{inter/union:.6f}",family_a=ri["family_id"],family_b=rj["family_id"],split_a=ri["split"],split_b=rj["split"],label_a=ri["label"],label_b=rj["label"],masked_a=" ".join(sorted(a)),masked_b=" ".join(sorted(b)),review="same_family: authored/augmented paraphrase; grouped" if same else "REVIEW_REQUIRED"))
    cross=[p for p in pairs if p["family_a"]!=p["family_b"]]
    assert not cross, f"Cross-family pairs require review: {cross[:10]}"
    sample=sorted(rows,key=lambda r:hashlib.sha256(f"{SEED}|label-review|{r['id']}".encode()).digest())[:100]
    artifacts={
        "intent_corpus.csv":csv_bytes(rows,COLS),
        "family_manifest.csv":csv_bytes(fm,("family_id","label","sub_reason","slice","masked_item","split","authored_rows","augmented_rows","source_file","source_line")),
        "near_duplicate_pairs.csv":csv_bytes(pairs,("id_a","id_b","jaccard","family_a","family_b","split_a","split_b","label_a","label_b","masked_a","masked_b","review")),
        # Gold labels intentionally excluded to support independent review before comparison.
        "label_review_sample.csv":csv_bytes(sample,("id","text")),
    }
    manifest=dict(schema=1,seed=SEED,new_fictional_only=True,source_families=len(all_families),selected_families=len(families),unused_families=len(excluded),
                  rows=len(rows),train_rows=len(train),dev_rows=len(dev),train_families=300,dev_families=30,
                  authored_rows=990,augmented_rows=660,exact_duplicates=0,normalized_duplicates=0,
                  pair_comparisons=len(rows)*(len(rows)-1)//2,masked_jaccard_ge_0_8=len(pairs),cross_family_pairs=len(cross),
                  cross_split_pairs=sum(p["split_a"]!=p["split_b"] for p in pairs),
                  review_sample_rows=len(sample),labels=dict(Counter(r["label"] for r in rows)),
                  split_labels={split:dict(Counter(r["label"] for r in rows if r["split"]==split)) for split in ("train","dev")},
                  slices=dict(sorted(Counter(r["slice"] for r in rows).items())),
                  dev_slices=dict(sorted(Counter(r["slice"] for r in dev).items())),
                  train_slices=dict(sorted(Counter(r["slice"] for r in train).items())),
                  dev_slices_by_label={label:dict(sorted(Counter(r["slice"] for r in dev if r["label"]==label).items())) for label in LABELS},
                  split_algorithm="SHA256 seed ranking per label with prioritized unique-slice representatives then fill",
                  clarify_subreasons=dict(sorted(Counter(r["sub_reason"] for r in rows if r["label"]=="clarify").items())),
                  sha256={name:hashlib.sha256(data).hexdigest() for name,data in artifacts.items()},
                  source_sha256={label:hashlib.sha256(src.encode()).hexdigest() for label,src in sources.items()},
                  label_review_status="PENDING_INDEPENDENT_A6",training_status="NOT_STARTED")
    artifacts["corpus_manifest.json"]=(json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
    return artifacts,manifest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Verify exact generated bytes without writing")
    args=parser.parse_args()
    data_path=Path(__file__).resolve().parents[1]/"data"
    # Read exact UTF-8 source bytes, including newline, to match recorded hashes.
    sources={label:(data_path/f"{label}_families.tsv").read_bytes().decode("utf-8") for label in LABELS}
    excluded=json.loads((data_path/"family_selection.json").read_text(encoding="utf-8"))["excluded"]
    artifacts,manifest=build(sources,excluded)
    for name,data in artifacts.items():
        path=data_path/name
        if args.check:
            if path.read_bytes()!=data: raise SystemExit(f"mismatch: {path}")
        else: path.write_bytes(data)
    print(json.dumps(manifest,ensure_ascii=False,sort_keys=True))
    print("PASS: V5 fictional corpus", "byte verification" if args.check else "generated")

if __name__=="__main__":
    main()
