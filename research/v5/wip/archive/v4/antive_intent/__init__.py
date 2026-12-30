"""Antive V4. Read-only local draft suggestions for Indonesian user text."""
from functools import lru_cache
from pathlib import Path
from math import exp,isfinite,log,sqrt
import json
import re
from .v3 import intent as base
from .v3 import amounts
from .signals import event,features,gate

MODEL=Path(__file__).resolve().parent/'model_v4.json'
@lru_cache(maxsize=2)
def load_model(path=MODEL):
    model=json.loads(Path(path).read_text(encoding="utf8"))
    if model['schema']!='antive-id-v4.0' or tuple(model['labels'])!=base.LABELS: raise ValueError("Unexpected model")
    if len(model['blocks'])!=5 or len(model['intercept'])!=3 or not all(isfinite(x) for x in model['intercept']): raise ValueError("Malformed weights")
    for block in model["blocks"]:
        if not block["vocab"] or any(len(v)!=4 or v[0]<=0 or any(not isfinite(x) for x in v) for v in block["vocab"].values()): raise ValueError("Invalid block")
    if not all(0<=model['thresholds'][k]<=1 for k in ('expense','purchase')): raise ValueError("Invalid thresholds")
    return model

def scores(text,model):
    values=list(model['intercept'])
    for counts,block in zip(features(text),model["blocks"],strict=True):
        vocab=block["vocab"]
        matches=[((1+log(cnt))*v[0],v) for key,cnt in counts.items() if (v:=vocab.get(key)) is not None]
        norm=sqrt(sum(x*x for x,v in matches))
        if norm:
            for x,row in matches:
                for j in range(3): values[j]+=x*row[j+1]/norm
    e=[exp(s-max(values)) for s in values]
    den=sum(e)
    return [v/den for v in e]

from .money import extract

def parse_amount(text):
    """Parse one IDR expression; does not check who paid. Use predict_intent for drafts."""
    return extract(text) if isinstance(text,str) and len(text)<=500 else None

def explicit_cues(text):
    """Optional self-reported phrases for a neutral follow-up, never an inferred diagnosis."""
    if not isinstance(text,str) or len(text)>500: return []
    if not re.search(r"\b(?:gue|gua|gw|aku|saya|sy|aq|w)\b",text,re.I): return []
    negation_check=re.sub(r"\bbiar (?:gak|nggak|ga|tidak) ketinggalan\b"," ",text,flags=re.I)
    if re.search(r'''["“”‘’]|(?:\b(?:bukan|nggak|enggak|gak|ga|tidak|bkn|gk|ngga)\s+(?:(?:karena|gara gara|demi|cuma|buat|pengen|mau|ingin|lagi|sekadar|sekedar|takut|pada)\s+){0,4}(?:gengsi|status|fomo|ikut|ikutan|ketinggalan|tertinggal|keren))|\b(?:katanya|bilang|cerita|temanku|temenku|dia|menurut|contoh)\b''',negation_check,re.I):
        return []
    patterns=[("self_reported_social",r"\b(?:karena gengsi|demi gengsi|buat gengsi|biar keliatan keren|biar kelihatan keren|biar terlihat keren|biar dianggap keren|biar nggak kalah|takut ketinggalan|takut tertinggal|biar (?:gak|nggak|ga|tidak) ketinggalan|ikut(?:an)? (?:tren|trend|temen|teman|hype)|(?:aku|gue|gw|saya|gua) (?:lagi |cuma )?fomo|karena fomo|gara.gara fomo)\b")]
    out=[]
    for name,rx in patterns:
        match=re.search(rx,text,re.I)
        if match: out.append({"kind":name,"evidence":match[0]})
    return out

def _result(label,reason,amount=None,title="",inferred=False,ready=True,cues=None):
    if not ready: question="Model belum tersedia. Gunakan formulir manual."
    elif label=="clarify": question="Ini baru rencana, sudah kamu bayar sendiri, atau bukan keduanya?"
    elif label=="purchase": question="Berapa harga tunai yang ingin kamu cek?" if amount is None else "Cek dulu harga dan nama barang. Ini belum jadi pengeluaran."
    elif amount is None: question="Berapa yang benar-benar sudah keluar dari uangmu? Jangan isi total kelompok atau sisa cicilan."
    else: question="Kamu sendiri yang sudah membayar Rp"+f"{amount:,}".replace(",",".")+"? Cek dulu sebelum mengonfirmasi."
    return dict(intent=label,reason=reason,amount_idr=amount,title=title,inferred=inferred,
        question=question,model_ready=ready,requires_confirmation=True,transaction_written=False,
        explicit_cues=cues or [])

def predict_intent(text):
    """Returns a suggestion dict, unlike v3.intent.predict_intent which returns a str."""
    if not isinstance(text,str) or not text.strip() or len(text)>base.MAX_CHARS:
        return _result("clarify","needs_context")
    try:
        model=load_model()
    except (OSError,KeyError,ValueError,TypeError,AttributeError,OverflowError):
        return _result("clarify","unavailable",ready=False)
    flags=event(text)
    raw=base.decide(scores(text,model),model["thresholds"])
    label=gate(raw,flags)
    if label=="clarify":
        return _result(label,"blocked" if raw!=label else "needs_context")
    # The UI must ask the user to supply a title if the old extractor would
    # supply an irrelevant fragment. Never put an input sentence into a title.
    title,old_amount=amounts.parse_fields(text)
    value=parse_amount(text)
    if not value or value!=old_amount or len(title)>55 or re.search(r"\b(?:akun|rekening|pin|kartu|otp|transfer|tf|bayarin|gengsi|fomo|bagian|patungan|catat|mau|sudah|gue|aku|saya|gw|hari ini|saldo|duit|pengen|sama|malam ini|mulai|qris|nyicil|pinjol|kantor|aku)\b|@|\d{5,}",title,re.I):
        title=""
    inferred=bool(label=="expense" and flags["consumption"] and not (flags["payment"] or flags["out"]))
    reason="inferred_spend" if inferred else ("planned_action" if raw!=label else "model")
    return _result(label,reason,value,title,inferred,cues=explicit_cues(text) if label=="purchase" else [])

def predict_v3(text):
    """Unmodified V3 intent decision; keep historical MVP amount parsing."""
    if not isinstance(text,str) or not text.strip() or len(text)>500:
        return _result("clarify","needs_context")
    decision=base.analyze(text)
    title,value=amounts.parse_fields(text)
    return _result(decision["intent"],decision["reason"],value,title,decision["inferred"],decision["reason"]!="unavailable")
