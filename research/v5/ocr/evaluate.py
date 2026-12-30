"""Real RapidOCR inference on generated 40×7 synthetic images, paired old/new geometry."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from math import degrees
from pathlib import Path
from time import perf_counter
from PIL import Image,ImageOps
import numpy as np
from antive import ocr
from research.v5.ocr.generate import ANGLES


def digest(p): return sha256(p.read_bytes()).hexdigest()

def state(pred,gold): return 'empty' if pred is None else 'correct' if pred==gold else 'wrong'

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--checkpoint',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--threads',type=int,default=2);p.add_argument('--angle',type=int,choices=ANGLES,action='append');args=p.parse_args()
    if args.threads<1: p.error('threads must be positive')
    import rapidocr
    model_dir=Path(rapidocr.__file__).parent/'models'
    manifest=args.fixtures/'manifest.json'; rows=json.loads(manifest.read_bytes()); want=set(args.angle or ANGLES)
    assert len(rows)==280 and Counter(r['angle'] for r in rows)=={a:40 for a in ANGLES}
    meta=dict(dataset_sha256=digest(manifest),source_sha256=digest(Path(ocr.__file__)),rapidocr=version('rapidocr'),onnxruntime=version('onnxruntime'),pillow=version('pillow'),numpy=version('numpy'),threads=args.threads,model_files={f.name:digest(f) for f in sorted(model_dir.glob('*.onnx'))})
    args.checkpoint.parent.mkdir(parents=True,exist_ok=True)
    if args.checkpoint.is_file():
        lines=args.checkpoint.read_text(encoding='utf8').splitlines();saved=json.loads(lines[0]);assert saved==meta,'checkpoint incompatible'
        result=[json.loads(line) for line in lines[1:]]
    else:
        args.checkpoint.write_text(json.dumps(meta)+'\n',encoding='utf8');result=[]
    prior={(r['id'],r['angle']):r for r in result}; assert len(prior)==len(result)
    for r in result:
        source=next(x for x in rows if (x['id'],x['angle'])==(r['id'],r['angle']))
        assert source['sha256']==r['sha256'] and source['total']==r['gold']
    engine=rapidocr.RapidOCR(params={'Det.lang_type':'id','Rec.lang_type':'id','EngineConfig.onnxruntime.intra_op_num_threads':args.threads,'EngineConfig.onnxruntime.inter_op_num_threads':1,'Global.log_level':'error'})
    with args.checkpoint.open('a',encoding='utf8') as out:
        for case in rows:
            key=(case['id'],case['angle'])
            if key in prior or case['angle'] not in want: continue
            path=args.fixtures/case['file']; assert digest(path)==case['sha256']
            with Image.open(path) as source:
                image=ImageOps.exif_transpose(source).convert('RGB');image.thumbnail((2400,2400))
            started=perf_counter();read=engine(np.ascontiguousarray(np.asarray(image)[:,:,::-1]));elapsed=perf_counter()-started
            raw=ocr.parse_receipt(ocr._receipt_lines(read,deskew=False));new=ocr.parse_receipt(ocr._receipt_lines(read))
            angle=degrees(ocr._deskew_angle(read.boxes,read.scores)) if read.boxes is not None else 0.
            row=dict(id=case['id'],angle=case['angle'],sha256=case['sha256'],gold=case['total'],estimate_degrees=angle,lines=len(read.txts or []),before=raw['draft']['price'],after=new['draft']['price'],before_status=state(raw['draft']['price'],case['total']),after_status=state(new['draft']['price'],case['total']),ocr_seconds=elapsed)
            out.write(json.dumps(row)+'\n');out.flush();result.append(row)
            if len(result)%20==0: print(f'{len(result)}/280 completed',flush=True)
    by_angle={str(angle):{'n':sum(r['angle']==angle for r in result),**{metric:dict(Counter(r[metric] for r in result if r['angle']==angle)) for metric in ('before_status','after_status')}} for angle in ANGLES}
    complete=len(result)==len(rows)
    accepted=complete and by_angle['0']['after_status'].get('correct',0)==40 and all(by_angle[str(a)]['after_status'].get('correct',0)>=32 and by_angle[str(a)]['after_status'].get('wrong',0)<=2 for a in (-5,5))
    report={'metadata':meta,'complete':complete,'n':len(result),'checks':by_angle,'acceptance':accepted if complete else None,'note':'Each image recognized once using RapidOCR, both geometries parsed from identical OCR boxes; timings include detector+recognizer, not production wall time.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
