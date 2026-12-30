# A1 handoff — M0.1 evidence complete
- Branch ml-v5-a1; main tak diubah. Model V4 bytes beku tetap dipakai. `research/v5/wip/archive/` berisi salinan byte member asli yang sudah direview, tanpa ZIP pribadi/struk/laporan/kredensial.
- Fit 4089, dev 466, original training script/config/grid/predictions, runtime V3/V4, U3 120 + historical replay layout, XGB 97 + model/hasil dipulihkan. Model card/history/RECOVERY memisahkan fakta dan yang tidak diketahui.
- T1 belum ditemukan: 72 + slot, tambahan 240/bobot/latar V4b, OCR rotasi 40×5. OCR 48 lama bukan eksperimen sama. Prompt/LLM penulis dan kronologi individual regex lama tidak diketahui.
- Tidak ada fit dijalankan. Reproduce read-only: dari root `python -B -m research.evaluate_parse_v4 --handoff research/v5/wip/archive/replay --output /tmp/v4-replay.json --check`. Runtime archive: `cd research/v5/wip/archive/v4 && python -B -m unittest discover -s tests -p 'test_*.py'`. Training hanya sesudah G1: `python -B training/train.py /tmp/v4-reproduced-new` pada venv requirements historis.
- A3 independen merecheck 11 data/hash/grid; A6 clone check dan coordinator merge ke ml-v5. Setelah G1 baru M2.1. Tidak melihat set terkunci V5.

Archived CLI `predict.py` restored exactly (SHA ecfe039c6aef4da9240f1e204d63839704a00380bb895133264f48f21a7e0be4); runtime integrity list now complete.
