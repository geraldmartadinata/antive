# Replacement confirmation — interruption log (execution progress only)

## 2026-12-31, sekitar 00.08 WIB

Cloud executor diganti saat baseline group 01 berjalan. Progress terakhir terkonfirmasi: 61/125 unit selesai, 62 unit dimulai. Recovery sesi literal timeout setelah 45 detik; setelah reattach workspace kosong. Tidak ada journal grup lengkap yang bertahan; 0/24 grup committed/verified di remote. Progress sesungguhnya setelah observasi terakhir tidak diketahui. Tidak ada skor, label individual, OCR, status per-struk, atau agregat yang dibaca/dilaporkan.

Sesuai [CONFIRMATION_AMENDMENT_1](../CONFIRMATION_AMENDMENT_1.md) dan izin pemilik atas restart hanya grup yang belum committed, baseline group 01 eligible untuk restart dari awal karena belum ada checkpoint lengkap lokal maupun remote. Ini bukan replacement study kedua: tetap 12 grup baseline lalu 12 grup R3, satu worker aktif, grup selesai dan remote verified sebelum grup berikut. Persiapan recovery memulihkan dan memverifikasi exact frozen source/runtime/dataset/sample dan authorization sebelum inferensi; tidak ada perubahan ilmiah, R4, retraining atau retune. Tidak boleh menjalankan ulang grup yang sudah committed; fatal/mismatch STOP. Source freeze [9c0d7c06](https://github.com/geraldmartadinata/antive/commit/9c0d7c066d8f504327ec626db8741d59f9ea9a30) dan original primary baseline/R2 gate FAIL tetap berlaku; app-path permanently cancelled.

Catatan ini tidak menunjukkan performa atau hasil evaluasi.
