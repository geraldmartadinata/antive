"""Validation-only aggregate schema audit for pinned CORD v2; no image or row output."""
import argparse,collections,hashlib,json,re
from pathlib import Path
import pyarrow
import pyarrow.parquet as pq

NAME="validation-00000-of-00001-cc3c5779fe22e8ca.parquet"
SHA="0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15"
SIZE=242080800

def normalize_gold(value):
    if not isinstance(value,str): return None,"missing_or_nonscalar"
    s=re.sub(r"^(?:rp\.?|idr)\s*", "", value.strip(), count=1, flags=re.I)
    if re.fullmatch(r"[0-9]+",s):
        n=int(s)
    elif re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})+",s):
        n=int(s.replace(",",""))
    elif re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{3})+",s):
        n=int(s.replace(".",""))
    elif re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)\.00",s):
        n=int(s[:-3].replace(",",""))
    elif re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+),00",s):
        n=int(s[:-3].replace(".",""))
    else:
        return None,"invalid_or_nonintegral"
    return (n,None) if n>0 else (None,"nonpositive")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("validation",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if a.validation.name!=NAME or a.validation.stat().st_size!=SIZE:
        raise ValueError("Only the pinned validation parquet is accepted")
    with a.validation.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    if digest!=SHA: raise ValueError("Validation byte SHA mismatch")
    examples={"Rp 12.345":12345,"12,345":12345,"12345.00":12345,"12,345.00":12345,"12.345,00":12345,
      "Rp. 16":16,"IDR 900":900,"58.900.000":58900000,"10,12":None,"9.001.00":None,
      "1 250":None,"100-200":None,"10.25":None,"":None,"0":None}
    assert all(normalize_gold(x)[0]==y for x,y in examples.items())
    assert normalize_gold(["1234"])[0] is None
    frame=pq.ParquetFile(a.validation)
    if frame.metadata.num_rows!=100: raise ValueError("Pinned validation row count mismatch")
    root=collections.Counter(); keys=collections.Counter(); total_keys=collections.Counter()
    shapes=collections.Counter(); missing=collections.Counter(); eligible=0
    for b in frame.iter_batches(batch_size=8,columns=["ground_truth"]):
        for raw in b.column(0).to_pylist():
            g=json.loads(raw)
            root.update(g.keys())
            parse=g.get("gt_parse")
            if not isinstance(parse,dict):missing["gt_parse_not_dict"]+=1;continue
            keys.update(parse.keys())
            total=parse.get("total")
            if not isinstance(total,dict):missing["total_not_dict"]+=1;continue
            total_keys.update(total.keys())
            x=total.get("total_price")
            if isinstance(x,str):
                shapes[re.sub(r"[0-9]","D",x.strip())]+=1
            else:
                shapes[type(x).__name__]+=1
            v,r=normalize_gold(x)
            if r:missing[r]+=1
            else:eligible+=1
    report={"source_sha256":SHA,"source_size":SIZE,"rows":frame.metadata.num_rows,"rowgroups":frame.metadata.num_row_groups,
      "pyarrow":pyarrow.__version__,"schema":str(frame.schema_arrow),"root_key_counts":dict(root),
      "gt_parse_key_counts":dict(keys),"total_key_counts":dict(total_keys),"total_price_format_masks":dict(shapes),
      "eligible_gold_total_price":eligible,"excluded_gold_by_reason":dict(missing),
      "normalization_selftest_examples":len(examples)+1,
      "scope":"Validation only, ground_truth column. No individual values, rows, images, IDs, or labels output. Gold is gt_parse.total.total_price positive whole IDR only, never derived from cashprice/changeprice/subtotal.",
      "train_count":0,"train_sample_cap":200,"train_sampling_seed_if_used":20261230,
      "train_note":"Validation 100 (98 scorable annotated totals) adequate for current development; defer downloading ~1.83 GB train and extra OCR compute unless needed before test gate.",
      "test_access":"none by A2"}
    a.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"eligible":eligible,"excluded":dict(missing),"schema":report["schema"]},sort_keys=True))
if __name__=="__main__":main()

