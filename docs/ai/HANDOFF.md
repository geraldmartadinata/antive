# Antive AI — handoff final 30 Desember 2026

## Status
- V5 M0–M5.2 selesai; L1/L2 ditolak, V4 tetap model produksi. Freeze penelitian V5 a8e31058 tidak berubah; hasil resmi 120 kalimat uji yang ditulis manusia disimpan agregat.
- V4c E0–E3 selesai sesuai protokol `42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12`; E1/E2/E3 gagal acceptance. E3 46/60, F1 .754656 vs E0 .723563, FE3/42 vs2/42, expense recall 9/18 tetap. Tidak ada kandidat rilis, eksperimen kelima, atau ujian akhir Claude. Runtime E3 5b1a848cae23a3a848c3a1496ab486c8d4a91e2c hanya hasil penelitian.
- PR #8 V4-fixes `c359c315` telah di-merge oleh pemilik ke main `176eb5332d204e23765d06d79ebf6f3573d43a84`; GitHub status Vercel rate limited, production belum terverifikasi. Patch parser tambahan tetap terpisah, branch lokal `dd8e3a4e132559e459c950a182d277490fe36f72` dari exact main, 886 HTTP pair tidak ada regresi label/harga. Tidak membuka PR, merge, atau deploy.
- Semua artefak aman, model/bg/manifests dan agregat ada di repo; 3 CSV secara eksplisit disetujui. Human_val hasil individu privat (tidak dipush). Jangan baca atau evaluasi ulang human_val. 

## Reproduksi dan langkah berikutnya
1. [INDEX](INDEX.md), [RESULTS](RESULTS.md), [MODEL_CARD_V4C](MODEL_CARD_V4C.md), [QUEUE](QUEUE.md), [WORKLOG](WORKLOG.md), [audit akhir](../../research/v4c/audit/E3_FINAL_REVIEW.md). Untuk restore dan exact runtime lihat [EVALUATION](../../research/v4c/EVALUATION.md) dan README safe_artifacts masing-masing. Jangan jalankan ulang val; A6 restore/checks hanya artefak dan agregat. [Audit restore final](../../research/v4c/audit/FINAL_RESTORE_REVIEW.md).
2. Final restore-only independent audit selesai: 13 ZIP/39 members, 8/8 aggregate SHA, 20 confusion matrices cocok. Aktivitas V4c berakhir; QUEUE seluruh pekerjaan selesai (G-C2 tidak berlaku). Pemilik telah merge PR #8 sendiri, tunggu production menjalankan 176eb533 untuk PR parser. Tidak ada model lanjutan tanpa instruksi baru. Pengujian dengan penulis di luar tim adalah langkah berikutnya.
3. Izin owner 20:49:52: push aman hanya branch eksperimen, tidak ada main/deploy/force/delete/paid/new human data tanpa izin; tidak pernah PII/kredensial/struk asli/hasil per baris human_val. Batch ≤15 menit ketika ada perubahan.

## Penutupan 30 Desember 21:18 WIB
- V4c ditutup, tanpa pelatihan atau evaluasi ulang. [Audit tahap recall](../../research/v4c/audit/HUMAN_VAL_EXPENSE_STAGE.md) dari bukti tersimpan: E0 12/18 raw, 11/18 threshold, 9/18 guard V4 dan downstream; E1–E3 stage antara tidak tersimpan, HTTP 9/18. Jangan menghitung ulang human_val.
- Sesuai [Vercel Git config](https://vercel.com/docs/project-configuration/git-configuration#matching-multiple-branches), hanya branch `ml-v5` dan `ml-v5-a*` mematikan automatic Git deploy menggunakan `git.deploymentEnabled`; main dan branch lain tidak diubah.
- Setelah batch konfigurasi dan agregat ini, jangan push sampai 31 Desember 2026 22.00 WIB, kecuali pekerjaan berisiko hilang. Parser patch telah disiapkan dan diamankan, jangan buka PR/merge sebelum production menjalankan 176eb533. Tidak ada production deploy otomatis oleh tim.
