# Pemeriksaan protokol dan impor awal V4c

**PASS** untuk praregistrasi awal dan integritas data; bukan persetujuan fitting E1/E2. Sumber commit A2 `4997931d5fa6484b54e2c85c8e6db68e9aecb316`. Tidak melatih, menilai human_val, mengubah ambang, atau mengakses hasil per baris.

## Bukti data (hitung ulang independen)

- Hash protokol dihitung dari byte GitHub: `db263dc01022b4bb58821bd204998c101c4f9280171b2247d1fa85183b185631` (12.820 B).
- Sumber 120 kalimat uji yang ditulis manusia: `c7b9eff2f8dfc284d8c2ee7cee70e979fb3af6efc45385bfd9597310dcbb5b0c` (13.293 B). Kedua split SHA dan ukuran tepat sama dengan protokol/source audit. Proyeksi baris source → split sama seluruh kolom tanpa perubahan.
- 60 dev / 60 val, masing-masing 19 purchase, 18 expense, 23 clarify; 7 label diperbaiki (dev3/val4), seluruh catatan koreksi sesuai. Label asli 40 purchase/41 expense/39 clarify, bukan label resmi evaluasi V5 yang telah diselaraskan. Tidak menghitung ulang hasil V5.
- 120 ID, 120 family, 120 teks ternormalisasi unik; tak ada family silang. 3.600 pasangan lintas split, max masked token Jaccard .555556, tidak ada exact/normalized/near ≥.8.
- 9 sumber historis: **1.402.800 perbandingan**; jumlah baris dan SHA setiap sumber cocok laporan A2, 0 exact/near ≥.8, maksimum keseluruhan .6. Meliputi fit V4 asli, dev466, V3 fit/dev, legacy regression, U3-120, intent corpus V5, intent-examples dan slot dev. Bukti rinci `PRETRAIN_DATA_REVIEW.json`.
- Audit pola seluruh field: 0 email/phone/card/address/credential/labeled identifier/10 digit kandidat. Audit tambahan text+label_note per split via `verify_v4c.py`: sembilan cek PASS, semua kandidat PII nol (exit 0).
- Metode: baca byte base64 blob GitHub ke proses Python untuk hash, parsing dan pengecekan projection/privasi tanpa output teks; implementasi terpisah parser/overlap JS memeriksa 9 berkas historis, byte SHA-256 (self-test abc) dan semua pasangan. Hanya hasil agregat ditampilkan. Tidak menganggap audit ini membuktikan tidak pernah ada akses val oleh orang/agent, atau tidak ada kemiripan semantik.
- Hash skrip fit V4 asli `bb92263cf1b99a60ec828461bb6284e8eea85d04c08d334f81372a6b953f9dbf` dihitung ulang dari byte, cocok. Artefak E0 masih harus dipin dari PR v4-fixes setelah tes.

## Audit protokol

| Pemeriksaan sebelum fit | Status |
|---|---|
| Empat hipotesis E0/E1/E2/E3, riset primer, no eksperimen kelima | PASS |
| E0 V4 bobot/ambang tetap, no fit, exact v4-fixes pin | PASS kontrak; pin PR masih menunggu |
| A2 split dan no-human_val training/feature/tuning; A5 saja sekali per eksperimen, agregat | PASS |
| E1 korpus ≥600/≥200 family/≥200 tiap label, turunan human_dev family asli | PASS kontrak; korpus/provenance/overlap/lineage belum diaudit |
| Legacy fit 4.089 tetap dipakai, held-new grouped-stratified 5-fold, E0 held rows identik | PASS kontrak; assignment fold dan trainer allowlist harus dipin |
| E2 fitur umum dan kontra | PASS kontrak, kode/tes belum |
| E3 sumber ditentukan OOF saja, FE ≤ E0 held-new, recall expense→macro-F1→tie deterministik, HTTP parity | PASS |
| Lima set termasuk U3 120, label dan hash lama tetap, CI95 | PASS |
| Acceptance bagian 5 persis (FE tiap set, recall+10pp, F1 naik/old −≤2pp, recall drop≤5pp, size/p95/SHAP, audit) | PASS |
| Final lock 60 baru, 20/kelas, Claude, anotasi slot yang ada, batas FE dan superiority CI/approval | PASS |
| Stop tanggal 3 Januari 2027 atau seluruh percobaan gagal, tidak melonggarkan | PASS |

**G-C0 awal didukung.** E0 baru dijalankan setelah exact PR head aplikasi/pin model/threshold. Sebelum fit pertama, coordinator harus memeriksa korpus baru, lineage/family, overlap val dan set lama tanpa menampilkan val, dan fold/allowlist. Protokol mengizinkan E3 fallback jika E1/E2 FE tinggi tetapi threshold masih harus FE ≤ E0—bukan pelonggaran kandidat. Seleksi final berdasarkan val hanya setelah eksperimen selesai, tanpa adaptasi, dan bukan bukti akhir. Pengujian dengan penulis di luar tim adalah langkah berikutnya. Tidak menjalankan evaluasi human_val sebagai A6.
