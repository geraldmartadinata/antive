# Handoff AI Antive — M5 selesai, V5 tidak dirilis

Tanggal: 2026-12-30. Branch penelitian: `ml-v5`. **V4 tetap production**. Jangan merge/push main, force push, deploy, mengubah model/threshold/guard frozen, atau mengulang evaluasi locked.

## Status terakhir

- M0–M4, M5.1 selesai. Gerbang 1: `710dc60a674f278e93ad538f01f9c7760bdea774`. Korpus 1.650 sintetis (1.500 train/150 dev; family-grouped), semua fold/checkpoint dan bukti audit ada di `research/v5/`. Audit 43/43 replay; 156 Python lulus, 1 skip bawaan; Node 22/22; synthetic OCR 280/280. Refit lengkap tidak diulang; replay arsip lengkap.
- M5.2 diterima sebagai **hasil penelitian negatif** (bukan kelayakan release). Claude/pemilik melaporkan 120 kalimat uji yang ditulis manusia, 40 per label, dan input SHA-256 `e98de26214a1817079e6f065422c08365cf5f0fd8843505600493b136381e461`. Audit agregat 425/425 aritmetika cocok, tetapi input privat/CI bootstrap individu tidak diakses. V4 F1 .681833 (82/120), V5 L2 .625542 (77/120); FE V4 3/80, V5 2/80; recall expense 45%→30%; selisih F1 -.056291 CI95 [-.123667,.007103] dilaporkan Claude. Empat syarat locked gagal. L1/L2 sudah gagal open regression sebelum locked.
- Freeze penelitian **`a8e31058d46e6037a48500130e80051fa8a37393`**, manifest SHA256 `3a6e79dc509e69aa064e80521e93a944cc32b80d1e63fba0745c4f0e810360e7`. Model L2 252.555 byte, p95 predictor locked 4.303688ms pada CPU evaluator Claude, SHAP 120/120. Ini bukan bukti perbaikan akurasi atau latensi produksi. Seluruh 64 pin tetap identik.
- Main baseline `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`. Tidak ada promosi model V5; **set terkunci sudah dikonsumsi dan tidak boleh menjadi holdout lagi**.
- Histori lengkap dipindahkan ke [WORKLOG.md](WORKLOG.md) tanpa membuang log. Ringkasan dan tautan: [INDEX.md](INDEX.md), [RESULTS.md](RESULTS.md), [QUEUE.md](QUEUE.md), [MODEL_CARD_V5.md](MODEL_CARD_V5.md), [LOCKED_AGGREGATE_REVIEW.md](../../research/v5/audit/LOCKED_AGGREGATE_REVIEW.md). Agregat pemilik/Claude di `research/v5/results/locked/hasil-uji-terkunci-agregat.json`.

## Cara melanjutkan

1. Verifikasi bukti arsip (tanpa fit/holdout): `python -B -m research.v5.audit.reproduce --output /tmp/antive-evidence-replay`.
2. Tes aplikasi: `python -m unittest discover -s tests -v` dan `node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs`.
3. V4-fixes (pemilik sudah menyetujui): branch terpisah dari main dengan perubahan aplikasi yang diseleksi, model/ambang V4 identik, uji empat set regresi terbuka, PR tanpa merge. Hasil tambahan 85/120 dari laporan Claude hanya eksploratif; jangan gunakan ulang locked set.
4. V6 (jika pemilik menyetujui): proposal saja, tidak melatih. Butuh data bahasa manusia dan holdout baru yang dibuat orang lain. Keputusan desain/training selanjutnya melewati persetujuan terpisah.
5. Commit/push per tugas, maksimal 15 menit selama aktif; checkpoint per fold panjang. Catat bukti, SHA, kekurangan, dan perintah resume di HANDOFF; pindahkan histori ke WORKLOG. Tidak memublikasikan data pribadi, raw locked, struk asli, maupun kredensial.

**Tindak lanjut disetujui pemilik (20:24 WIB):** PR `v4-fixes` dari main (tanpa merge), V4c E0–E3 dengan protokol pra-pelatihan. A2 data/protokol, A4 PR, A5 evaluator; A1 runner, A3 threshold, A6 independent QA. Jangan gunakan hasil resmi V5 sebagai holdout kembali. Lihat QUEUE dan D08; tunggu protokol dipin sebelum train.

Instruksi bahasa laporan: gunakan istilah “120 kalimat uji yang ditulis manusia”; asal-usul metode sekali di DATA_CARD dan metode, pengujian dengan penulis di luar tim dicatat di LIMITATIONS. Jangan klaim banyak pengguna atau kelompok usia. Queue V4c tercatat; PR checkpoint 76a2bdb, regresi sedang berjalan.

A6 checkpoint 162d270: audit script + pretrain checklist; self-test PASS. A2 draft/data still pending; no training allowed.

A3 checkpoint d09cbe1: E3 thresholds source, 14/14 synthetic tests, primary references; no data or model fitting. Actual threshold selection awaits verified new-family OOF and protocol.

A5 checkpoint b6b6f41: locked evaluator and runtime; 6 synthetic HTTP cases, 4/4 SHAP per system. No human_val accessed, dev suite/OOF replay pending.

A1 checkpoint da883bb: original legacy fit fixed each fold; new family folds isolated. Four static tests PASS, no fitting until G-C0.

A6 independent audit d03f989: exact source/split hashes, 9/9 historical comparisons, 0 matches/PII patterns; no raw val output. E1 requires corpus/family/fold QA; final protocol amendment exact PR pinned pending merge. CSV integration is blocked by disclosure confirmation; owner picker sent. No fit.

A2 final V4C_PROTOCOL.md revision 3496efd, hash 42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12, exact v4-fixes PR c359c315. This checkpoint includes protocol and aggregate metadata only, not raw CSV blobs or agent parent. Await owner explicit public CSV confirmation before raw integration. No fit or val eval yet.

A5 f40791d: final evaluator, six unit tests, three-system synthetic smoke and OOF parity pass. A1/A5 E0 privately running after user requested A–C report delivered. Exact protocol 42975a13 and PR c359c315. No raw publication until explicit owner confirmation.

A4 E2 feature checkpoint 510076e; exact source-only runtime 54e859d, 14 contextual cues only fifth feature block, legacy event/gate byte-identical, 28 synthetic contrast examples no human_dev verbatim. No fit or human_val, branch auto-deploy disabled. Candidate loader must validate new signals pin; no loosened production model guard.

A1 E0 no-fit reproduction pass (2c6a539), clean exact protocol and PR, 4/4 tests, manifest exact model/background and thresholds. A5 human_val eval pending, no fit or raw publication.

A5 E0 one-shot done 1a1fff4: human_val n60, 44 correct, F1 .723563, expense recall 9/18=.50, FE2/42, SHAP60/60 exact, p95 predictor 56.12ms shared-host. Four open sets FE0, 886/886 SHAP. No raw/per-row in repo; one-run receipt preserved. E1 still corpus and QA/permission pending; do not rerun E0 val.

A2 synthetic-only corpus fdb4c6b, 647 AI rows/239 families, 216P216E215C, sha e3175394; zero verbatim human sentences or original substring>=12, zero PII pattern hits; A6 independent count/legacy/lineage audit PASS. No source or split CSV nor A2 branch parent merged. A1 prefit plan pending; no fit until A6 verifies exact fold isolation.

A6 d4035e3: final protocol 2 exact edits; PR c359c315 clean suite 109 pass+1 skip, Node22, independent 1,772 paired HTTP requests exact aggregates; corpus16/16 independent mechanical checks, 7.56M historical comparisons, val exclusion A2 aggregate. A1 private plan 4764a69 (707 new, 240 families) awaits fold audit. No raw CSVs. E1 private fit only after QA.

A1 prefit aggregate cf0e263: 4,796 fit rows; legacy 4,089 fixed, 707 new/240 families across holds 140/141/143/140/143; plan SHA 4764a69, selection SHA e6d4bbb. A6 independent fold QA underway. No fit, no row IDs or human CSV.


A6 private E1 plan QA PASS19/19: independent SGKF seed1216 byte-identical full plan4764a69, selection e6d4bbb and fit SHA95d8727, 4796 total,707 new/240 families, held140/141/143/140/143, all labels/families intact,4089 legacy fold0, no val/combined file in trainer checkout. Runtime/recipe/protocol/source pins verified. Evidence research/v4c/audit/OOF_PLAN_REVIEW.{json,md}, audit_oof_plan.py (aggregate-only). Await coordinator fit authorization and A5 HTTP checks. No raw plan/data pushed.


A6 E0 aggregate audit PASS323/323, 4 exact hash pins incl aggregate and receipt; four open PR matrices exact, human_val44/60 F1 .723563 FE2/42 expense9/18 (development). Annotated slots only, SHAP946/946. E0 p95 val56.117ms baseline not candidate gate; candidate still <50ms each set. Clean detached integration ad5d1f5=ls-remote at verification, protocol/E0 hash exact, no raw CSV tree at that commit, main unchanged. Integration later advanced; own safe audit tree used, no human source carried. Evidence research/v4c/audit/E0_REVIEW.{json,md}. No human_val re-eval/cache access; candidate requires A5 paired + acceptance, A6 audit. Await E1 fold evidence.


A6 E1 portable artifact audit PASS126/126, 214175 vocab keys+metadata zero recognized sensitive patterns, six model/bg/manifest hashes and shapes exact, 6/6 reconstructed fit SHA and label counts, 18 synthetic manual formula/runtime score checks max2.22e-16. Final model330ec584/bg9bdaf0f7/manifestd653c5c7, 4597197B. No val/predictions read. Only approved model/bg/manifest members may be pushed; omit fold predictions, preserve their hash refs with explicit exclusion. Evidence research/v4c/audit/E1_PORTABLE_REVIEW.{json,md}, audit_portable.py. Await A5 E1 HTTP aggregate and E2 preparation; no candidate decision.


A6 E1 aggregate arithmetic 604/604 PASS but release gates FAIL (human44/60 F1.724691, FE3/42 vs E0 2, expense9/18 unchanged, new_dev FE1/100 vs0). OOF223/223 PASS grouped folds 707/240 F1.817259→.840215, FE6/473 unchanged, expense +.427pp, SHAP696/696 scored. Exact A5 bundle verify SHA dd5ff5a5, 6 refs,78/78 changed path hashes match A1 fit model/bg/manifests; no raw val/cache. E2 source/plan prefit PASS: 54e859d child c359c315, signals e20224, event/gate unchanged, 14 cues, 4/4 matching-source tests, plan+selection+fit identical E1, manifest acc83fae. Evidence research/v4c/audit/E1_DERIVED_METRICS_REVIEW.{json,md}, E2_PREFIT_REVIEW.{json,md}. Await E2 artifacts/OOF/development aggregate, no candidate acceptance until all gates. No per-row data. E1_PORTABLE_REVIEW already commit037e835e.


A6 E2 checkpoint: artifact privacy126/126 PASS (215971 vocab,zero recognized PII),6/6 canonical fit SHA lineage,18 synthetic math parity max2.22e-16, final4,644,412B. E2 dev604/604 and OOF218/218 aggregate checks pass but E2 release FAIL (human44/60 F1 .724691 FE3/42 vs E0 2, expense9/18 unchanged). All old FE zero; OOF707/240 F1 .840006 FE6/473 expense174/234, E1 175 so predeclared E3 parent E1. Evidence research/v4c/audit/E2_PORTABLE_REVIEW.{json,md}, E2_DERIVED_METRICS_REVIEW.{json,md}. No val/cache/row prediction access; await E3 grid/direct HTTP parity, final once-only A5 assessment; no fifth experiment.


A6 E3 final audit: grid441/441 stats/rank exact, feasible441, selected E1 .60/.50, OOF FE6/473 F1 .849017; direct parity receipts707/707 matched. Strict model+bg structural/byte inverse/ZIP privacy14/14 PASS, fit reused, 36870 vocab unchanged. E3 dev604/604 aggregate checks PASS but numeric release FAIL human46/60 F1 .754656 (delta+.031093 CI includes0), FE3/42 vs2, expense9/18 unchanged, new150 FE1>0. All E1/E2/E3 rejected; STOP, no V4c release freeze, no Claude final locked, no fifth experiment. Evidence research/v4c/audit/E3_FINAL_REVIEW.{json,md}, audit_e3_grid.py. Await restore-only safe archive audit and final documentation integration; never rerun val.


A6 final public evidence restore PASS: detached sparse A1 d6794e56 (12 ZIP/36 members E1/E2), A3 f697e172 (E3 ZIP/3 members+grid), A5 7ae5ba5b (8 aggregate hashes exact). All 20 matrices E0–E3 reaggregated, all candidate gates rejected; direct parity707. Clean checkout no raw human/per-row, exact CRC/hash/member restore. Evidence research/v4c/audit/FINAL_RESTORE_REVIEW.{json,md}; no refit/re-eval. STOP: no V4c candidate freeze, no new Claude lock, no fifth experiment. Wait owner if initiating new study. Main decisions controlled by owner.
