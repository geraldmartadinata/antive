"""Grouped interventional linear SHAP for a raw class-logit difference.

The classifier and discrete post-classification rules are separate. No input text,
activation names, cue evidence, token hashes or amount is included in this report.
"""
import argparse
import json
import math
import unicodedata

from . import antive_shap as e
from ..ml import guarded
from .. import extract

# Fixed, disjoint reporting partition. This does not remove feature dependence
# or change the interventional SHAP game into conditional or grouped SHAP.
FAMILIES = {
    "lexical": ("character", "word"),
    "sequence": ("ordered_cue",),
    "situation": ("context", "event"),
}
NAMES = {
    "lexical": "Ejaan, kata, dan frasa",
    "sequence": "Urutan isyarat bahasa",
    "situation": "Konteks dan peristiwa",
}
if tuple(b for blocks in FAMILIES.values() for b in blocks) != e.BLOCKS:
    raise RuntimeError("Partisi fitur tidak sesuai dengan model.")

LABELS = {"clarify": "klarifikasi", "expense": "pengeluaran", "purchase": "rencana pembelian"}
THRESHOLD_NOTES = {
    "below_threshold": "Skor kelas teratas belum mencapai ambang.",
    "at_or_above_threshold": "Skor kelas teratas mencapai ambang.",
    "clarify_argmax": "Model sudah memilih klarifikasi sebelum ambang.",
}
NOTES = {
    **THRESHOLD_NOTES,
    "pass": "Tidak ada perubahan kelas.",
    "model": "Kelas mengikuti skor dan ambang model.",
    "blocked": "Aturan V4 menahan saran awal.",
    "needs_context": "Informasi belum cukup untuk memilih tindakan.",
    "inferred_spend": "Pengeluaran diduga dari konteks, belum terkonfirmasi.",
    "raw_clarify": "Masukan untuk aturan V4 sudah berupa klarifikasi.",
    "unrelated": "Konteksnya mungkin bukan transaksi.",
    "mixed": "Ada beberapa isyarat transaksi yang perlu dipisahkan.",
    "denial": "Ada penyangkalan atas tindakan.",
    "reference": "Ada rujukan atau ketidakpastian yang perlu diperjelas.",
    "planned_action": "Ada isyarat rencana, bukan bukti uang sudah keluar.",
    "group": "Ada isyarat pembayaran bersama.",
    "blocker": "Konteks belum memastikan pembayaran pribadi selesai.",
    "own_move": "Ada indikasi perpindahan antarsaldo sendiri.",
    "canceled": "Ada isyarat pembatalan.",
    "gift": "Ada isyarat pemberian, bukan bukti pembayaran sendiri.",
    "inward": "Ada isyarat uang masuk.",
    "agency": "Siapa yang bertindak atau membayar belum jelas.",
    "waiting": "Ada indikasi tindakan belum selesai.",
    "intended": "Ada niat tanpa bukti pembayaran.",
    "no_settlement": "Tidak cukup isyarat bahwa pembayaran sudah terjadi.",
    "consumption_only": "Mengonsumsi sesuatu tidak berarti membayar sendiri.",
    "nonpersonal": "Tindakan ini belum jelas milik pengguna.",
    "do_not_record": "Ada permintaan agar transaksi tidak dicatat.",
    "future_not_settled": "Jadwal atau biaya berkala belum membuktikan uang sudah keluar.",
    "scheduled_action": "Ada isyarat tindakan di masa mendatang, bukan pengeluaran sekarang.",
    "status_not_settlement": "Mengecek status belum membuktikan uang keluar.",
    "reported_not_personal": "Konteksnya mungkin cerita tentang orang lain.",
    "group_share_unconfirmed": "Porsi pengeluaran pribadi dalam pembayaran bersama belum jelas.",
    "contradictory_plan": "Ada isyarat rencana yang saling bertentangan.",
    "considered_action": "Pembelian sedang dipertimbangkan.",
    "settled_missing_value": "Ada isyarat pembayaran selesai, tetapi jumlahnya belum jelas.",
    "settled_own_payment": "Ada isyarat pembayaran pribadi yang sudah selesai.",
    "other_person_plan": "Rencana ini mungkin milik orang lain.",
    "verify_transaction_first": "Pastikan dulu apakah transaksi benar terjadi.",
    "disputed_or_unsettled": "Transaksi dipertanyakan atau belum selesai.",
    "collective_payer": "Porsi pembayaran pribadi belum jelas.",
    "other_actor": "Ada indikasi pihak lain yang membayar.",
    "obligation_not_payment": "Kewajiban membayar bukan bukti sudah dibayar.",
    "information_not_action": "Ada pertanyaan informasi, bukan tindakan yang jelas.",
    "explicit_settlement": "Ada isyarat pembayaran sendiri yang sudah dilakukan.",
    "explicit_plan": "Ada isyarat rencana pembelian.",
    # U3 and draft rules are not SHAP features. Expose only allowlisted codes,
    # never raw matched text or the user's extracted fields.
    "memory_or_status": "Memeriksa ingatan atau status belum mengonfirmasi pembayaran.",
    "payer_not_verified": "Pihak yang mengeluarkan uang belum terverifikasi.",
    "transaksi_perlu_konfirmasi": "Konfirmasi pihak yang membayar dan status transaksi.",
    "waktu_ambigu": "Waktu dan status pembelian belum jelas.",
    "lebih_dari_satu_kejadian": "Pisahkan beberapa peristiwa pembelian.",
    "rencana_eksplisit": "Ada rencana pembelian yang dinyatakan.",
    "waktu_atau_status": "Waktu atau penyelesaian transaksi belum jelas.",
    "pascabeli": "Ada isyarat pembelian yang sudah terjadi.",
    "model_rencana": "Bacaan model adalah rencana pembelian.",
    "pascabeli_perlu_konfirmasi": "Status pembelian yang diduga sudah terjadi perlu dikonfirmasi.",
    "pilihan_barang": "Pilih satu barang dan harga sebelum melanjutkan.",
}


def _summary(baseline, scores, value, limit):
    """Sum ALL coordinates exactly once, then order the net signed family sums."""
    rows = [{"group": key, "phi": math.fsum(scores[b] for b in blocks)}
            for key, blocks in FAMILIES.items()]
    rows.sort(key=lambda row: -abs(row["phi"]))
    shown = rows[:limit]
    rest = math.fsum(row["phi"] for row in rows[limit:])
    reconstructed = math.fsum([baseline, *(r["phi"] for r in shown), rest])
    error = abs(reconstructed - value)
    if not math.isfinite(error) or error > e.TOL:
        raise ArithmeticError("Jumlah kelompok SHAP tidak cocok dengan logit.")
    return shown, rest, reconstructed, error


def _step(stage, before, after, rule):
    if before not in LABELS or after not in LABELS:
        raise ArithmeticError("Kelas tidak dikenal.")
    # Never interpolate tokens into rule descriptions, even on schema drift.
    if rule not in NOTES:
        raise ArithmeticError("Kode aturan tidak dikenal. Periksa versi modul penjelasan.")
    if rule == "pass" and before != after:
        raise ArithmeticError("Perubahan kelas tanpa kode aturan.")
    return dict(stage=stage, before=before, after=after, changed=before != after,
                rule=rule, note=NOTES[rule])


def _decision(t, classes, out, draft, *, tie_order=None):
    """Check raw model, threshold and V4 against the separately executed policy."""
    top = max(classes if tie_order is None else tie_order, key=lambda key: classes[key]["softmax"])
    thresholds = e.model()["thresholds"]
    threshold = e.core.base.decide([r["softmax"] for r in classes.values()], thresholds)
    prior = e.core.gate(threshold, e.core.event(t))
    if (not out["model_ready"] or out["raw_intent"] != top or
            out["threshold_intent"] != threshold or out["prior_intent"] != prior or
            out["transaction_written"] is not False or out["requires_confirmation"] is not True):
        raise ArithmeticError("Jejak aturan tidak sesuai dengan model dasar.")
    key = ("clarify_argmax" if top == "clarify" else "below_threshold"
           if top != threshold else "at_or_above_threshold")
    u1, u2, u3 = out["u1_intent"], out["u2_intent"], out["intent"]
    final = draft["intent"]
    if (draft["requires_confirmation"] is not True or draft["transaction_written"] is not False
            or draft["intent_reason"] not in NOTES):
        raise ArithmeticError("Keputusan draf belum aman atau kode aturan tidak dikenal.")
    steps = [
        _step("threshold", top, threshold, key),
        _step("v4", threshold, prior, out["v4_gate"]),
        _step("u1", prior, u1, out["u1_policy"]),
        _step("u2", u1, u2, out["u2_policy"]),
        _step("u3", u2, u3, out["u3_policy"]),
        _step("draft", u3, final, draft["intent_reason"]),
    ]
    if out["policy"] not in NOTES or out["reason"] not in NOTES:
        raise ArithmeticError("Kode keputusan tidak dikenal.")
    return dict(raw_argmax=top, raw_softmax=classes[top]["softmax"], threshold=thresholds.get(top),
                after_threshold=threshold, v4_intent=prior, u1_intent=u1, u2_intent=u2,
                u3_intent=u3, final_intent=final, policy=out["policy"], reason=draft["intent_reason"],
                model_reason=out["reason"], final_differs=top != final,
                steps=steps, requires_confirmation=True, transaction_written=False)


def explain_contrast(text, *, target=None, foil=None, limit=3):
    """Explain z_target - z_foil, defaulting to raw winner versus runner-up.

    target and foil must either be omitted together or be different class names.
    limit is the number of groups displayed, never the number computed.
    """
    if type(limit) is not int or not 1 <= limit <= len(FAMILIES):
        raise ValueError("Batas kelompok harus 1–3.")
    if (target, foil) != (None, None) and (
            not isinstance(target, str) or not isinstance(foil, str) or
            target not in LABELS or foil not in LABELS or target == foil):
        raise ValueError("Pilih dua kelas berbeda atau kosongkan keduanya.")
    if not isinstance(text, str) or not 0 < len(text) <= e.core.base.MAX_CHARS:
        raise ValueError("Masukkan satu kalimat sepanjang 1–500 karakter.")
    t = " ".join(unicodedata.normalize("NFKC", text).split())
    if (not 0 < len(t) <= e.core.base.MAX_CHARS or
            any(0xD800 <= ord(c) <= 0xDFFF for c in t)):
        raise ValueError("Teks setelah normalisasi tidak valid.")
    # Match the public parser's normalized input. Check the same sensitive
    # input rejection before model execution; never use an FX-bypassed draft.
    if extract.SENSITIVE_INPUT.search(t):
        raise ValueError("Masukan sensitif tidak boleh dijelaskan.")
    out = guarded.predict_intent(t)
    if not out["model_ready"]:
        raise ValueError("Masukan ditolak atau model tidak siap. Tidak ada logit yang dijelaskan.")
    classes = e.class_explanations(t, limit=1)
    draft = extract.parse(t)
    decision = _decision(t, classes, out, draft)
    default = target is None
    if default:
        target, foil = sorted(classes, key=lambda key: -classes[key]["softmax"])[:2]
    a, b = classes[target], classes[foil]
    base = a["expected_logit"] - b["expected_logit"]
    value = a["logit"] - b["logit"]
    blocks = {k: a["by_block"][k] - b["by_block"][k] for k in e.BLOCKS}
    shown, rest, rebuilt, error = _summary(base, blocks, value, limit)
    # Independent runtime consistency condition; this is a raw *pairwise*
    # log-ratio, not a log-odds against the union of the two other classes.
    log_ratio = math.log(a["softmax"]) - math.log(b["softmax"])
    if abs(log_ratio - value) > e.TOL:
        raise ArithmeticError("Selisih logit tidak cocok dengan skor model.")
    contrast = dict(target=target, foil=foil, pair_selection="top_two" if default else "explicit",
                    expected_margin=base, top_groups=shown, remainder=rest,
                    omitted_groups=len(FAMILIES) - len(shown), margin=value,
                    reconstructed_margin=rebuilt, additive_error=error)
    # Preserve per-class reconstruction without exposing any raw feature names.
    public = {}
    for label, row in classes.items():
        top, other, total, err = _summary(row["expected_logit"], row["by_block"], row["logit"], limit)
        public[label] = dict(expected_logit=row["expected_logit"], logit=row["logit"],
                             top_features=[dict(block="group", feature=r["group"], phi=r["phi"])
                                           for r in top],
                             remainder=other, reconstructed_logit=total, additive_error=err)
    return dict(method="summed_interventional_linear_shap", units="pre_softmax_logit",
                model_sha256=e.MODEL_HASH, background_rows=e.background()["n"],
                feature_count=len(e.coordinates()), group_names=dict(NAMES), classes=public,
                decision=decision, contrast=contrast,
                scope="SHAP menjelaskan skor model bahasa, bukan aturan akhir, motif, atau kemampuan bayar.")


def format_contrast(report):
    """Human-readable Indonesian display. Full precision is available in JSON."""
    m, d = report["contrast"], report["decision"]
    lines = [report["scope"],
             f"Selisih logit: {LABELS[m['target']]} dikurangi {LABELS[m['foil']]} = {m['margin']:+.6f}.",
             "Kontribusi positif menaikkan selisih dari acuan. Angkanya bukan persen.",
             f"  {m['expected_margin']:+.6f}  Acuan data latih"]
    lines.extend(f"  {g['phi']:+.6f}  {NAMES[g['group']]}" for g in m["top_groups"])
    lines.append(f"  {m['remainder']:+.6f}  Sisa ({m['omitted_groups']} kelompok)")
    lines.append(f"Pilihan awal model: {LABELS[d['raw_argmax']]}.")
    for step in d["steps"]:
        if step["changed"]:
            name = "Ambang" if step["stage"] == "threshold" else step["stage"].upper()
            lines.append(f"{name}: {LABELS[step['before']]} -> {LABELS[step['after']]} "
                         f"({step['rule']}). {step['note']}")
        elif step["stage"] in ("u1", "u2", "u3", "draft") and step["rule"] != "pass":
            lines.append(f"{step['stage'].upper()} mempertahankan {LABELS[step['after']]} "
                         f"({step['rule']}). {step['note']}")
    if not any(step["changed"] for step in d["steps"]):
        lines.append("Tidak ada aturan yang mengubah pilihan model.")
    lines.append(f"Saran akhir: {LABELS[d['final_intent']]}. Tidak ada transaksi yang dicatat.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Audit SHAP berkelompok untuk teks fiktif.")
    parser.add_argument("text", nargs="?", help="Kosongkan untuk membaca satu baris dari stdin.")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--target", choices=tuple(LABELS))
    parser.add_argument("--foil", choices=tuple(LABELS))
    parser.add_argument("--json", action="store_true")
    a = parser.parse_args()
    try:
        t = input() if a.text is None else a.text
        result = explain_contrast(t, target=a.target, foil=a.foil, limit=a.limit)
    except (ValueError, ArithmeticError, OSError, EOFError, KeyError):
        parser.error("Audit gagal. Periksa teks, pilihan kelas, batas kelompok, dan versi berkas model.")
    print(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False) if a.json else format_contrast(result))


if __name__ == "__main__":
    main()
