"""Lane-independent metrics for Antive: fixed labels, explicit undefined denominators."""
from collections import Counter, defaultdict
from math import sqrt
from random import Random

LABELS = ("purchase", "expense", "clarify")
SEED = 1216
REPLICATES = 5000
Z95 = 1.959963984540054
COST = ((0, 10, 1), (3, 0, 1), (2, 10, 0))
POS = {name: i for i, name in enumerate(LABELS)}


def wilson(k, n):
    if not n:
        return None
    p = k / n
    d = 1 + Z95**2 / n
    center = (p + Z95**2 / (2*n)) / d
    half = Z95 * sqrt(p*(1-p)/n + Z95**2/(4*n*n)) / d
    return [max(0., center-half), min(1., center+half)]


def quantile(values, q):
    values = sorted(values)
    index = (len(values)-1) * q
    i = int(index)
    return values[i] + (values[min(i+1, len(values)-1)] - values[i])*(index-i)


def interval(values):
    values = [x for x in values if x is not None]
    return None if not values else [quantile(values, .025), quantile(values, .975)]


def div(a, b):
    return a / b if b else None


def matrix(rows, stage):
    out = [0] * 9
    for row in rows:
        predicted = row["stages"][stage]
        if predicted is not None:
            out[POS[row["gold"]]*3+POS[predicted]] += 1
    return out


def vectors(mat):
    n = sum(mat)
    correct = sum(mat[i*4] for i in range(3))
    values = {"accuracy": div(correct, n)}
    f1s = []
    for i, label in enumerate(LABELS):
        tp = mat[i*4]
        support = sum(mat[3*i:3*i+3])
        predicted = sum(mat[i::3])
        values[f"{label}_precision"] = div(tp, predicted)
        values[f"{label}_recall"] = div(tp, support)
        f1 = div(2*tp, support+predicted)
        values[f"{label}_f1"] = f1
        f1s.append(f1 or 0.)
    # Fixed three-class F1 with zero when no class predictions/support; disclose support.
    values["macro_f1"] = sum(f1s)/3 if n else None
    values["mean_cost"] = div(sum(mat[3*i+j]*COST[i][j] for i in range(3) for j in range(3)), n)
    values["coverage"] = div(sum(mat[i] for i in (0,1,3,4,6,7)), n)
    covered = sum(mat[i] for i in (0,1,3,4,6,7))
    values["selective_risk"] = div(covered-mat[0]-mat[4], covered)
    return values


def buckets(rows):
    """Return independent sampling strata, each comprised of clusters."""
    if not rows:
        return []
    if all(row.get("family_id") for row in rows):
        g = defaultdict(list)
        for row in rows:
            g[row["family_id"]].append(row)
        return [list(g.values())]
    strata = defaultdict(list)
    for row in rows:
        strata[row["gold"]].append([row])
    return [strata[key] for key in LABELS if key in strata]


def sample_matrices(strata, replicates=REPLICATES):
    """Bootstrap same cluster indices for all paired system matrices."""
    rng = Random(SEED)
    if not strata:
        return
    width = len(strata[0][0])
    for _ in range(replicates):
        m = [0]*width
        for clusters in strata:
            for _ in clusters:
                for i, x in enumerate(rng.choice(clusters)):
                    m[i] += x
        yield m


def summarize(rows, stage, replicates=REPLICATES):
    m = matrix(rows, stage)
    n, correct = sum(m), m[0]+m[4]+m[8]
    nonexpense = sum(m[:3])+sum(m[6:])
    wrong = m[1]+m[7]
    v = vectors(m)
    raw_strata = buckets(rows)
    strata = [[matrix(group, stage) for group in groups] for groups in raw_strata]
    series = defaultdict(list)
    for result in sample_matrices(strata, replicates):
        for name, value in vectors(result).items():
            series[name].append(value)
    per_class = {}
    for i, name in enumerate(LABELS):
        support = sum(m[3*i:3*i+3])
        predicted = sum(m[i::3])
        per_class[name] = {
            "n_gold": support, "n_predicted": predicted,
            **{k: {"value": v[f"{name}_{k}"], "ci95": interval(series[f"{name}_{k}"])}
               for k in ("precision", "recall", "f1")},
        }
    return {
        "n": n, "n_total": len(rows), "n_bypassed": len(rows)-n, "correct": correct,
        "accuracy": v["accuracy"], "accuracy_ci95_wilson": wilson(correct, n),
        "macro_f1": v["macro_f1"], "macro_f1_ci95": interval(series["macro_f1"]),
        "false_expense": wrong, "gold_non_expense": nonexpense,
        "false_expense_rate": div(wrong, nonexpense), "false_expense_ci95_wilson": wilson(wrong, nonexpense),
        "confusion": [m[i:i+3] for i in (0,3,6)], "per_class": per_class,
        **{k: v[k] for k in ("mean_cost", "coverage", "selective_risk")},
        **{f"{k}_ci95": interval(series[k]) for k in ("mean_cost", "coverage", "selective_risk")},
        "bootstrap": {"replicates": replicates, "seed": SEED,
                      "unit": "family_id" if rows and all(row.get("family_id") for row in rows) else "gold-stratified row"},
    }


def paired_delta(v4, v5, replicates=REPLICATES):
    if not v4 or len(v4) != len(v5):
        raise ValueError("Paired systems must have equal nonempty samples")
    for a, b in zip(v4, v5, strict=True):
        if (a["id"], a["gold"], a.get("family_id")) != (b["id"], b["gold"], b.get("family_id")):
            raise ValueError("Paired rows differ in identity, gold, family or order")
    paired = [{**a, "_v5": b} for a, b in zip(v4, v5, strict=True)]
    strata = [[matrix(group, "http") + matrix([r["_v5"] for r in group], "http") for group in groups]
              for groups in buckets(paired)]
    vm, wm = vectors(matrix(v4, "http")), vectors(matrix(v5, "http"))
    keys = ("macro_f1", "accuracy", *(f"{k}_recall" for k in LABELS))

    def diff(new, old):
        return None if new is None or old is None else new-old

    series = defaultdict(list)
    for sample in sample_matrices(strata, replicates):
        va, vb = vectors(sample[:9]), vectors(sample[9:])
        for key in keys:
            series[key].append(diff(vb[key], va[key]))
    return {"n": len(v4), **{key: {"delta_v5_minus_v4": diff(wm[key], vm[key]),
                                 "ci95": interval(series[key])} for key in keys},
            "bootstrap": {"replicates": replicates, "seed": SEED,
                          "unit": "family_id" if all(r.get("family_id") for r in v4) else "gold-stratified row"}}


def slot_totals(rows, slot):
    counts = Counter(r["slots"][slot]["state"] for r in rows)
    gold = sum(r["slots"][slot]["gold_present"] for r in rows)
    known_correct = sum(r["slots"][slot]["state"] == "correct" and r["slots"][slot]["gold_present"] for r in rows)
    n = len(rows)
    return {"n": n, "gold_present": gold, "gold_blank": n-gold, "known_correct": known_correct,
            "correct": counts["correct"], "missing": counts["missing"], "wrong_fill": counts["wrong_fill"],
            "known_correct_rate": div(known_correct, gold), "known_correct_ci95_wilson": wilson(known_correct, gold),
            "wrong_fill_rate_all": div(counts["wrong_fill"], n),
            "wrong_fill_ci95_wilson": wilson(counts["wrong_fill"], n)}
