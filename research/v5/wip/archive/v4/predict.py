"""One UTF-8 JSON object per line, no server and no persistent storage."""
import argparse
import json
import sys
from antive_intent import predict_intent,predict_v3

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline",action="store_true")
    predict=predict_v3 if parser.parse_args().baseline else predict_intent
    for line in sys.stdin.buffer:
        try:
            if len(line)>4096: raise ValueError()
            request=json.loads(line.decode("utf-8-sig"))
            if not isinstance(request,dict) or not isinstance(request.get("text"),str):
                raise ValueError()
            result=predict(request["text"])
        except (ValueError,TypeError,RecursionError):
            result={"error":"invalid_request","transaction_written":False,"requires_confirmation":True}
        print(json.dumps(result,ensure_ascii=True),flush=True)

if __name__=="__main__":
    main()
