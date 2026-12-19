"""Offline XGBoost demonstrator: explicit pre-decision evidence only. No write path."""
from functools import lru_cache
import hashlib
from itertools import product
import json
import math
from pathlib import Path

FIELDS = ("planned", "urgency", "social_pressure", "compared", "replacement", "budgeted")
LOW, HIGH = .35, .65  # explicit demonstration bands, not calibrated cutoffs
ASSETS = Path(__file__).resolve().parent / 'risk_assets'
MODEL_TAG = 'antive-xgb-demo-1'
QUESTIONS = {
    "planned": "Sebelum melihat tawaran ini, apakah kamu sudah berniat membeli barangnya?",
    "urgency": "Ada tekanan untuk segera beli karena promo atau stok terbatas?",
    "social_pressure": "Apakah ajakan atau tren di sekitar membuatmu merasa harus ikut membeli?",
    "compared": "Sudahkah kamu membandingkan pilihan lain sebelum memutuskan?",
    "replacement": "Apakah ini pengganti barang yang rusak atau tidak lagi berfungsi?",
    "budgeted": "Sebelum melihat tawaran ini, apakah kamu sudah mengalokasikan anggaran untuk barang ini?",
}


def _eligible(key):
    return key[0] != '?' and key.count('?') <= 2 and key[1:3] != '??'


def _band(score):
    return True if score >= HIGH else False if score <= LOW else None


def _completions(key):
    return (''.join(x) for x in product(*[('0','1') if c=='?' else (c,) for c in key]))


def _margin(trees, key):
    # Each leaf in XGBoost's JSON tree dump includes its learning-rate scaling.
    total = 0.0  # fixed training base probability .5 -> initial logit 0
    for node in trees:
        while isinstance(node, list):
            ix, threshold, default, left, right = node
            v = key[ix]
            go_left = default if v == '?' else int(v) < threshold
            node = left if go_left else right
        total += node
    return total


def _compact(node):
    if 'leaf' in node:
        return node['leaf']
    children = {x['nodeid']: x for x in node['children']}
    return [FIELDS.index(node['split']), node['split_condition'], node['missing'] == node['yes'],
            _compact(children[node['yes']]), _compact(children[node['no']])]


@lru_cache(maxsize=1)
def _load():
    data = (ASSETS / 'portable.json').read_bytes()
    if hashlib.sha256(data).hexdigest() != (ASSETS / 'portable.sha256').read_text(encoding='ascii').strip():
        raise ValueError("Fingerprint model risiko tidak cocok.")
    obj = json.loads(data)
    if obj['model_tag'] != MODEL_TAG or obj['fields'] != list(FIELDS):
        raise ValueError('Model risiko tidak cocok dengan skema.')
    return obj


def predict(evidence: dict, demo=False) -> dict:
    """Allow only explicitly self-reported booleans. Never infer risk from profile or price.
    `score` is a synthetic model output, not a probability of actual behavior.
    """
    out = dict(status='disabled', model=MODEL_TAG, score=None, flag=None, missing=[],
               synthetic=True, shap=None, question=None,
               reason='Skor dinonaktifkan. Model hanya dilatih pada skenario fiktif; bukan penilaian pribadi.')
    if demo is not True:
        return out
    if not isinstance(evidence, dict) or any(evidence.get(k) is not None and type(evidence[k]) is not bool for k in FIELDS):
        out.update(status='invalid', reason='Jawaban harus berupa ya, tidak, atau belum diketahui.')
        return out
    key = ''.join('?' if evidence.get(k) is None else str(int(evidence[k])) for k in FIELDS)
    out['missing'] = missing = [k for k in FIELDS if evidence.get(k) is None]
    if not _eligible(key):
        out.update(status='insufficient', reason='Belum cukup konteks perilaku. Simulasi uang tetap dapat digunakan.',
                   question=QUESTIONS[missing[0]])
        return out
    model = _load()
    margin = _margin(model['trees'], key)
    score = 1 / (1 + math.exp(-margin))
    base, *vals = model['tree_shap'][key]
    if abs(base + sum(vals) - margin) > 1e-5:
        raise ValueError('Atribusi tidak cocok dengan skor risiko.')
    inferred = _band(score)
    alternatives = [1 / (1 + math.exp(-_margin(model['trees'], x))) for x in _completions(key)]
    if any(_band(s) != inferred for s in alternatives):
        inferred = None
    out.update(status='uncertain' if inferred is None else 'demo', score=score, flag=inferred,
               reason=('Skenario fiktif: skor di zona ragu atau hasil berubah jika jawaban dilengkapi.'
                       if inferred is None else 'Skor demonstrasi pada skenario fiktif, bukan peluang pribadi atau ukuran kemampuan bayar.'),
               question=QUESTIONS[missing[0]] if missing and inferred is None else None,
               completion_range=[min(alternatives), max(alternatives)],
               shap={'base': base, 'values': dict(zip(FIELDS, vals)), 'margin': margin, 'unit':'raw_logit',
                     'method':'XGBoost exact TreeSHAP; path-dependent',
                     'scope':'Kontribusi terhadap skor model, bukan sebab. Nilai kosong mengikuti cabang data hilang.'})
    return out
