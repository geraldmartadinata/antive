# Audit pin protokol V4c & PR V4-fixes

Status **PASS**. Tidak mengubah main, tidak merge/deploy, tidak mengakses raw CSV manusia, tidak fitting/menilai human_val.

## Pin protokol
Dari byte GitHub, protokol awal SHA db263dc01022b4bb58821bd204998c101c4f9280171b2247d1fa85183b185631 → final SHA 42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12 pada integrasi 2dddd0cf. Unified diff dua perubahan: istilah E1 "data pengembangan yang ditulis manusia" menggantikan "data lapangan pengembangan"; PR #8 head `c359c31559994da42b400b2b0e9afc6de024addc` dipin. Tidak ada perubahan metode, hipotesis selain redaksi, acceptance, dataset, atau threshold. Penilaian awal data tetap berlaku dengan pin ini.

## PR #8 exact head
GitHub: OPEN/unmerged, base/main `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`; head `c359c31559994da42b400b2b0e9afc6de024addc`. Dari app commit 76a2bdb ke head hanya 6 berkas evidence/docs (HANDOFF, V4_FIXES, dua skrip audit, dua agregat). Hash lokal model V4 e8271d20c0f372944a4e50b33a3eea2444093e221257714a356b322007858032, background 91fe00408f3dde689926de62dda0a59745e3a97db6439a718af96130995ce9b3; ambang expense=.55/purchase=.70 persis. Tidak ada V5 model atau dataset manusia di PR.

| Set terbuka | Benar sebelum → sesudah | Macro-F1 | FE sebelum → sesudah | Membaik/memburuk |
|---|---:|---:|---:|---:|
| old150 |126→132|.841037→.880020|0/100→0/100|6/0|
| recovered466 |410→416|.881675→.893865|0/311→0/311|6/0|
| U3 120|117→118|.975102→.983332|0/80→0/80|1/0|
| new_dev150|111→111|.746394→.746394|0/100→0/100|0/0|

92/92 pemeriksaan agregat (8 matriks, class recall, F1, akurasi, false-expense, paired counts, SHAP gate) cocok. Total 886 kasus, 13 membaik, 0 memburuk, 873 label sama, 14 perubahan status FX; final SHAP cocok dan aditif 886/886. Uji ulang **HTTP aktual** memakai exact final PR clean checkout dan original baseline: 1.772 permintaan, aggregate JSON hasil serialisasi identik dengan file PR selain SHA komit aplikasi (head dokumen baru), semua gate true, **exit0**. Tidak ada raw per-row output tersimpan. Percobaan pembanding Python awal mengira tuple label vs JSON list berbeda; pembanding serialisasi JSON memperbaiki jenis kontainer, bukan hasil eksperimen (semua angka sama).

Pengujian ulang exact clean PR: Python 110 tes,109 lulus, 1 skip bawaan, exit0; Node22/22, exit0. Percobaan read-only awal gagal membuat direktori temp OCR; retry izin hanya file sementara menyelesaikan seluruh suite, tidak melonggarkan tes. OCR smoke evidence PR tiga invoice fiktif HTTP 200 dengan total benar/no-store dan consent kosong403; tidak melakukan OCR live ulang pada audit ini. Tidak menyatakan model menggeneralisasi.

## Pemeriksaan integrasi
Clone dangkal terpisah, clean detached HEAD = git ls-remote origin refs/heads/ml-v5 = `9f7554f9ce64e0603e72b9635064b810ed0c6dc1`; main sama 65cabdb. SHA protokol final benar; tiga nama CSV manusia (source, split dev, split val) tidak ada pada tree. Satu fetch awal mengalami pergerakan branch; fetch ulang exact SHA yang diperiksa metadata menghasilkan exit0. Tidak mengakses kembali data manusia atau menyalin raw data ke integrasi.

Bukti mesin: `PINNED_PROTOCOL_PR_REVIEW.json`. E0 boleh evaluasi sesuai scope A5; E1/E2 masih membutuhkan korpus/lineage/fold pin serta audit sebelum fit.
