# A1 handoff — arsip V4
- Baseline integrasi 0dce08a; branch ini hanya kerja A1. Main tidak diubah.
- T1 fit.csv pulih asli: 4.089 baris, SHA 4bb6b006edffe3438d9aa69301d69fdc8af752b368c9987caaab48d0e580823b; manifest `research/v5/wip/archive/RECOVERY.md`.
- Checkpoint ini menyimpan 11 member `v4/training/` yang berasal dari arsip kandidat V4, semuanya asli (blob byte-preserving); data sintetis dan pemeriksaan PII awal lulus. Data tidak digunakan untuk V5. Tidak ada ZIP, laporan, struk atau data pengguna.
- Sedang berjalan: pemulihan kode pendukung V3/V4, model card, sejarah, evaluasi historis dan pencarian artefak V4b/72/OCR. Jangan jalankan train.py sebelum G1; file tersebut salinan historis, butuh runtime asli pendamping.
- Setelah G1: gunakan folder keluaran baru jika mereproduksi V4; V4 production tetap beku; tidak ada deploy/main.
