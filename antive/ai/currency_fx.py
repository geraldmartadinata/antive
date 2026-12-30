"""Offline, dated reference FX for one unambiguous item-price draft (not settlement).

Per-EUR observations transcribed from the dated ECB publication linked in SOURCE_URL.
Free official observations: https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html
Antive derives estimates, as IDR per EUR divided by the currency units per EUR.
No transaction fees, trading rate, networking, locale/GUI dependency or hidden fallback.
"""
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, localcontext
import re

AS_OF = '2026-12-24'
SOURCE_URL = 'https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261224.pdf'
PER_EUR = {'EUR': '1', 'IDR': '19709.66', 'USD': '1.0695', 'GBP': '0.83718', 'JPY': '173.21', 'CNY': '7.1433'}
# SHA-256 of the dated official PDF; IDR cross-rates are derived by Antive,
# not an ECB direct quotation, a transaction price or a live FX feed.
SOURCE_SHA256 = '1c60294a5033b3b320ee0e4c71ef40525a84fc3348ca3f5e3f26a965f68d10ae'
MAX_AGE_DAYS = 7
MAX_IDR = 10**12


def reference_day():
    """The FX day is real UTC, never the fictional profile clock."""
    return datetime.now(timezone.utc).date()

# Long aliases precede generic ones. Only a nearby explicit code disambiguates $/¥.
_DICTIONARY = {
    'USD': r'US\$|USD|U\.S\.\s*dollars?|US\s+dollars?|American\s+dollars?|dollars?\s+US|dolar\s+(?:AS|Amerika(?:\s+Serikat)?)',
    'GBP': r'GBP|UK£|£|British\s+pounds?|pounds?\s+sterling|poundsterling|pound\s+sterling|pon\s?sterling|pounds?|punds?',
    'EUR': r'EUR(?:OS?)?|€',
    'JPY': r'JP¥|JPY|Japanese\s+yen|yen\s+Jepang|yen',
    'CNY': r'CN¥|CNY|RMB|Chinese\s+yuan|yuan\s+(?:China|Tiongkok)|renminbi|yuan',
    'AMB': r'\$|[¥￥]|dollars?|dolar',
    'OTHER': r'(?:HK|AU|CA|NZ|SG|A|C|S)\$|SGD|HKD|CAD|AUD|NZD|KRW|INR|CHF|MYR|THB|TWD|PHP|DKK|CHF|SEK|NOK|PLN|AED|SAR|BHD|QAR|JOD|OMR|KWD|NZD|PKR|BDT|VND|LAK|MMK|KHR|BND|BRL|MXN|ZAR|RUB|CZK|HUF|NGN|ILS|EGP|UAH|TRY(?=\s*\d)|BTC|ETH|USDT|dirhams?|riyal[s]?|ringgit|baht|rupees?|won|dong|Swiss\s+francs?|Singapore\s+dollars?|Australian\s+dollars?|Canadian\s+dollars?|₩|₹',
}
# Do not match currency fragments within words. Codes may precede or follow digits.
_TOKENS = re.compile(r'(?<![A-Za-z])(?:'+'|'.join('(?P<'+k+'>'+v+')' for k,v in _DICTIONARY.items())+r')(?![A-Za-z])', re.I)
_NUMBER = re.compile(r'[0-9]+(?:[.,\u00a0\u202f][0-9]+)*(?:(?:\s*(?:million|thousand|juta|ribu)|[kKmM])\b)?',re.I)
_MONEY_CONTEXT = re.compile(r'(?:\bRp\.?\s*(?=\d)|\bIDR\b|\b(?:rupiah|ribuan|jutaan)\b|\d\s*(?:rb|jt|ribu|juta)\b)',re.I)
_ROLE = re.compile(r'(?:\b(?:budget|gaji|salary|income|savings|tabungan|saldo|limit|anggaran|down\s*payment|deposit|DP|install?ments?|cicilan|fees?|ongkir|shipping|admin|bunga|discount|diskon)\s*(?:(?:of|sebesar|adalah|is|was|ku|saya)\s*)?[:=]?\s*)$',re.I)
_NON_PRICE_BUDGET = re.compile(r'\b(?:budget|anggaran|saldo|tabungan|gaji|uang\s+saku|savings?|salary|income|balance)(?:ku|nya)?\b',re.I)
_RATE = re.compile(r'^\s*(?:/\s*(?:mo(?:nth)?|bln|bulan)|per\s+(?:month|bulan)|a\s+month|monthly|per\s+tahun|per\s+year|off\b|discount\b)',re.I)
_MODEL_NUMBER = re.compile(r'\b(?:iphone|galaxy\s+s|pixel|ipad|ps|playstation)\s*\d{1,2}\b|\b\d+\s*(?:gb|tb|inch|inci|bulan|months?|years?|tahun)\b',re.I)

def _out(status, reason=None, quote=None, start=None, end=None):
    return dict(status=status, reason=reason, quote=quote, start=start, end=end)

def _amount(raw, currency):
    marker = re.search(r'(million|thousand|juta|ribu|[km])$',raw,re.I)
    multiplier = Decimal(1)
    if marker:
        multiplier = Decimal(1000 if marker[1].lower() in ('k','thousand','ribu') else 1000000)
        raw = raw[:marker.start()].strip()
    s = raw.replace('\u202f','\u00a0')
    if len(s)>25 or not s: return
    if '\u00a0' in s:
        if not re.fullmatch(r'[1-9]\d{0,2}(?:\u00a0\d{3})+(?:[.,]\d{1,2})?',s): return
        s=s.replace('\u00a0','')
    if ',' in s and '.' in s:
        dec = ',' if s.rfind(',')>s.rfind('.') else '.'
        group = '.' if dec==',' else ','
        whole,fraction=s.rsplit(dec,1)
        if not re.fullmatch(r'[1-9]\d{0,2}(?:'+re.escape(group)+r'\d{3})+',whole) or not re.fullmatch(r'\d{1,2}',fraction):return
        s=whole.replace(group,'')+'.'+fraction
    elif ',' in s or '.' in s:
        sep=',' if ',' in s else '.'
        parts=s.split(sep)
        if len(parts)==2 and len(parts[1]) in (1,2): s='.'.join(parts)
        elif sep=='.' and len(parts)==2 and len(parts[1])==3: return
        elif not re.fullmatch(r'[1-9]\d{0,2}(?:'+re.escape(sep)+r'\d{3})+',s): return
        else: s=''.join(parts)
    val=Decimal(s)*multiplier
    if val<=0 or (currency=='JPY' and val!=val.to_integral_value()):return
    return val

def _dong_is_particle(text, token, numbers):
    """Disambiguate the Indonesian particle, retaining plausible currency use.

    Adjacent bare numbers and explicit Vietnam qualifiers are unsafe; a number
    explicitly marked IDR (or Indonesian shorthand rb/jt) is not a VND amount.
    """
    if token[0].casefold() != 'dong':
        return False
    before, after = text[:token.start()], text[token.end():]
    if re.search(r'\b(?:vietnam|vietnamese|vnd)\s*$', before, re.I) or re.match(
            r'\s*(?:vietnam|vietnamese|vnd)\b', after, re.I):
        return False
    for n in numbers:
        adjacent = (n.end() <= token.start() and not text[n.end():token.start()].strip()
                    or token.end() <= n.start() and not text[token.end():n.start()].strip())
        if not adjacent:
            continue
        domestic = (
            re.search(r'\b(?:rp\.?|idr)\s*$', text[:n.start()], re.I)
            or re.search(r'\b(?:ribu|juta)\s*$', n[0], re.I)
            or re.match(r'\s*(?:rb|jt|ribu|juta|rupiah|idr)\b', text[n.end():], re.I)
        )
        if not domestic:
            return False
    return True


def foreign_amount_start(text):
    """Earliest adjacent FX-token/number boundary; no amount or FX is inferred."""
    numbers=list(_NUMBER.finditer(text))
    starts=[]
    for token in _TOKENS.finditer(text):
        if _dong_is_particle(text,token,numbers):
            continue
        for n in numbers:
            if ((n.end() <= token.start() and not text[n.end():token.start()].strip())
                or (token.end() <= n.start() and not text[token.end():n.start()].strip())):
                starts.append(min(n.start(),token.start()))
    return min(starts) if starts else None


def inspect_fx(text, *, today=None):
    """Return none / clarify (must not reinterpret numbers as IDR) / ok draft with span."""
    if not isinstance(text,str): return _out('none')
    numbers=list(_NUMBER.finditer(text))
    toks=[t for t in _TOKENS.finditer(text) if not _dong_is_particle(text,t,numbers)]
    if not toks: return _out('none')
    if len(text)>2000: return _out('clarify','too_long')
    links=[]
    for t in toks:
        nearby=[i for i,n in enumerate(numbers) if ((n.end()<=t.start() and not text[n.end():t.start()].strip()) or (t.end()<=n.start() and not text[t.end():n.start()].strip()))]
        if len(nearby)!=1: return _out('clarify','amount_or_currency_unclear')
        links.append(nearby[0])
    if not links or len(set(links))!=1: return _out('clarify','multiple_amounts')
    labels={t.lastgroup for t in toks};explicit=labels-{'AMB'}
    if 'OTHER' in explicit: return _out('clarify','unsupported_currency')
    if len(explicit)!=1: return _out('clarify','ambiguous_currency')
    c=next(iter(explicit))
    for t in toks:
        if t.lastgroup=='AMB' and not ((t[0] in ('¥','￥') and c in ('JPY','CNY')) or (t[0] not in ('¥','￥') and c=='USD')): return _out('clarify','ambiguous_currency')
    n=numbers[links[0]];lo=min(n.start(),toks[0].start());hi=max(n.end(),toks[-1].end());pre=text[:lo];post=text[hi:]
    if (re.search(r'[-−+.,]\s*$',pre) or re.match(r'^[.,]\d|^\s*[-–—]\s*\d',post) or (n.end()<len(text) and text[n.end()].isalpha() and not any(t.start()==n.end() for t in toks))):return _out('clarify','malformed_amount')
    if _MONEY_CONTEXT.search(pre+' '+post):return _out('clarify','mixed_currency')
    # Don't turn budget, monthly fee, discount or alternative into a sticker price.
    if _NON_PRICE_BUDGET.search(pre+' '+post) or _ROLE.search(pre) or _RATE.search(post):return _out('clarify','not_item_price')
    if re.search(r'\d',_MODEL_NUMBER.sub(' ',pre+' '+post)) or re.search(r'\b(?:between|antara|versus|atau|or)\b',pre+' '+post,re.I):return _out('clarify','multiple_or_unclear_amounts')
    v=_amount(n[0],c)
    if v is None:return _out('clarify','malformed_amount')
    with localcontext() as ctx:
        ctx.prec=48
        ref=Decimal(PER_EUR['IDR'])/Decimal(PER_EUR[c]);total=int((v*Decimal(PER_EUR['IDR'])/Decimal(PER_EUR[c])).quantize(Decimal(1),rounding=ROUND_HALF_UP))
        if not 0<total<=MAX_IDR:return _out('clarify','out_of_bounds')
        age=((today or reference_day())-date.fromisoformat(AS_OF)).days
        if not 0 <= age <= MAX_AGE_DAYS:
            return _out('clarify','reference_out_of_date')
        q=dict(currency=c,amount=format(v,'f'),idr=total,rate_idr=format(ref.quantize(Decimal('0.000001'),rounding=ROUND_HALF_UP),'f'),as_of=AS_OF,source='European Central Bank',source_url=SOURCE_URL,reference_only=True,stale=False)
    return _out('ok',quote=q,start=lo,end=hi)
