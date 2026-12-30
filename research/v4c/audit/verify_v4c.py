"""Read-only aggregate audit of V4c data provenance and reported confusion matrices.

Never prints sentences, IDs, per-row predictions, or excerpts. No models fitted,
no HTTP calls, no human_val evaluation. Stdlib only. Run via -B.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

SHA_EXPECTED = "c7b9eff2f8dfc284d8c2ee7cee70e979fb3af6efc45385bfd9597310dcbb5b0c"
LABELS = ("purchase", "expense", "clarify")
PII = {
    "email": re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
    "phone": re.compile(r"(?<!\d)(?:\+?62[\s.-]?8|08)\d(?:[\s.-]?\d){7,11}(?!\d)"),
    "credential": re.compile(r"(?i)\b(?:sk-[a-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|(?:password|api[_ -]?key|secret|token)\s*[:=]\s*[^\s,]{8,})"),
    "nim_candidate": re.compile(r"(?<!\d)\d{10}(?!\d)"),
    "nik_candidate": re.compile(r"(?<!\d)\d{16}(?!\d)"),
    "labeled_identifier": re.compile(r"(?i)\b(?:nim|nik|npwp|no(?:mor)?[ .]*(?:rekening|hp|telepon|telp)|ktp|paspor)\s*[:#= -]*\d{5,}"),
    "address": re.compile(r"(?i)\b(?:jalan|jl\.?|gang|komplek|perumahan)\s+[\w .-]{2,50}\s+(?:no\.?|nomor|blok|rt\b|rw\b)\s*\d+"),
    "card": re.compile(r"(?<!\d)(?:\d[ -]?){15,18}(?!\d)"),
}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load_csv(path):
    raw=Path(path).read_bytes()
    try:
        reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        rows=list(reader)
        header=reader.fieldnames or []
        if len(set(header))!=len(header) or any(None in r or None in r.values() for r in rows):
            raise ValueError("Malformed CSV schema")
        return raw, header, rows
    except (UnicodeError,csv.Error):
        raise ValueError("Invalid UTF-8/CSV") from None

def normalized(text):
    return " ".join(re.findall(r"\w+",unicodedata.normalize("NFKC", text).casefold()))

def masked_tokens(text):
    return set(normalized(re.sub(r"\d+(?:[.,]\d+)*"," N ",text)).split())

def pair_counts(left, right, text_col, family_col):
    exact=normalized_n=near=near_cross_family=0
    for a,b in itertools.product(left,right):
        x,y=a[text_col],b[text_col]
        exact+=x==y
        normalized_n+=normalized(x)==normalized(y)
        p,q=masked_tokens(x),masked_tokens(y)
        similar=bool(p|q) and len(p&q)/len(p|q)>=.8
        near+=similar
        near_cross_family+=similar and (not family_col or a.get(family_col)!=b.get(family_col))
    return {"pairs":len(left)*len(right),"exact":exact,"normalized":normalized_n,
            "masked_jaccard_ge_0_8":near,"near_cross_family":near_cross_family}

def count_by(rows, col, accepted):
    return {x:sum(r[col]==x for r in rows) for x in accepted}

def scan(rows, columns):
    # Numeric-only columns (ID, label codes) are intentionally not scanned.
    return {k:sum(bool(p.search(" ".join(r[c] for c in columns))) for r in rows)
            for k,p in PII.items()}

def check_data(args):
    raw,h,rows=load_csv(args.human)
    needed={args.text_col,args.label_col,"split","label_original","label_note"}
    if not needed<=set(h):
        raise ValueError("Required column missing")
    if args.family_col and args.family_col not in h:
        raise ValueError("Family column missing")
    if args.id_col and args.id_col not in h:
        raise ValueError("ID column missing")
    splits={s:[r for r in rows if r["split"]==s] for s in ("human_dev","human_val")}
    dev,val=splits.values()
    source_checks={
        "sha_expected":sha(raw)==args.expected_sha,
        "shape_120_split_60_each":len(rows)==120 and len(dev)==len(val)==60,
        "labels_valid":all(r[args.label_col] in LABELS and r["label_original"] in LABELS for r in rows),
        "nonblank_text":all(normalized(r[args.text_col]) for r in rows),
        "corrections_7":sum(r["label_original"]!=r[args.label_col] for r in rows)==7,
        "notes_match_corrected":all(bool(r["label_note"].strip())==(r["label_original"]!=r[args.label_col]) for r in rows),
    }
    if args.id_col:
        ids=[r[args.id_col] for r in rows]
        source_checks["unique_nonblank_id"]=len(ids)==len(set(ids)) and all(ids)
    privacy={s:scan(rs,[args.text_col,"label_note"]) for s,rs in splits.items()}
    pairs=pair_counts(dev,val,args.text_col,args.family_col)
    source_checks["no_cross_split_exact_or_normalized_duplicate"]=(pairs["normalized"]==0 and pairs["exact"]==0)
    if args.family_col:
        d={r[args.family_col] for r in dev};v={r[args.family_col] for r in val}
        source_checks["family_disjoint_and_nonblank"]=not(d&v) and "" not in d|v
    result={"human_sha256":sha(raw),"rows":len(rows),"columns":h,"split_counts":{s:len(rs) for s,rs in splits.items()},
            "label_counts":{s:count_by(rs,args.label_col,LABELS) for s,rs in splits.items()},
            "corrected_by_split":{s:sum(r["label_original"]!=r[args.label_col] for r in rs) for s,rs in splits.items()},
            "privacy_candidate_row_counts":privacy,"cross_split_pairs":pairs,"checks":source_checks}
    if args.corpus:
        c_raw,c_h,c_rows=load_csv(args.corpus)
        wanted={args.corpus_text_col,args.corpus_label_col,args.corpus_family_col}
        if not wanted<=set(c_h):
            raise ValueError("Missing corpus columns")
        # Map text/family cols so that audits do not depend on matching schema names.
        c=[{args.text_col:r[args.corpus_text_col],args.label_col:r[args.corpus_label_col],
            **({args.family_col:r[args.corpus_family_col]} if args.family_col else {})} for r in c_rows]
        groups={r[args.corpus_family_col] for r in c_rows}
        cross=pair_counts(c,val,args.text_col,args.family_col)
        checks={"at_least_600_rows":len(c)>=600,"at_least_200_families":len(groups)>=200,
                "families_nonblank":"" not in groups,"valid_labels":all(r[args.label_col] in LABELS for r in c),
                "at_least_200_per_class":all(n>=200 for n in count_by(c,args.label_col,LABELS).values()),
                "no_human_val_exact_or_normalized_duplicate":cross["exact"]==cross["normalized"]==0,
                "unique_normalized":len({normalized(r[args.text_col]) for r in c})==len(c)}
        if args.family_col:
            checks["no_human_val_family"]=not(groups&{r[args.family_col] for r in val})
        result["corpus"]={"sha256":sha(c_raw),"rows":len(c),"families":len(groups),
                          "label_counts":count_by(c,args.label_col,LABELS),
                          "cross_val_pairs":cross,"checks":checks,
                          "privacy_candidate_row_counts":scan(c,[args.text_col])}
    return result

def matrix_points(mat):
    if len(mat)!=3 or any(len(r)!=3 for r in mat) or any(type(n) is not int or n<0 for r in mat for n in r):
        raise ValueError("Invalid 3x3 confusion matrix")
    rows=[sum(r) for r in mat];cols=[sum(r[i] for r in mat) for i in range(3)]
    total=sum(rows);correct=sum(mat[i][i] for i in range(3))
    div=lambda a,b:a/b if b else 0.0
    return {"n":total,"correct":correct,"accuracy":div(correct,total),
            "macro_f1":sum(div(2*mat[i][i],rows[i]+cols[i]) for i in range(3))/3,
            "false_expense":mat[0][1]+mat[2][1],"gold_non_expense":rows[0]+rows[2],
            "recall":{c:div(mat[i][i],rows[i]) for i,c in enumerate(LABELS)}}

def wilson(k,n):
    if not n: return (0.,1.)
    z=1.959963984540054;p=k/n;d=1+z*z/n
    c=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return c-h,c+h

def gate(e0,candidate):
    """Metrics expected from matrix_points for five named sets; not an evaluator."""
    sets={"human_val","old150","recovered466","u3_120","new_dev150"}
    if set(e0)!=sets or set(candidate)!=sets:
        raise ValueError("Missing required set")
    for s,n in {"human_val":60,"old150":150,"recovered466":466,"u3_120":120,"new_dev150":150}.items():
        if e0[s]["n"]!=n or candidate[s]["n"]!=n:
            raise ValueError("Wrong sample count")
    a,b=e0["human_val"],candidate["human_val"]
    return {"no_fe_increase_each_set":all(candidate[s]["false_expense"]<=e0[s]["false_expense"] for s in sets),
            "val_expense_recall_plus_10pp":b["recall"]["expense"]-a["recall"]["expense"]>=.10-1e-12,
            "val_macro_f1_higher":b["macro_f1"]>a["macro_f1"],
            "old_macro_f1_no_loss_over_2pp":all(candidate[s]["macro_f1"]-e0[s]["macro_f1"]>=-.02-1e-12 for s in sets-{"human_val"}),
            "val_no_recall_loss_over_5pp":all(b["recall"][c]-a["recall"][c]>=-.05-1e-12 for c in LABELS)}

def audit_oof_plan(records, folds=5):
    """Validate a group-heldout assignment (one record per allowed training row)."""
    require={"row_id","family_id","fold","label"}
    if not records or any(not require<=set(r) for r in records):
        raise ValueError("Missing OOF assignment metadata")
    ids=[r["row_id"] for r in records]
    groups={}
    counts={}
    for r in records:
        groups.setdefault(r["family_id"],set()).add(str(r["fold"]))
        counts.setdefault(str(r["fold"]),{l:0 for l in LABELS})
        if r["label"] not in LABELS:
            raise ValueError("Unknown label in OOF assignment")
        counts[str(r["fold"])][r["label"]]+=1
    checks={"unique_nonblank_ids":len(set(ids))==len(ids) and all(ids),
            "nonblank_family":all(groups),
            "one_fold_per_family":all(len(f)==1 for f in groups.values()),
            "exact_fold_count":len(counts)==folds,
            "every_fold_each_class":all(all(n>0 for n in c.values()) for c in counts.values())}
    return {"n":len(records),"families":len(groups),"fold_counts":counts,"checks":checks}

def self_test():
    p=matrix_points([[27,0,13],[2,18,20],[0,3,37]])
    assert p["n"]==120 and p["correct"]==82 and p["false_expense"]==3
    assert abs(p["macro_f1"]-.6818333009352253)<1e-12
    assert abs(wilson(3,80)[0]-.0128345689199114)<1e-12
    a={"text":"contoh fiktif 123","family_id":"f1"}
    b={"text":"contoh fiktif 456","family_id":"f2"}
    assert pair_counts([a],[b],"text","family_id")["near_cross_family"]==1
    assert scan([{"text":"sample@example.invalid"}],["text"])["email"]==1
    assert normalized("  UJI!!   TES ")=="uji tes"
    # Reject wrong sample size rather than accepting partial evidence.
    try: gate({"human_val":p},{"human_val":p})
    except ValueError: pass
    else: raise AssertionError("Failed missing-set gate")
    valid=[{"row_id":f"{i}-{j}","family_id":f"f{i}-{j}","fold":i,"label":l}
           for i in range(1,6) for j,l in enumerate(LABELS)]
    assert all(audit_oof_plan(valid)["checks"].values())
    valid[3]["family_id"]=valid[0]["family_id"]
    assert not audit_oof_plan(valid)["checks"]["one_fold_per_family"]
    return {"self_test":"PASS"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--human",type=Path)
    p.add_argument("--expected-sha",default=SHA_EXPECTED)
    p.add_argument("--text-col",default="text")
    p.add_argument("--label-col",default="label")
    p.add_argument("--family-col")
    p.add_argument("--id-col")
    p.add_argument("--corpus",type=Path)
    p.add_argument("--corpus-text-col",default="text")
    p.add_argument("--corpus-label-col",default="label")
    p.add_argument("--corpus-family-col",default="family_id")
    a=p.parse_args()
    if a.self_test:
        print(json.dumps(self_test(),ensure_ascii=False))
        return 0
    if not a.human:
        p.error("--human required")
    try: result=check_data(a)
    except (ValueError,OSError,KeyError):
        # Avoid echoing malformed row content.
        print(json.dumps({"error":"Invalid data input; review schema/availability without printing rows"}))
        return 2
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))
    ok=all(result["checks"].values()) and all(result.get("corpus",{}).get("checks",{}).values())
    return 0 if ok else 1

if __name__=="__main__":
    sys.exit(main())
