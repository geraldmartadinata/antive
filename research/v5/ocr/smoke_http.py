"""Local ASGI smoke of explicitly generated fixtures only, no network calls."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from fastapi.testclient import TestClient
from app import app

ROOT=Path(__file__).resolve().parents[3]

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('--fixtures',type=Path,required=True);args=p.parse_args()
    demos=ROOT/'design/antive-v2/ocr/demo'
    cases=[(demos/'sampel-1.jpg','Parfum Melati',126500,'860cdb49c27742efef48a4ba83dc614f357661f3ec539082be10d0d4b65ef3bd'),(demos/'sampel-2.jpg','Mouse Nirkabel',204500,'a9035e2e52fc68aec7e7c49f4edeeca43468becbdf42046f4241611df0786e5c'),(args.fixtures/'L01R01_+05.png',None,47000,'deb873a37047aeafaa1dac0b4407e102809e6a561dfdb403bdf1eb579c5d36c5')]
    records=[]
    with TestClient(app) as c:
        for path,item,total,digest in cases:
            data=path.read_bytes();assert sha256(data).hexdigest()==digest,'not the exact synthetic fixture'
            response=c.post('/api/ocr/parse',content=data,headers={'content-type':'image/jpeg' if path.suffix=='.jpg' else 'image/png','x-antive-ocr-consent':'1'})
            j=response.json();assert response.status_code==200 and response.headers['cache-control']=='no-store' and j['draft']['price']==total
            if item: assert item.casefold() in j['draft']['item'].casefold()
            records.append(dict(case=path.name,sha256=digest,http=response.status_code,cache_control=response.headers['cache-control'],draft=j['draft'],expected_total=total))
        response=c.post('/api/ocr/parse',content=(demos/'sampel-1.jpg').read_bytes(),headers={'content-type':'image/jpeg'});assert response.status_code==403;records.append({'case':'consent_absent','http':response.status_code})
    print(json.dumps(records,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
