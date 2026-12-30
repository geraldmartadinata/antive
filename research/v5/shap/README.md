# SHAP V4: jejak keputusan akhir

Hipotesis T9: atribut logit bukan keputusan akhir; menambah tahap U3 dan draf
yang benar-benar dieksekusi menyamakan label panel dengan respons HTTP, tanpa
mengubah prediksi atau angka SHAP. Literatur: Lundberg & Lee (2017),
[A Unified Approach to Interpreting Model Predictions](https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html).
Atribusi exact di sini ialah interventional linear, pada margin dua kelas.
Korelasi tetap ada (kata yang mengaktifkan beberapa blok). Pemeriksaan
aditif bukan bukti model akurat, penjelasan kausal, atau alasan psikologis.

## Reproduksi (data lama terbuka, bukan uji terkunci)

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_v5_shap.py
```

Sebelum perubahan (base 0dce08a): lima kasus dari 150 (3,33%) mengalami
ketidaksesuaian; test-clarify-027, test-clarify-045, test-expense-018,
test-expense-032, test-expense-036. Contoh "helm lunas lewat transfer
sebesar 185 ribu" -> HTTP clarify, panel expense, U3 payer_not_verified.
Suite baru 5 tes, 7 assertion failures (termasuk penolakan sebelum skor
untuk input sensitif). Setelah patch: suite baru 5/5, seluruh penjelasan
yang tersedia sama dengan label akhir /api/parse. Bypass FX atau bahasa
Inggris tidak memiliki SHAP; tidak menciptakan atribusi fiktif. Endpoint
/api/ai/intent-shap juga memakai draf extractor yang sama.

Jejak: raw, ambang, V4 gate, U1, U2, U3, draf. Setiap perubahan
menggunakan kode allowlist statis; tidak menyertakan token, matched text,
harga atau nama barang. Prediksi V4, threshold, biaya, dan fitur tak berubah.
Pengujian kesetiaan/kestabilan kandidat V5 belum dilakukan (menunggu G1/M2).

After-patch count via actual HTTP: 144/144 available panels matched;
6/150 FX bypasses (no model, no fabricated SHAP), no mismatch;
maximum margin reconstruction error 1.7763568394002505e-15.
Node regressions 22/22. The first restricted Python suite attempt had
one environment error (no writable temp directory); writable reruns after each
patch ran 102 tests: 101 pass, 1 existing skipped (optional XGBoost).

Standalone route follow-up: prepatch `/api/ai/intent-shap` directly
returned V4 for "I want to buy a coat for Rp500000" (clarify) and
"mau beli kaos 999 HKD" (purchase), although the real parse route bypassed
V4. Now the standalone route calls the same full draft adapter and returns
503 without attribution for both bypass cases; valid cases still 200.
No changes to FX rules or extraction logic.

Machine-readable open-set evidence: run `python -m research.v5.shap.audit_open --output /tmp/open150.json`.
The old U2 proxy is evaluated from the now-complete trace; prepatch HTTP assertion failures were observed separately.
