# Paket bukti AI Antive

- [HANDOFF](HANDOFF.md): status, perintah, batas.
- [QUEUE](QUEUE.md): status pekerjaan dan pemilik.
- [DECISIONS](DECISIONS.md): keputusan dan sumber primer.
- [CLAIMS](CLAIMS.csv): daftar angka laporan lama, catatan status; ledger bukti; tidak mengesahkan klaim historis tanpa data. Angka historis tanpa artefak masih `TIDAK DAPAT DIREPRODUKSI sementara`; dipertahankan sebagai keterbatasan sampai bukti ditemukan.
- [IMPULSIVITY_STUDY_PROTOCOL](IMPULSIVITY_STUDY_PROTOCOL.md): desain studi, tidak dijalankan.
- [MODEL_CARD_V4](MODEL_CARD_V4.md), [TRAINING_HISTORY](TRAINING_HISTORY.md), [DATA_CARD](DATA_CARD.md), [LABEL_GUIDE](LABEL_GUIDE.md), [EVAL_PROTOCOL](EVAL_PROTOCOL.md) tersedia dan terkunci G1. [AUDIT_T1_T10](AUDIT_T1_T10.md) dan [GATE1_QA](../../research/v5/audit/GATE1_QA.md) menjelaskan bukti. [MODEL_CARD_V5](MODEL_CARD_V5.md), [RESULTS](RESULTS.md), [ERROR_ANALYSIS](ERROR_ANALYSIS.md), [LIMITATIONS](LIMITATIONS.md) selesai untuk evidence development dan final rejection; [manifest frozen research-only](../../research/v5/configs/frozen_candidate.json), [reproduction](../../research/v5/README.md). [Agregat V5](../../research/v5/results/locked/hasil-uji-terkunci-agregat.json) dan [audit](../../research/v5/audit/LOCKED_AGGREGATE_REVIEW.md) selesai.
- [Baseline historis](../ai-handoff.md): referensi sebelum branch ml-v5.
- Production tetap V4; tidak ada data uji terkunci baru di repo. Bekas set V5 telah dikonsumsi dan hanya boleh menjadi data pengembangan V4c sesuai protokol. Angka laporan bukan semua bukti independen.

- Freeze research-only immutable SHA [`a8e31058`](https://github.com/geraldmartadinata/antive/commit/a8e31058d46e6037a48500130e80051fa8a37393), [strict replay](../../research/v5/audit/REPRODUCTION_FINAL.json), [synthetic frozen smoke](../../research/v5/audit/FROZEN_SYNTHETIC_SMOKE.json), [frozen suite](../../research/v5/audit/FROZEN_SUITE_REVIEW.json). V5 ditutup sebagai penelitian negatif; hasil resmi dari 120 kalimat uji yang ditulis manusia sudah tercatat. V4c menunggu protocol freeze sebelum eksperimen.

## V4c (E0–E3 selesai, semua kandidat ditolak)
- [Protokol](V4C_PROTOCOL.md) · [Model card V4c](MODEL_CARD_V4C.md) · [Data](../../research/v4c/data/DATA_CARD_V4C.md) · [Agregat semua eksperimen](../../research/v4c/results/evaluation_summary.json) · [Audit akhir](../../research/v4c/audit/E3_FINAL_REVIEW.md)
- [Rekonstruksi runtime](../../research/v4c/EVALUATION.md), [arsip E1](../../research/v4c/results/E1/safe_artifacts/README.md), [arsip E2](../../research/v4c/results/E2/safe_artifacts/README.md), [E3 selection/artefak](../../research/v4c/results/E3/README.md).
- [PR #8 V4-fixes](https://github.com/geraldmartadinata/antive/pull/8) owner merge only. [Patch parser terpisah](../../research/v4c/parser_fixes/README.md) bukan bagian eksperimen.
- [Final restore/reaggregation audit](../../research/v4c/audit/FINAL_RESTORE_REVIEW.md): 13 ZIP, 39 exact members, 8/8 aggregate hashes, 20 confusion matrices terverifikasi; tidak ada rerun human_val.
- [Analisis tahap recall pengeluaran human_val dari hasil tersimpan](../../research/v4c/audit/HUMAN_VAL_EXPENSE_STAGE.md) · [JSON agregat](../../research/v4c/audit/HUMAN_VAL_EXPENSE_STAGE.json). Tidak ada evaluasi ulang.

## OCR CORD-v2 (evaluasi eksternal baru, protokol terkunci)
- [Protokol dan gate](../../research/v5/ocr_cord/PROTOCOL.md) · [reproduksi](../../research/v5/ocr_cord/README.md) · [manifest dataset pin](../../research/v5/ocr_cord/dataset_manifest.json) · [audit skema validation-only](../../research/v5/ocr_cord/source_audit/validation_schema.json).
- Local freeze sebelum akses test `9f11a6b73c076a5101cb62a4d546292526d36e82`, parent exact main `176eb533`, SHA256 `6fc56d563382f5b1cd43c526c18b64d2b32428daba933ef439d11ade8389df5d`. Stage publik source-only; belum ada hasil OCR CORD dalam checkpoint ini. Dataset/struk/teks mentah tidak dipublikasikan. Benchmark sintetis lama 40×5 tetap belum dipulihkan.

- [CORD AMENDMENT_1](../../research/v5/ocr_cord_privacy_amendment/AMENDMENT_1.md) · [wrapper offline](../../research/v5/ocr_cord_privacy_amendment/run_offline.sh): owner-authorized privacy-only one-time fresh baseline; original protocol frozen. Exact local amendment `25a60ebf8061430ea05f934f3bec12bf640a215b`; document SHA256 `9f2638e5cc5f818c7b775086fcbd5636334a74485a20522699df9d4e6b5138c1`, wrapper SHA256 `00419611aef68d196d6a2484c643aded4ea4177cdd7837a89a709c28f06837f2`. Old partial folder tetap privat, no partial score; replacement 500 once, wajib parity semua 13 completed; interruption/mismatch STOP. Tidak ada hasil evaluasi CORD di checkpoint amendment ini.

- [Arsip usulan production telemetry](../../research/v5/ocr_telemetry/README.md) · [patch source](../../research/v5/ocr_telemetry/production_telemetry.patch) · [evidence](../../research/v5/ocr_telemetry/evidence.json) · [exact parity](../../research/v5/ocr_telemetry/exact-comparison.json) · [SHA256SUMS](../../research/v5/ocr_telemetry/SHA256SUMS). 280/280 seluruh field stabil fixture sintetis cocok, 112/113 Python (1 skip lama), Node22/22. Target exact main 176eb533, archive only, tidak diterapkan pada CORD runtime atau production. Tidak ada CORD data/test; butuh persetujuan pemilik sebelum merge/deploy.

- [CORD AMENDMENT_2](../../research/v5/ocr_cord_app_path/AMENDMENT_2.md) · [validation report](../../research/v5/ocr_cord_app_path/VALIDATION_REPORT.md) · [aggregate](../../research/v5/ocr_cord_app_path/VALIDATION_AGGREGATE.json) · [paired diagnostic](../../research/v5/ocr_cord_app_path/VALIDATION_PAIRED_DIAGNOSTIC.json) · [manifest](../../research/v5/ocr_cord_app_path/SOURCE_EVIDENCE_SHA256.json). Post-hoc actual browser→API, 20 fixed validation struk×5 (100 outcome), app62 benar vs raw65, Δ−3 poin CI [−13,+4]; bukan evidence test atau acceptance primer. Harness pre-inference `31ac133c88442e72afe3455cd71df22c64d1dd1f`, manifest SHA256 `ad8bccd0bcfb0266f143c34878ed10900ff6bf1b0064bf0426194a30cc1faedd`. Uji sekunder hanya setelah kandidat primer frozen dan disetujui; tidak ada test/row-level artifact pada checkpoint ini.

- [Baseline official CORD (agregat-only)](../../research/v5/ocr_cord/results/baseline/summary.json) · [grafik CSV](../../research/v5/ocr_cord/results/baseline/graph.csv) · [parity 13/13](../../research/v5/ocr_cord/results/baseline/parity.json) · [candidate freeze development report](../../research/v5/ocr_cord/candidate_freeze/DEV_REPORT.md) · [SHA/provenance index](../../research/v5/ocr_cord/results/PUBLIC_BASELINE_CANDIDATE_FREEZE.json). Baseline 500 attempts, 475 eligible, 244 correct/212 empty/19 wrong; kandidat lokal `978f2cbc599b053361ec5c80630e062f08170e72` dibekukan, dev validation R2 347/490, synthetic280/280. Owner mengizinkan baseline agregat sesudah freeze; tidak ada hasil test kandidat, per-struk data, atau bundle publik. Archive patch only; tidak menginstal atau deploy.

- [Hasil test primer baseline vs frozen R2](../../research/v5/ocr_cord/results/primary_candidate/summary.json) · [grafik CSV](../../research/v5/ocr_cord/results/primary_candidate/graph.csv) · [verification](../../research/v5/ocr_cord/results/primary_candidate/verification.json) · [SHA256 manifest](../../research/v5/ocr_cord/results/primary_candidate/ARTIFACTS.sha256). 500/500 keduanya, 475 eligible, benar244→298 (+11,37 poin, paired CI95 [+5,89;+17,26]), original44→53; **gate FAIL karena wrong tilt5→6**, pertahankan baseline. Tidak ada retune, rerun, rilis, atau per-struk detail. Secondary post-hoc masih terpisah, bukan penentu gate.

## Studi R3 confirmation terpisah (preregistered sebelum train download)
- [Confirmation protocol](../../research/v5/ocr_cord_confirmation/CONFIRMATION_PROTOCOL.md) · [dataset pin](../../research/v5/ocr_cord_confirmation/dataset_manifest.json) · [sample input plan](../../research/v5/ocr_cord_confirmation/sample_order.json) · [runner/scorer](../../research/v5/ocr_cord_confirmation/run_confirmation.py). Exact local freeze `00a2e98921ef2b795f5f7880d01fc1397b321494`, SHA256 `52c297c72f9e648edd4b649e2b1923dcc9b4c69792b8cce6b0d6e15367b648df`, A6 pre-download PASS. 300 precommitted input ordinals from official train800, seed20261231; exact cross/within duplicate exclusions, no replacement, validation-only R3 development, one-shot confirmation. Gate baru tidak menggantikan gagal official R2; tidak ada train data/hasil/per-row record pada checkpoint source ini.

- [Frozen R3 engineering report](../../research/v5/ocr_cord_confirmation/r3_freeze/R3_REPORT.md) · [patch from-main](../../research/v5/ocr_cord_confirmation/r3_freeze/r3-from-main.patch) · [dev validation](../../research/v5/ocr_cord_confirmation/r3_freeze/r3-validation.json) · [source evidence manifest](../../research/v5/ocr_cord_confirmation/r3_freeze/SOURCE_EVIDENCE_SHA256.json) · [dedup aggregate](../../research/v5/ocr_cord_confirmation/r3_freeze/dedup-aggregate.json). Kandidat exact local `a08c1d38a08af5d84e6036bf6669ba4a3ecb5a2f), A6 engineering PASS, validation347/490 (identik R2), synthetic280/280, Python116/117, Node22/22. Confirmation sample input drawn300 retained300, no exact duplicates. Belum ada hasil confirmation dalam checkpoint ini. Archive patch-only, original R2 FAIL tetap, no deploy.

- [Exact round3.patch against main](../../research/v5/ocr_cord_confirmation/r3_freeze/round3.patch) · [pre-result authorization provenance](../../research/v5/ocr_cord_confirmation/r3_freeze/RUN_AUTHORIZATION_PROVENANCE.json). Patch SHA256 `2ce553e956116db7a7b8c2007047eeeb82295dae83dad7775873fa46d2ece587`, frozen OCR SHA256 `2065c051ddf4134bb27720f594f5b9fdb9dff106b4a2c4105b8cd72a48007680`, authorization SHA256 `4de83cdbdf5af393af0dc2e4ede9d90fc4f8af6456e6f0a0b8e7151e74e8517a` verified equality before run. No confirmation outcomes.

- [STOP: interruption status kedua studi](../../research/v5/ocr_cord_confirmation/INTERRUPTION_STATUS.md): executor diganti sekitar 23.48 WIB, R3 baseline70/1.500 selesai, kandidat belum terkonfirmasi; secondary baseline500/500 selesai, R2 terakhir64/500 lalu exit1. Jurnal tidak tersedia; skor, CI, gate confirmation/secondary tidak tersedia. Owner stop/no retry, tidak ada partial score. Freeze R3 [8d56c59](https://github.com/geraldmartadinata/antive/commit/8d56c59e2dbd75872aefa26ef38a593e9fa75728) dan hasil primary R2 FAIL [625bfde](https://github.com/geraldmartadinata/antive/commit/625bfde598950645b7456008c9b252a25a766fd3) tetap berlaku. Baseline resmi dipertahankan; no deploy.

- [Replacement confirmation amendment 1](../../research/v5/ocr_cord_confirmation/CONFIRMATION_AMENDMENT_1.md): owner approves one replacement, same frozen scientific design, 24 sequential checkpoints of125 units, seven-field status-only journals, no partial score, aggregate only after complete/verified. App-path permanently cancelled. Amendment prose preregistered before inference; runner/scorer/tests/A6 approval pending. No R4 or deploy.

- [Replacement runner](../../research/v5/ocr_cord_confirmation/replacement/run_group.py) · [checkpoint validation](../../research/v5/ocr_cord_confirmation/replacement/checkpoint.py) · [complete-only scorer](../../research/v5/ocr_cord_confirmation/replacement/score_complete.py) · [fictional tests](../../research/v5/ocr_cord_confirmation/replacement/test_replacement.py) · [source verifier](../../research/v5/ocr_cord_confirmation/replacement/verify_source.py): exact A5 local freeze `e8972338ce00c3489f8ccd86afd031f2a85f298d`, A6 PASS, 12 fictional tests and offline preflight pass. Seven source files only; 0/24 groups, no outcomes, runtime authorization still required before inference. App-path permanently cancelled.

- [Replacement interruption log](../../research/v5/ocr_cord_confirmation/replacement/INTERRUPTIONS.md): 00.08 WIB group01 baseline interrupted (61/125 complete, 62 started), 0/24 remote checkpoints. Restart hanya incomplete uncommitted group01 sesuai amendment; no score, no scientific change. App-path cancelled.

- [Replacement group baseline01](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-01.jsonl) — 1/24 complete, 125 units, SHA256 `f753071a7d9c93b98a551fc07ec11217ff177334abeed7be3d6218b0b7e2b89a`; mechanics only, no scores.

- [Replacement group baseline02](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-02.jsonl) — 2/24 complete, 125 units, SHA256 `98a786ba7d3963719c213a2737e056e15b4a8e2f8786ec1edc04a7453b12864e`; mechanics only, no scores.

- [Replacement group baseline03](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-03.jsonl) — 3/24 complete, 125 units, SHA256 `af975a097fd4a2947ec1ed8da454f77889c25c7f8f3235a048636d199336b4cb`; mechanics only, no scores.

- [Replacement group baseline04](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-04.jsonl) — 4/24 complete, 125 units, SHA256 `c78509873c50e099e8602db26af8452c2f30d9840d60ba5993828cddd498d270`; mechanics only, no scores.

- [Replacement group baseline05](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-05.jsonl) — 5/24 complete, 125 units, SHA256 `eb8ace1b89300e8cccd1f71fd9f5634cfb3427dddd6edecb6e0243cd9638cb78`; mechanics only, no scores.

- [Replacement group baseline06](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-06.jsonl) — 6/24 complete, 125 units, SHA256 `d813e55d1b74cc9d900f1b94cc225da98d061e74bd0f0fcc1f4bbf4b7a42ce09`; mechanics only, no scores.

- [Replacement group baseline07](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-07.jsonl) — 7/24 complete, 125 units, SHA256 `6b59c1441ff55522c6170433eba5005f5c14123ebefda3149fc758b8249a0ee1`; mechanics only, no scores.

- [Replacement group baseline08](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-08.jsonl) — 8/24 complete, 125 units, SHA256 `929911a00403a22999b4b97c919a1af93b0c44e84c64291b231f43f5a054050e`; mechanics only, no scores.

- [Replacement group baseline09](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-09.jsonl) — 9/24 complete, 125 units, SHA256 `00ff5b1fa4ad0f3508733c34740b7c8393efa9cdece8e02c3d51d2246d97375c`; mechanics only, no scores.

- [Replacement group baseline10](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-10.jsonl) — 10/24 complete, 125 units, SHA256 `97a6d5ff4dad8c2a0e37b51024794b1e7de20fb859203e6bcb983dd9186b4d5a`; mechanics only, no scores.

- [Replacement group baseline11](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-11.jsonl) — 11/24 complete, 125 units, SHA256 `abc564cc871383adb770261e344d947b4984a929b43ebdd2c71ad572b64fa866`; mechanics only, no scores.

- [Replacement group baseline12](../../research/v5/ocr_cord_confirmation/replacement/groups/baseline/group-12.jsonl) — 12/24 complete, 125 units, SHA256 `73f6549027b8f391c95450c0376af66106c86672f9ff0a9d2e1df07800cb8688`; mechanics only, no scores.

- [Replacement group candidate01](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-01.jsonl) — 13/24 complete, 125 units, SHA256 `b8d70b0bb366d968b68bc42251510e81fa71fa70f4aabe1f236f525c0f633d18`; paired identity mechanics only, no scores.

- [Replacement group candidate02](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-02.jsonl) — 14/24 complete, 125 units, SHA256 `2d6730d56fb811bc499cba58ac759242c153b0ff8198b81352dba2d226730f3c`; paired identity mechanics only, no scores.

- [Replacement group candidate03](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-03.jsonl) — 15/24 complete, 125 units, SHA256 `091583f72dc981b2116f9bf681b0e7f0796874ad2634b4e6e94943353741502e`; paired identity mechanics only, no scores.

- [Replacement group candidate04](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-04.jsonl) — 16/24 complete, 125 units, SHA256 `88369b8c32cb86a42402664e0ad4639ebc7b1249b3653a04e2dddf3c535e9363`; paired identity mechanics only, no scores.

- [Replacement group candidate05](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-05.jsonl) — 17/24 complete, 125 units, SHA256 `4672370c039891ef61f471bb25e255ad3cd1955434e812ae9edea258be69e349`; paired identity mechanics only, no scores.

- [Replacement group candidate06](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-06.jsonl) — 18/24 complete, 125 units, SHA256 `92b562c4188dd4761737c51b1bd60ce38c8734c136cf23e159837a576569f22d`; paired identity mechanics only, no scores.

- [Replacement group candidate07](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-07.jsonl) — 19/24 complete, 125 units, SHA256 `f473ac264edf2081b73818538edb86eaf6b2cde80f942e0171e5959be202d290`; paired identity mechanics only, no scores.

- [Replacement group candidate08](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-08.jsonl) — 20/24 complete, 125 units, SHA256 `73a32ca3fcbe408f421dd07552a64802e409447b3def7236f09a8a141d9d2cb1`; paired identity mechanics only, no scores.

- [Replacement group candidate09](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-09.jsonl) — 21/24 complete, 125 units, SHA256 `520ed9523b7b9026bb76c898a9c50696ec1099626ee7d1780befb1a0887ad42f`; paired identity mechanics only, no scores.

- [Replacement group candidate10](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-10.jsonl) — 22/24 complete, 125 units, SHA256 `7b9edf168dfe7ac16ad038fa9f4f9a08a17d532f8aa8584039fc9f4f025be0be`; paired identity mechanics only, no scores.

- [Replacement group candidate11](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-11.jsonl) — 23/24 complete, 125 units, SHA256 `20df57678f34e005dc94af929d7fd86dfd7ff2bff49f73f1982dbb3082fca915`; paired identity mechanics only, no scores.

- [Replacement group candidate12](../../research/v5/ocr_cord_confirmation/replacement/groups/candidate/group-12.jsonl) — 24/24 complete, 125 units, SHA256 `8c64e339dd104f816e5b4d4f81ac26172034fbc02e2bd5ff7a4ae6b0e9497612`; complete checkpoint set mechanically verified (3.000 units, 1.500 paired identities), no scores here. Final complete-only scorer/audit next.

- [FINAL R3 replacement confirmation report](../../research/v5/ocr_cord_confirmation/replacement/results/CONFIRMATION_FINAL_REPORT.md) · [aggregate](../../research/v5/ocr_cord_confirmation/replacement/results/confirmation-aggregate.json) · [24 verified groups prefix](../../research/v5/ocr_cord_confirmation/replacement/results/final-prefix.json) · [manifest](../../research/v5/ocr_cord_confirmation/replacement/results/MANIFEST.json). 300 sampled, 288 eligible, 1.440 outcomes/role; correct707→875 (+11,67 pp, stored paired95 CI [+8,26;+15,21]), wrong49 unchanged, precision94,70%; four numeric+engineering confirmation gates PASS, A6 audit201/201. Original R2 gate FAIL unchanged, baseline official244/475 retained; no deploy, no further inference, app-path cancelled. Exact files/SHAs in HANDOFF.
