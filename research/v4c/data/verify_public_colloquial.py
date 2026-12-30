"""Check publishable synthetic artifacts without showing any human text."""
import argparse
import csv
import hashlib
import json
import pathlib
import re
from import_human import PRIVACY_PATTERNS

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=pathlib.Path,required=True)
    p.add_argument("--synthetic",type=pathlib.Path,required=True)
    a=p.parse_args()
    names=("colloquial_train.csv","colloquial_scenarios.psv","colloquial_derived.psv","colloquial_audit.json")
    files=[a.synthetic/n for n in names]
    rows=list(csv.DictReader(files[0].open(newline="")))
    assert len(rows)==647 and all(r["author_type"]=="synthetic_ai" for r in rows)
    assert list(rows[0])==["id","text","label","family_id","source","author_type","phenomenon","derived_from_family_id"]
    assert {r["source"] for r in rows}=={"ai_scenario","ai_from_human_dev"}
    assert all(re.fullmatch(r"(?:v4c_synth_\d{3}|human_K\d{3})",r["family_id"]) for r in rows)
    assert all(not any(re.search(pat,v) for pat in PRIVACY_PATTERNS.values() for v in r.values()) for r in rows)
    lower_files=[f.read_text(encoding="utf-8").casefold() for f in files]
    texts=[r["text"].strip().casefold() for r in rows]
    results={}
    for split in ("human_dev","human_val"):
        human=list(csv.DictReader((a.data/(split+".csv")).open(newline="")))
        whole,substring,source_substring=0,0,0
        for h in human:
            s=h["text"].strip().casefold()
            whole+=sum(text==s for text in texts)
            # A short bare nominal could be coincidental; exact check still applies.
            if len(s)>=12:
                substring+=sum(s in text for text in texts)
                source_substring+=sum(s in data for data in lower_files)
        results[split]=dict(whole_sentence_verbatim=whole,nontrivial_substring=substring,source_files_nontrivial_substring=source_substring)
        if whole or substring or source_substring:
            raise SystemExit("Synthetic artifact contains an original sentence; stop publication.")
    print(json.dumps({"n_ai":len(rows),"artificial_family_ids_only":True,"field_privacy_matches":0,
      "original_text_fields":False,"split_overlap":results,
      "files":{f.name:{"bytes":f.stat().st_size,"sha256":digest(f)} for f in files}},
      ensure_ascii=False,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
