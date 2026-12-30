"""Recount every archived synthetic slot test and Wilson interval."""
import argparse,csv,json,math
from collections import defaultdict
from pathlib import Path
from research.v5.audit.verify_calibration import sha

def norm(k,v):
    if v is None or v=='':return None
    if k in ('item','method'):return str(v).casefold().strip()
    return float(v) if k=='interest' else int(v)
def wilson(k,n):
    if not n:return None
    z=1.959963984540054;p=k/n;h=z/(1+z*z/n)*math.sqrt(p*(1-p)/n+z*z/(4*n*n));c=(p+z*z/(2*n))/(1+z*z/n)
    return [round(max(0,c-h),6),round(min(1,c+h),6)]
def main():
    if not __debug__:raise RuntimeError("Evidence checks require Python assertions enabled; do not run with -O")
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);a=p.parse_args()
    file=a.root/'dev_slots.csv';gold={r['id']:r for r in csv.DictReader(file.open(encoding='utf8'))};assert len(gold)==162
    checked=0;results={};previous={}
    for filename in ('baseline.json','step_dong.json','step_fx_item.json','step_tenor.json','step_item.json','final.json'):
        path=a.root/filename;ref=json.loads(path.read_bytes());assert ref['dataset_sha256']==sha(file)
        for layer in ('raw','http'):
            if layer in ref:
                rows=ref[layer]
                if filename=='final.json':assert rows==list(previous[layer].values())
            else:
                for delta in ref['changed_'+layer]:
                    before,after=delta['before'],delta['after'];i=before['id'];assert previous[layer][i]==before and after['id']==i
                    previous[layer][i]=after
                rows=list(previous[layer].values())
            assert [r['id'] for r in rows]==list(gold);previous[layer]={r['id']:r for r in rows};groups=defaultdict(list)
            for r in rows:
                assert r['slice']==gold[r['id']]['slice']
                for k,v in r['slots'].items():
                    want=norm(k,gold[r['id']][k]);obs=norm(k,v['observed']);assert v['gold']==want
                    status='exact' if want==obs and want is not None else 'correct_empty' if want==obs else 'wrong' if obs is not None else 'empty'
                    assert status==v['status'];checked+=1
                    for scope in ('ALL',r['slice']):groups[scope,k].append(v)
            for (scope,k),rs in groups.items():
                n=len(rs);pos=sum(x['gold'] is not None for x in rs);exact=sum(x['status']=='exact' for x in rs);wrong=sum(x['status']=='wrong' for x in rs)
                computed={'n':n,'positive_n':pos,'exact':exact,'correct_empty':sum(x['status']=='correct_empty' for x in rs),'empty':sum(x['status']=='empty' for x in rs),'wrong':wrong,'positive_exact_rate':round(exact/pos,6) if pos else None,'positive_exact_ci95':wilson(exact,pos),'wrong_rate':round(wrong/n,6),'wrong_ci95':wilson(wrong,n)}
                assert computed==ref[layer+'_summary'][scope][k]
        results[filename]={'sha256':sha(path),'http':ref['http_summary']['ALL']}
    print(json.dumps({'status':'PASS','row_slot_checks':checked,'reports':results},indent=2))
if __name__=='__main__':main()
