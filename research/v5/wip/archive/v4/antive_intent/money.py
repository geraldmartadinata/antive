"""Extract one editable IDR amount only when message attribution is unambiguous."""
import re
import unicodedata
from .v3 import amounts

# Explicitly limited colloquialisms. Ambiguous "cepek", "gopek", "1M" stay blank.
SLANG={"ceban":10000,"goceng":5000,"goban":50000,"noceng":2000,"seceng":1000,
       "gopek ribu":500000,"cepek ribu":100000,"sejuta":1000000,"seribu":1000}
ONES="satu dua tiga empat lima enam tujuh delapan sembilan".split()
UNITS={w:i for i,w in enumerate(ONES,1)}
UNITS.update({"sepuluh":10,"sebelas":11,"seratus":100})
WORDS=r"(?:satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|sebelas|seratus|ratus|puluh|belas)"
WORD_MONEY=re.compile(r"\b("+WORDS+r"(?:\s+"+WORDS+r"){0,5})\s+(ribu|juta)\b")
GROUP=r"\b(?:patungan|urunan|share bill|split(?: bill)?|berdua|bertiga|berempat|berlima|berenam|rame rame|ramai ramai|bagi rata|dibagi|per orang|masing[- ]masing|\d+ orang)\b"
PERSONAL=r"(?:bagianku|jatahku|porsiku|shareku|(?:bagian|jatah|porsi|share)\s+(?:gw|gue|saya|sy|aku|gua|w|ku))"
MULTI=r"\b(?:cicil\w*|nyicil|angsuran|pinjol|pay\s?later|dp|uang muka|down payment|tenor|per bulan|bulan(?:an)?|cicilan|sisa(?:nya)?|saldo(?:ku|nya)?|cashback|diskon|potongan|plafon|limit|estimasi|budget|uang saku|gaji(?:ku)?|reimburse\w*|refund\w*|admin|ongkir|sebesar dp)\b"
BAD=r"\b(?:usd|dollar|dolar|sgd|eur|euro|yen|ringgit|bucks|idr dan usd|cepek|gopek|kisaran|kira kira|sekitar|kurang lebih|ribuan|rban|jutaan|antara|kurang dari|lebih dari)\b|[$£€¥~≈]|(?:\d+(?:[.,]\d+)?\s*)(?:an|rban|k-an|jt-an|m|kali|x)\b|(?:\d+\s*[-–]\s*\d+)"
def word_amount(match):
    tokens=match[1].split()
    n=0
    if tokens[0]=="seratus":
        n=100
        tokens=tokens[1:]
    elif len(tokens)>=2 and tokens[0] in ONES and tokens[1]=="ratus":
        n=UNITS[tokens[0]]*100
        tokens=tokens[2:]
    if len(tokens)>=2 and tokens[0] in ONES and tokens[1]=="puluh":
        n+=UNITS[tokens[0]]*10
        tokens=tokens[2:]
        if tokens and tokens[0] not in ONES: raise ValueError()
    elif len(tokens)==2 and tokens[0] in ONES and tokens[1]=="belas":
        n+=10+UNITS[tokens[0]]
        tokens=[]
    if len(tokens)==1 and tokens[0] in UNITS and UNITS[tokens[0]]<100:
        n+=UNITS[tokens[0]]
        tokens=[]
    if tokens or not 1<=n<=999: raise ValueError()
    return str(n)+("rb" if match[2]=="ribu" else "jt")

def extract(text):
    clean=" ".join(unicodedata.normalize("NFKC",text).casefold().split())
    if not clean or len(clean)>500: return None
    clean=re.sub(r"\brebu\b","ribu",clean)
    clean=re.sub(r"(?<=\d)rebu\b","rb",clean)
    clean=re.sub(r"\b(?:"+"|".join(SLANG)+r")\b",lambda m:str(SLANG[m[0]])+" rupiah",clean)
    if re.search(BAD,clean): return None
    try: clean=WORD_MONEY.sub(word_amount,clean)
    except ValueError: return None
    if re.search(r"(?:\d\s*(?:k|rb|ribu|jt|juta)\s+(?:setengah|separuh|lebih)|\b(?:setengah|seperempat)\s+(?:juta|ribu)|\d\s*[x×]\s*\d|\d+\s*(?:buah|pcs|porsi|cup|gelas|bungkus|paket|orang)\s*(?:@|masing|satuannya)|\d+(?:[.,]\d+)?\s*(?:ribu|juta|rb|jt|k)\s*[-–]\s*\d|\d+[-–]an\b|\b(?:rp|idr)\s*-|\b(?:nomor|rekening|kode|va|ref|id|otp|nik|invoice|pin|no)\s*[:#-]?\s*\d{4,}\b|\b\d{8,}\b(?!\s*(?:rupiah|rb|jt|k|juta|ribu)))",clean):
        return None
    # Do not silently treat a price, loan limit or future payment as today's debit.
    if re.search(r"(?:\d+\s*(?:k|rb|ribu|jt|juta)(?:-?an\b|\s+\d{2,3}(?!\d)))|(?:\d+\s*(?:pcs|porsi|gelas|bungkus|cup|buah)\b)",clean) and not re.search(r"\b(?:total|semuanya|totalnya)\b",clean): return None
    if re.search(MULTI,clean): return None
    if re.search(GROUP,clean):
        # Only accept a single explicitly marked personal share; never divide total.
        if not re.search(r"\b"+PERSONAL+r"\s*(?:(?:sebesar|rp|idr|total|cuma|adalah|:|=)\s*){0,2}\d",clean):
            return None
    return amounts.parse_fields(clean)[1]

