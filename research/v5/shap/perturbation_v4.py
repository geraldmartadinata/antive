"""Frozen V4 open synthetic perturbation audit; see PERTURBATION_PROTOCOL.md."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev

from antive.ai.explain import antive_shap as e
from antive.ai.explain.contrast import FAMILIES
from antive.ai import extract

# Five deliberately simple fictional product substitutions. Each tuple:
# original, alternate, original price, alternate price. No private text.
PRODUCTS = [
    ("sepatu", "sandal", "275rb", "395rb"),
    ("buku", "pensil", "45rb", "65rb"),
    ("laptop", "tablet", "4jt", "6jt"),
    ("tas", "jaket", "250rb", "320rb"),
    ("kopi", "teh", "32rb", "48rb"),
]
# Base, negated, time-before, time-after. Time pair differs only in cue.
# Do not optimize these authored examples after observing model results.
TEMPLATES = [
    ("aku mau beli {item} {price} besok", "aku tidak mau beli {item} {price} besok",
     "besok aku beli {item} {price}", "tadi aku beli {item} {price}"),
    ("gue pengen pesan {item} seharga {price}", "gue nggak pengen pesan {item} seharga {price}",
     "aku pesan {item} {price} nanti", "aku pesan {item} {price} kemarin"),
    ("rencana saya mau beli {item} {price}", "rencana saya bukan mau beli {item} {price}",
     "aku bayar {item} {price} besok", "aku bayar {item} {price} tadi"),
    ("mau checkout {item} {price} minggu depan", "gak mau checkout {item} {price} minggu depan",
     "minggu depan aku checkout {item} {price}", "kemarin aku checkout {item} {price}"),
    ("aku lagi pengin ambil {item} {price} di toko", "aku lagi tidak pengin ambil {item} {price} di toko",
     "aku ambil {item} {price} lusa", "aku ambil {item} {price} tadi"),
    ("aku sudah bayar {item} {price} tunai", "aku belum bayar {item} {price} tunai",
     "nanti aku bayar {item} {price} tunai", "kemarin aku bayar {item} {price} tunai"),
    ("barusan gue beli {item} {price}", "barusan gue batal beli {item} {price}",
     "nanti gue beli {item} {price}", "barusan gue beli {item} {price}"),
    ("aku udah transfer {price} buat {item}", "aku belum transfer {price} buat {item}",
     "besok aku transfer {price} buat {item}", "tadi aku transfer {price} buat {item}"),
    ("saya tadi melunasi {item} senilai {price}", "saya tadi gagal melunasi {item} senilai {price}",
     "besok saya lunasi {item} senilai {price}", "tadi saya lunasi {item} senilai {price}"),
    ("kemarin aku bayar {price} untuk {item}", "kemarin aku tidak bayar {price} untuk {item}",
     "besok aku bayar {price} untuk {item}", "kemarin aku bayar {price} untuk {item}"),
]


def class_pair(text):
    scores = e.class_explanations(text, limit=1)
    return tuple(sorted(scores, key=lambda l:-scores[l]["softmax"])[:2])


def margin(text, target, foil):
    rows = e.class_explanations(text, limit=1)
    value = rows[target]["logit"] - rows[foil]["logit"]
    group = {name:math.fsum(rows[target]["by_block"][b] - rows[foil]["by_block"][b]
                            for b in families) for name, families in FAMILIES.items()}
    raw = max(rows, key=lambda l:rows[l]["softmax"])
    return value, group, raw


def deletion_audit(text):
    target, foil = class_pair(text)
    value, _, _ = margin(text, target, foil)
    model = e.model()
    ti, fi = model["labels"].index(target), model["labels"].index(foil)
    original = e.vector(text)
    coordinate_index, _ = e.constants()
    tokens = text.split()
    perturbations = [" ".join(tokens[:i]+tokens[i+1:]) for i in range(len(tokens))]
    # Rank by original SHAP attribution for features absent after deletion.
    # Compute all rankings before reading perturbed margins.
    rankings = []
    for changed in perturbations:
        remaining = e.vector(changed)
        lost = original.keys() - remaining.keys()
        contributions = []
        for index in sorted(lost):
            mu, weights = coordinate_index[index]
            contributions.append((weights[ti]-weights[fi])*(original[index]-mu))
        rankings.append(math.fsum(contributions))
    top = max(range(len(tokens)),key=lambda i:(rankings[i],-i))
    drops = [value-margin(changed,target,foil)[0] for changed in perturbations]
    random_drop = mean(d for i,d in enumerate(drops) if i!=top)
    return {"base":text,"target":target,"foil":foil,"n_tokens":len(tokens),
            "deleted_token":tokens[top],"linked_original_phi":rankings[top],
            "max_phi_deletion_drop":drops[top],"uniform_other_deletion_mean_drop":random_drop,
            "paired_drop_difference":drops[top]-random_drop}


def pair_audit(kind, text, altered):
    target, foil = class_pair(text)
    va, ga, ra = margin(text,target,foil)
    vb, gb, rb = margin(altered,target,foil)
    old, new = extract.parse(text)["intent"], extract.parse(altered)["intent"]
    return {"kind":kind,"base":text,"altered":altered,"target":target,"foil":foil,
            "raw_base":ra,"raw_altered":rb,"draft_base":old,"draft_altered":new,
            "raw_label_change":int(ra!=rb),"draft_label_change":int(old!=new),
            "base_margin":va,"altered_margin":vb,"abs_margin_delta":abs(va-vb),
            "group_phi_l1":math.fsum(abs(ga[g]-gb[g]) for g in ga)}


def descriptive(xs):
    avg=mean(xs)
    half=1.96*stdev(xs)/math.sqrt(len(xs))
    return {"n":len(xs),"mean":avg,"ci95":[avg-half,avg+half]}


def proportion(k,n):
    z=1.96
    p=k/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return {"n":n,"count":k,"proportion":p,"wilson_ci95":[max(0,center-half),min(1,center+half)]}


def evaluate():
    deletion_rows, pair_rows = [], []
    for base,neg,earlier,later in TEMPLATES:
        for item,other,price,altprice in PRODUCTS:
            s=base.format(item=item,price=price)
            deletion_rows.append(deletion_audit(s))
            for kind,t,u in (
                ("item",s,base.format(item=other,price=price)),
                ("amount",s,base.format(item=item,price=altprice)),
                ("negation",s,neg.format(item=item,price=price)),
                ("time",earlier.format(item=item,price=price),later.format(item=item,price=price)),
            ):
                pair_rows.append(pair_audit(kind,t,u))
    assert len(deletion_rows)==50 and len(pair_rows)==200
    assert len({d["base"] for d in deletion_rows})==50
    summaries={}
    for kind in ("item","amount","negation","time"):
        rows=[r for r in pair_rows if r["kind"]==kind]
        assert len(rows)==50 and len({(r["base"],r["altered"]) for r in rows})==50
        summaries[kind]={"n":len(rows),
                         "abs_margin_delta":descriptive([r["abs_margin_delta"] for r in rows]),
                         "group_phi_l1":descriptive([r["group_phi_l1"] for r in rows]),
                         "raw_label_changes":proportion(sum(r["raw_label_change"] for r in rows),len(rows)),
                         "draft_label_changes":proportion(sum(r["draft_label_change"] for r in rows),len(rows))}
    report={"scope":"V4 authored synthetic development examples only, not locked/generalization",
            "model_sha256":e.MODEL_HASH,"background_sha256":e.sha(e.BACKGROUND),
            "deletion":{"n":len(deletion_rows),
                        "top_drop":descriptive([r["max_phi_deletion_drop"] for r in deletion_rows]),
                        "random_other_drop":descriptive([r["uniform_other_deletion_mean_drop"] for r in deletion_rows]),
                        "paired_difference":descriptive([r["paired_drop_difference"] for r in deletion_rows]),
                        "top_outperformed_random":proportion(sum(r["paired_drop_difference"]>0 for r in deletion_rows),len(deletion_rows))},
            "stability":summaries}
    return report,deletion_rows,pair_rows


def write_csv(path,rows):
    with path.open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator="\n");writer.writeheader();writer.writerows(rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    report,deletion,pairs=evaluate()
    (args.output_dir/"perturbation_results.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    write_csv(args.output_dir/"perturbation_deletion.csv",deletion)
    write_csv(args.output_dir/"perturbation_pairs.csv",pairs)
    print(json.dumps(report,indent=2))
