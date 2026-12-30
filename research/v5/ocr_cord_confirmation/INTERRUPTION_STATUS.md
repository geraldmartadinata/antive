# Status penghentian evaluasi CORD — 30 Desember 2026

**Status: dihentikan, hasil tidak tersedia.** Sekitar 23.48 WIB executor cloud diganti ketika kedua evaluasi berjalan. Pesan kegagalan pada confirmation: `exec-server transport disconnected; failed to resume exec-server session: exec-server protocol error: executor key changed during session recovery`. Pada evaluasi sekunder, proses kandidat berakhir dengan exit code 1. Workspace dan jurnal yang diperlukan untuk melanjutkan atau menghitung hasil tidak tersedia setelah gangguan. Pemilik sudah diberi tahu dan menginstruksikan penghentian tanpa retry.

## R3 confirmation study (terpisah)

- [Protokol preregistrasi](CONFIRMATION_PROTOCOL.md) — exact local freeze `00a2e98921ef2b795f5f7880d01fc1397b321494`; [dedup aggregate](r3_freeze/dedup-aggregate.json): 300 sampel drawn, 0 overlap exact cross-split, 0 duplikat internal, 300 retained. Eligibility label dan denominator evaluasi akhir tidak tersedia.
- [Frozen patch](r3_freeze/round3.patch) dan [run authorization provenance](r3_freeze/RUN_AUTHORIZATION_PROVENANCE.json) dipublikasikan sebelum hasil pada commit [8d56c59](https://github.com/geraldmartadinata/antive/commit/8d56c59e2dbd75872aefa26ef38a593e9fa75728). Engineering freeze tidak sama dengan hasil confirmation.
- Progress terakhir terkonfirmasi sekitar 23.43 WIB: baseline 70/1.500 unit selesai, 71 unit telah dimulai; kandidat R3 belum terkonfirmasi mulai. Ini hanya penghitung eksekusi, bukan skor. Tidak ada accuracy, wrong-rate, paired CI atau keputusan gate confirmation yang dapat dilaporkan.

## Evaluasi sekunder actual application path

- [AMENDMENT_2 (post-hoc)](../ocr_cord_app_path/AMENDMENT_2.md) tetap studi sekunder, bukan gate primer.
- Baseline 500/500 unit selesai (exit 0). Progress kandidat R2 terakhir terkonfirmasi 64/500 unit sebelum proses exit 1. Jurnal hilang/tidak tersedia, backup privat yang dapat dipulihkan belum terverifikasi. Tidak ada skor baseline sekunder, skor kandidat, paired CI, atau keputusan evaluasi sekunder yang tersedia. Penghitung eksekusi tidak menunjukkan performa.

## Keputusan dan batas

- Tidak ada partial score yang diperiksa, dipublikasikan, atau direkonstruksi. Tidak ada rerun, resume, fitting, atau R4. Jangan memulai evaluasi baru atau ulang tanpa arahan pemilik.
- Hasil primer resmi yang telah selesai dan dipublikasikan sebelumnya [625bfde](https://github.com/geraldmartadinata/antive/commit/625bfde598950645b7456008c9b252a25a766fd3) tetap berlaku: baseline 244/475 benar; R2 ditolak karena gate wrong pada tilt gagal. Penghentian kedua studi berikutnya tidak membatalkan keputusan itu.
- Patch produksi telemetry tetap arsip, belum diterapkan. Tidak ada perubahan app/main/config, PR, merge, atau deploy. Tidak ada gambar struk, OCR text, entry jurnal, per-receipt ID/hash/gold/pred, kredensial, atau path privat yang disertakan.

Checkpoint ini hanya catatan penghentian dan progress eksekusi, bukan hasil evaluasi baru.
