# Kartu data V4c (pengembangan)

120 kalimat uji yang ditulis manusia: kalimat ditulis manual oleh anggota tim berdasarkan skenario yang disusun dengan bantuan AI. Pemilik mengizinkan penyimpanan versi baru ini di repo publik. Seluruh set dahulu dipakai menguji V5, kini **bukan holdout**. Hasil resmi V5 dan input hash saat uji tetap terpisah; tujuh label diselaraskan untuk V4c, tanpa mengulang penilaian V5.

| Sumber | Baris | Purchase | Expense | Clarify | Penggunaan |
|---|---:|---:|---:|---:|---|
| human_dev.csv | 60 | 19 | 18 | 23 | fit, desain fitur/korpus, OOF pengembangan |
| human_val.csv | 60 | 19 | 18 | 23 | satu penilaian/eksperimen oleh A5, angka agregat saja |
| kalimat-manusia-120.csv | 120 | 38 | 36 | 46 | arsip byte persis; bukan input trainer |

Kolom sumber dipertahankan: id,text,label,label_original,label_note,slice,split,family_id,price,payment_method,months. Tidak ada kolom item. SHA, label dan catatan koreksi, jumlah baris serta hasil audit otomatis tersedia di `human_import_audit.json`. Jaccard token ≥.8 (digit mask, NFKC, casefold) antar dua split dan terhadap sembilan file historis =0, duplikat family/exact=0. Pemeriksaan pola PII/kredensial per field =0; tidak menjamin semua tipe PII dapat diketahui. Script impor tidak mencetak teks, termasuk human_val. A5 tidak mengirim hasil per-baris. Jangan memeriksa human_val untuk ide baru walaupun arsipnya publik.

Data V4c dilatih dengan V4 fit asli 4.089 + human_dev dan korpus informal bertanda AI (append setelah korpus lulus audit). Angka sintetis dan pengembangan tidak representatif pengguna umum. Pengujian dengan penulis di luar tim adalah langkah berikutnya.

Reproduksi tanpa menampilkan data:
```
python -B research/v4c/data/import_human.py research/v4c/data/kalimat-manusia-120.csv /tmp/v4c-import-replay --repo .
```
