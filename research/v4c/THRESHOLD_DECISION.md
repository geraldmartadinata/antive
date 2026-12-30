# E3 — pemilihan ambang berbasis biaya/risiko (usulan sebelum pelatihan)

**Status:** rancangan + kode selector siap; belum menjalankan training atau pemilihan ambang pada data eksperimen. Hanya tes metadata sintetis. Protokol koordinator `docs/ai/V4C_PROTOCOL.md` harus dibekukan dan SHA256-nya disertakan sebelum menjalankan selector. Ini bukan eksperimen tambahan.

## Dasar sumber primer

- Panduan resmi scikit-learn, [Tuning the decision threshold for class prediction](https://scikit-learn.org/stable/modules/classification_threshold.html), menjelaskan pemisahan model skor dan ambang, pemilihan metrik sesuai biaya keputusan, dan risiko memilih ambang pada data yang sama dengan fit. Antive memakai prediksi OOF per keluarga, bukan in-sample atau human_val.
- [El-Yaniv & Wiener, JMLR 11 (2010), 1605–1641](https://jmlr.org/papers/v11/el-yaniv10a.html), memperkenalkan pembahasan pertukaran risiko–cakupan ketika classifier boleh menolak keputusan. Di Antive, keluaran klarifikasi bisa merupakan kelas nyata maupun hasil abstention, sehingga cakupan non-klarifikasi dan risiko selektif dilaporkan sebagai deskriptif, bukan disamakan dengan teorema untuk data bebas noise.
- Batas FE `<= E0` adalah persyaratan pemilik, bukan ambang yang dipetik dari penelitian eksternal. Wilson CI menyatakan ketidakpastian FE; FE nol tidak membuktikan risiko nol.

## Kontrak

1. E0 adalah V4fix pada kalimat held-new yang sama, setelah dipastikan tidak mengandung duplikat persis ke fit asli V4. E1/E2 OOF 5 fold per keluarga baru (human_dev 60 dan colloquial_train minimal 600; semua data fit asli selalu disertakan dalam train tiap fold). Keluarga turunan human_dev berada satu fold. Hasil legacy yang in-sample untuk V4 tidak masuk denominator. Tidak boleh menggunakan human_val atau locked.
2. Tentukan satu sumber E3 dari HTTP OOF E1/E2 **pada ambang asli** (expense .55, purchase .70): kandidat feasible FE ≤ E0, ranking recall pengeluaran, macro-F1, E1 jika seri; jika tidak satu pun feasible, ranking FE paling rendah sebagai sumber provisional, lalu recall, F1, E1. Catat hasil dan SHA sebelum memilih ambang; E3 mencoba mengurangi FE tanpa fitting lagi. Ini bukan release decision dan tidak memakai human_val.
3. Pertahankan model/fit/fitur dan suhu (T=1). Native V4 first argmax `clarify,expense,purchase`, skor sama cutoff diterima. Jangan menyalin tie order V5. Grid tetap .00,.05,…,1.00 pada dua cutoff (441 komposisi; asli .55/.70 tercakup). Tidak ada penambahan grid berdasarkan human_val atau uji terkunci.
4. A5 melakukan replay kandidat tiap fold pada API `/api/parse` untuk rute accept raw argmax dan rute clarify yang benar-benar masuk ke pipeline pengaman/draf; juga hasil ambang asli dan E0 HTTP setiap contoh. Untuk predictor bypass kedua counterfactual harus sama, model argmax clarify juga sama; skor p=1.0 tetap diterima pada ambang 1.0. Selector memeriksa kesamaan hasil cache dengan HTTP ambang asli pada seluruh baris dan menjamin identitas exact-plan. Setelah terpilih, A5/A6 juga membuktikan label HTTP langsung pada threshold akhir sama dengan label cache untuk seluruh 60+600 OOF. Jika mismatch, E3 gagal; jangan gunakan surrogate raw.
5. Feasible adalah jumlah FE pada HTTP <= jumlah FE E0 pada denominator yang sama. Maksimalkan recall pengeluaran (ekuivalen jumlah prediksi pengeluaran benar karena denominator pasti), lalu macro-F1 eksak dari confusion matrix; tie: cutoff expense lebih tinggi, lalu purchase lebih tinggi. Jika tidak ada feasible, simpan semua hasil dan status gagal. Dilarang menambah eksperimen kelima.
6. Simpan grid 441, baseline, selected, Wilson FE/akurasi, serta bootstrap berpasangan per keluarga (5.000 seed1216). Replikasi yang tidak memiliki semua gold class dilaporkan terpisah. CI OOF setelah pemilihan bersifat deskriptif/tuning, tidak dihitung sebagai hasil validasi independen. Tidak ada temperature fit/pembobotan/kalibrasi probabilitas baru dalam E3. Syarat acceptance terpisah wajib memakai evaluasi agregat A5 dan audit A6.

## Input dan penggunaan

`selection_plan.csv`: header `id,family_id,gold,source,fold`; source canonical `human_dev` atau `colloquial_train`, fold 1–5. Tidak ada kalimat. 

`replay.csv`: kolom plan + `p_clarify,p_expense,p_purchase,http_accept,http_clarify,e0_http,http_original`. Probabilitas ketiganya kosong hanya bila model bypass. Tiap ID tepat satu kali dan keluarga tidak boleh melintas fold. Hanya hasil pengembangan yang boleh dipersistenkan. 

`replay_provenance.json`: minimal schema=1, stage=group_oof_http_replay, parent_experiment=E1 atau E2, temperature=1, protocol_sha256, fold_plan_sha256, predictions_sha256. SHA256 dicek ulang terhadap byte input. Plan, replay dan sumber parent dipastikan oleh A1/A5/A6.

```bash
python -m research.v4c.thresholds \
  --protocol docs/ai/V4C_PROTOCOL.md \
  --expected-protocol-sha256 <frozen-sha256> \
  --fold-plan <selection_plan.csv> --oof <replay.csv> \
  --provenance <replay_provenance.json> \
  --output research/v4c/results/E3/selection.json
python -B -m unittest discover -s research/v4c/tests -p test_thresholds.py -v
```

No feasible → report tersimpan, exit2; mismatch provenance/data → fail sebelum selection report. Tes metadata-only 14/14 lulus pada 30 Desember 2026, Python `-B` in-memory karena sandbox read-only, termasuk fixture 660 baris sintetis buatan untuk unit testing, bukan korpus atau pelatihan: 441 grid dan 5.000 bootstrap. Tidak ada akses human_val, kalimat uji, probabilitas asli eksperimen atau fitting. Setelah freeze, koordinator mengizinkan execution sesuai urutan E0–E3; temuan/threshold hasil sebenarnya belum ada.
