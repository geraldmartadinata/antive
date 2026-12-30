# Audit korpus V4c sebelum fit (A6)

**PASS 16/16** untuk korpus baru, lineage human_dev, overlap historis, dan screening pola privasi. Belum memeriksa assignment OOF A1; tidak melakukan fit atau penilaian human_val, tidak membaca berkas val. Berkas data manusia dan korpus baris tidak dipublikasikan melalui audit ini.

CSV korpus lokal SHA-256 `e317539405374e62242ff8e8cac0d028a43550bd7c67a74899b9d802234b8569` (86.790 B). Human_dev SHA pin exact 5edac08e83d4fb96f165e3d20c5139ee61d1f73d35b35bae09e8f13379af04ee. Seluruh 647 contoh korpus bertanda AI: 216 purchase, 216 expense, 215 clarify, 239 family. Bila ditambah 60 human_dev: 707 baris / 240 family baru. 107 variasi pada 59 family human_dev (label dan family asal cocok seluruhnya); 540 baris dari 180 family kontras berbeda (tiga label per family, tak bertumpang tindih family dev). Semua ID, NFKC-normalized dan normalisasi aktual V4 unik. Cakupan kategori dilaporkan A2; belum menjadi bukti pengguna umum.

- 248.876 pasangan lintas family baru; 0 near ≥.8, maksimum .625.
- 7.563.430 pasangan korpus vs sembilan sumber historis; SHA tiap sumber cocok, 0 exact normalized/V4 normalized/near ≥.8, maksimum .555556. Semua label historis tetap.
- Screening seluruh field korpus: 0 email/phone/card/address/credential/labeled identifier/10digit kandidat. Tidak membuktikan tidak adanya rahasia arbitrer.
- Hasil overlap val **laporan A2**, pemeriksaan metode tervalidasi: deterministic quarantine tanpa teks/ID/pasangan dicetak, SHA val pin, 0 exact/near, max .416667. A6 tidak membaca maupun mengevaluasi human_val dalam audit ini.
- A2 mencatat satu draft family dikeluarkan karena exact normalisasi V4. Draft audit (hash, jumlah, quarantine) berbeda dengan accepted-only PSV yang dapat mereproduksi CSV keluaran; jangan mengklaim reproduksi metadata draft dari PSV yang telah disaring.

Reproduksi agregat saja dari checkout dan input yang hanya diakses secara privat dan sah:
```
python -B research/v4c/audit/audit_colloquial.py --repo <repo> --human-dev <human_dev.csv> --corpus <colloquial_train.csv> --audit <colloquial_audit.json>
```
Source dan data hash wajib cocok. Tidak ada parameter val, no eval. Hasil `COLLOQUIAL_REVIEW.json` adalah audit aktual dengan scope ini.

Lanjut: A1 harus meminjamkan **metadata** fold assignment, exact holdout/new families dan allowlist trainer; E1/E2 hanya setelah pin ini dievaluasi. Pengujian dengan penulis di luar tim adalah langkah berikutnya.

Four synthetic artifact hashes/bytes independently verified from A2 commit fdb4c6bc36193972f70b6377ab5e9cb1334a7118 (4/4 match). A2 separate privacy report says no verbatim or ≥12-character substring of whole human sentences, no original text column; A6 does not reproduce val-dependent check.
