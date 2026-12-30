"""Real local OCR route smoke using three verified fictional receipt images."""
import json
from hashlib import sha256
from pathlib import Path
from fastapi.testclient import TestClient
from app import app
from research.v4fix_receipt_generate import bytes_for, cases

def main():
    demos=Path(__file__).resolve().parents[1]/"design/antive-v2/ocr/demo"
    inputs=[
        ("sampel-1.jpg",(demos/"sampel-1.jpg").read_bytes(),"image/jpeg","Parfum Melati",126500,
         "860cdb49c27742efef48a4ba83dc614f357661f3ec539082be10d0d4b65ef3bd"),
        ("sampel-2.jpg",(demos/"sampel-2.jpg").read_bytes(),"image/jpeg","Mouse Nirkabel",204500,
         "a9035e2e52fc68aec7e7c49f4edeeca43468becbdf42046f4241611df0786e5c"),
        ("L01R01_+05.png",bytes_for(next(cases()),5),"image/png",None,47000,
         "deb873a37047aeafaa1dac0b4407e102809e6a561dfdb403bdf1eb579c5d36c5")]
    result=[]
    with TestClient(app) as client:
        for name,data,mime,item,total,digest in inputs:
            assert sha256(data).hexdigest()==digest, "Fictional fixture bytes differ"
            response=client.post("/api/ocr/parse",content=data,headers={"content-type":mime,"x-antive-ocr-consent":"1"})
            response.raise_for_status()
            draft=response.json()["draft"]
            assert response.headers["cache-control"]=="no-store" and draft["price"]==total
            if item:
                assert item.casefold() in draft["item"].casefold()
            result.append({"case":name,"sha256":digest,"http":response.status_code,
                           "correct_total":True,"expected_total":total,"cache_control":"no-store",
                           "expected_item":item,"item_match":None if item is None else True})
        response=client.post("/api/ocr/parse",content=inputs[0][1],headers={"content-type":"image/jpeg"})
        assert response.status_code==403
        result.append({"case":"consent_absent","http":response.status_code})
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
