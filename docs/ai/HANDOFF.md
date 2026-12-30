# Handoff AI Antive — checkpoint awal

Tanggal: 2026-12-30. Branch integrasi: `ml-v5`. Jangan merge/push main, force push, atau deploy tanpa persetujuan. V4 production tetap dipakai.

## Terverifikasi
- Main awal `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`; dua commit audit/FX yang sudah publik dari `codex/ml-v5-fx-demo` (`e8bfc3e89641d868c29c0ea4a05df37a4e334c15`, `7bd429e6edc85377b0d98f8ce960b955e1561fba`) dibawa ke branch integrasi. Perbandingan dengan merge base menunjukkan 7 file FX/evaluasi/handoff/tes berbeda; tidak bertumpang tindih dengan 3 commit main.
- Production pada 30 Des 2026: 3 contoh sintetis, masing-masing POST /api/parse dan /api/ai/intent-shap HTTP 200. V4 purchase 0.9632127522, expense 0.9590414281, clarify 0.9909893842; galat aditif SHAP maksimum 8.88e-16; draf tidak menulis transaksi. Ini smoke test, bukan evaluasi akurasi.
- Belum ada training atau model V5. Tidak ada korpus baru yang diciptakan. Korpus V4 dan arsip lama sedang dicari di M0; lihat `docs/ai-handoff.md` untuk artefak, hash dan batas reproduksi historis.
- Checkpoint ini tidak mengunggah laporan pengguna, struk asli, kredensial, data pribadi, atau set uji terkunci. File publik lama tidak berarti boleh disalin ke artefak baru. Penggantian dua contoh OCR dengan fiktif dilakukan oleh pemilik tugas.

## Lanjut
1. Buat `docs/ai/QUEUE.md`, `INDEX.md` dan protokol/dokumen M0–M1. Jalankan 6 slot, masing-masing branch `ml-v5-a1`–`ml-v5-a6`, merge hasil yang lolos ke `ml-v5` saja.
2. Baseline: `python -m unittest discover -s tests -v`, `node --test tests/test_impulse_reflection.cjs tests/test_receipt_ocr.cjs`. Evaluator historis: `python -m research.evaluate_parse_v4 --handoff <arsip-lokal> --output <hasil> --check`; arsip belum tersedia dalam repo.
3. Sebelum training, selesaikan Gerbang 1 (M0, M1, label guide, korpus grup tanpa duplikat, protokol dan hash, evaluator dari clone bersih). Set uji terkunci tetap di pemilik/Claude.
4. Push setiap tugas dan checkpoint maksimal 15 menit. Semua angka harus punya bukti; jangan mengaku hasil eksperimen yang belum dijalankan.

Antrean `docs/ai/QUEUE.md` dibuat, gelombang pertama siap. Agent memakai brief dokumen tugas, tidak memakai set terkunci dan tidak melakukan training sebelum G1.

## A4 M3.1 checkpoint — baseline before changes
- 162 new synthetic development slot cases at research/v5/slots/dev_slots.csv (not locked data). Frozen FX day 2026-12-20. Baseline actual HTTP: price 132/143, tenor 56/74; wrong price 2/162, wrong tenor 1/162. Field-only interest 62/62; no HTTP interest DTO.
- Reproduce: python -m research.v5.slots.generate; python -m research.v5.slots.evaluate --output /tmp/slots.json (from root). No training, model weights unchanged.
- Next: narrow FX dong correction, ambiguous foreign-price item recovery, explicit year/multiplier tenor and interjection regression.

A4 step 1: tests before fix 5 failures / 2 methods; after fix 2/2 + historical FX 4/4. HTTP price 138/143 after dong, wrong remains 2/162. Six rows recovered; no VND/ambiguous bare dong auto-conversion. See research/v5/slots/step_dong.json. Next unsafe FX item-only recovery.

A4 step 2: ambiguous FX item-only recovery; 7 additional item fields (HTTP 151/156), all price/intent holds retained. USD with stale reference still no estimate. New FX tests 4/4, old bilingual 6/6. Step delta research/v5/slots/step_fx_item.json. Next tenor.

A4 step 3: explicit year tenor and repeated payments; before 7 failing subcases, after 2/2 methods and historical AI review 8/8. HTTP tenor 74/74 (baseline 56/74), zero wrong tenor, price 139/143. Raw 74/74 explicit tenors but one unbounded 72-month value remains (HTTP bounds). See step_tenor.json. Next item cleanup.

A4 step 4: item-only social/financing prefixes; 5 failing subcases before, 2/2 methods after. Final HTTP item 154/156, price 139/143 (97.20%, wrong 2/162), tenor 74/74 (100%, wrong 0/162). Full 105 Python tests (104 passed + 1 existing optional XGBoost demo skip); 22/22 Node. See research/v5/slots/README.md for exact commands, provenance and limits; final.json per-row evidence, step_item.json delta. No training, no locked data. Raw slots not release-safe on their own; preserve end-to-end guard, A6 independent rerun required.

A4 historical diagnostic after G1: protocol in research/v5/audit/historical_fit/PROTOCOL.md before fit. Separate /tmp output. No production model overwrite. Next run exact archive and T3/T4 against exposed public 750; store hashes and metrics, not a new candidate.

A4 archived V4 exact script replay completed exit0, fit+dev+grid+predictions byte identical, 466/466 runtime parity. Model hash differs due numerical last bits; coefficient max 1.2734e-13, probability max 1.1746e-13, all metrics/config identical. See research/v5/audit/historical_fit/original_fit_reproduction.json. Diagnostics script fixed before T3/T4 fit, next run.

A4 historical T3/T4 DONE, evidence under research/v5/audit/historical_fit. Raw old500/150: char+word .548856, all5 .919363, handcrafted .912665. Old750 char+word row random OOF .992008 (727/750 scenario overlaps), recorded-group OOF .901358 (0 scenario overlap). Every fold and prediction preserved. Reproducer README. Historical regression only; reviewer exact config unknown. Next independent candidate slice audit once candidate available; no main changes.

A4 stage/slice audit utility ready: exact frozen corpus/plan, verified fold hashes, independent A1/A3 parity, descriptive correct↔wrong transitions, explicit error review sample and SHAP quality flags. Five structural tests pass and deterministic partial smoke in research/v5/audit/slice_analysis. L2 all five folds, other systems partial; no final model selection. Next five drop_* ablations assigned by A2, per fold checkpoint.

A4 drop_* fit start authorized G1. Worktree source f65166f828f1943bec06982f5bdf4aab88c04f0d; plan-only confirmed 1500/300 families, five folds 300 eval each; base SHA5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f. Execute A2 ablation runner with exact Gate1/corpus/protocol signatures, one CPU thread. Exclusive five systems: drop_character, drop_word, drop_sequence, drop_context, drop_event, each outer1–5. Pack/verify one portable checkpoint per fold and append manifest status; no locked data, no main. Reuse verified fold if interrupted.

A4 verified drop_character-outer_1 ZIP d6a06644608ad60eb5d981f7726ac1cee7a97eb8ec2965f262b6c83e3c153432 size 331725; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_word-outer_1 ZIP 270212bf540bf35f94eefced130803820b0cb40a61a0c6a852659859aee2f47a size 731115; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_sequence-outer_1 ZIP bc9a6e18f77700faad2140042dc4b338fa92f7e48b771e11cf301fdc5e731fd8 size 881726; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_context-outer_1 ZIP f8d7ed7b91f676ddb061a3e1fdb4a1c23b01ec73b97cae5f64ae7d7956125725 size 920513; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_event-outer_1 ZIP 7f5006e3fed821578b4d020915ff714a949af1072da299549e22808b955ca5dd size 909310; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_character-outer_2 ZIP 0d99b798d3271e64be61503afa4f26f92bb53b18e0e999f3f56b526b367d35d1 size 330739; six members hash-checked. Resume next missing fold.

A4 verified drop_word-outer_2 ZIP d2b6832121435b9d1d0e6703f0d1402f1f22665efc7615cc299fc3022d89cb8c size 730859; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_sequence-outer_2 ZIP 6e4215f7f97b021b3d3c2d9b6d6e03aa40023b0795e2e910919e0fdb061d031d size 878504; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_context-outer_2 ZIP 0651734c942f64557e5765297fc9a86d5cc0ddccc5524de2156f42f9b176cbf8 size 917533; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_event-outer_2 ZIP d0edf6eefc6b552813e98cf67d6b68044a1220be9736109a59a01f7f5bde1e80 size 905465; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_character-outer_3 ZIP 96aa5f6bcfbe8f12c25cbef2bc0d37e1e9e3cb0df54a604f4a8bcc7be708316e size 328695; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_word-outer_3 ZIP d63301dde023a43cd28a001de718ade93e9e7bcedcca61f480995c85bbd999e2 size 731420; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_sequence-outer_3 ZIP 447311ccfd3e68cc9879e065aaccb998139a96b1173d2adc8f321b75cb6339e1 size 880620; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_context-outer_3 ZIP d19eb59e3a3764849b5c424dbe480a9f42a30c8d237368a8539e8b7de4f3b04b size 918851; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_event-outer_3 ZIP ecb3a6d7f11d3aa7186ca30afccbedc650a2db0ad1a41bb20bc2226c8ff8d87c size 907183; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_character-outer_4 ZIP ee0aa54f8a15d294a6aa0d9f842137608e2a57308b67cc543f942a5edea624fa size 330051; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_word-outer_4 ZIP 8bad25fa07624b7ab6610de5ea1ec23a2e0ec83b18535358ddc35e1ba72af45e size 727743; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_sequence-outer_4 ZIP d49a4d4ae0a5178db304267f96d8e37c1712ddbc1ea71e909165d2cfee819582 size 874924; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_context-outer_4 ZIP 98a69593bed0684848e3cb21d2057aef4477a9139493c913244a4c92860cd2e3 size 914438; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_event-outer_4 ZIP cf1244d6132e143f48b4b11b6d1898a09a9d921b3d02cb6fca349eb3c3e42590 size 902507; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_character-outer_5 ZIP 59bac16ee4299d55000cdc496532cfe34009c8c50646abdbe084d78159bda720 size 328826; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_word-outer_5 ZIP 01ede548f6a5b58eb875c44cd24d8ecb00a3ede13f212fd03febdf11fceb521c size 727761; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_sequence-outer_5 ZIP fc99466e0f6a1e9551f919d736bcf176f828045513f245156c9c305d3eb84928 size 874102; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_context-outer_5 ZIP e919bc7ceb422c5859b453bd0aaedaa9439ba2d771a380abd1cdff6f7edc5dc3 size 914415; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 verified drop_event-outer_5 ZIP 7e24ef5d071b42852a28472f4fb3b51f5167295b716d951a50423ac443a8fb02 size 902499; six members hash-checked. Resume with A2 pack/restore and work next missing fold. No locked data; source f65166f, G1 frozen.

A4 final L1 1500 OOF error analysis completed; 283 errors, 50 manually read with exact public synthetic ID/text and stage/rule notes, no label changes. B1→L1: 90 recovered,24 regressed, FE1→0, 0/1500 SHAP mismatch. Artifacts in research/v5/audit/slice_analysis/ERROR_ANALYSIS.md, manual_review_L1_50.csv, L1_errors.json, summary_selected_L1.json. Full 25 drop_* fold checkpoints previously committed. Await final refit/independent tests; no locked data.

A4 independently replayed final L1 four false-expense failures; actual HTTP 4/4, every guard passes, expense probability 0.8996–0.9778, no transaction writes. Direction/own-account movement gaps documented in research/v5/audit/slice_analysis/FINAL_L1_SAFETY_FAILURE.md, including source hashes and reproducibility. No patch or label change; L1 safety FAIL; D06 single L2 fallback only. Resume from document and exact pinned A5 regression/runtime artifacts; no locked data. 

A4 public-data audit of clean ml-v5 0712b39 vs unchanged main65cabdb PASS: 579 paths; max changed2.845499MB; 117 ZIP/631 manifest-verified members,125250 repeated synthetic ID joins,3 GZ; 13870 text fields no PII pattern, zero recognized credential patterns, two OCR demo JPGs byte-exact synthetic regeneration. G1 corpus/protocol and first plan hashes unchanged. Report research/v5/audit/slice_analysis/PUBLIC_REPO_QA.md. Resume incremental L2 artifact-only audit after fallback fit; no locked data.
A4 L2 final independent actual HTTP replay confirms same failure mechanisms as L1 (3 FE cases across 2 families; student row only suppressed by existing threshold); no qualified release. Incremental public QA pin 2836820 vs 0712b39 PASS: 47 paths, max207678 bytes, one 7-member verified ZIP with 3150 repeated synthetic ID joins, one GZ 1772 paired open regression records matched known sources, 450 contrast text fields screened and no credential/PII pattern hits, G1 hashes/main unchanged. Evidence research/v5/audit/slice_analysis/FINAL_L2_SAFETY_AND_PUBLIC_QA.md. No patch/selection/locked access; stop per D06. Additional later artifacts need incremental audit only.


### A4 checkpoint 30 Dec 2026 — V4 fixes / E2 source
V4-fixes PR #8 open/unmerged, final head c359c31559994da42b400b2b0e9afc6de024addc. Four open sets pass 886 HTTP & 13 better/0 worse, SHAP886, Python109+1 skip, Node22; Vercel automated final check rate limited, no retry. E2 source runtime 54e859d00b50c17bf3c1fb4080e44d210374e05e, branch-local auto deployment disabled, feature-only contract 14 new cues, exact legacy gate/event. Mirror proof under research/v4c/e2/, A1/A5 use pinned runtime, candidate loader required; no fit, no human_val. Source-only test harness parity 113+1 skip, Node22. Frozen V5 & main untouched.


### A4 30 Dec 2026 — isolated post-experiment parser patch
Owner-requested saldo/price separation, list item before time, benefactive recipient handling: patch/test/results in research/v4c/parser_fixes/. Exact base c359c315, patch SHA 6df9452a91065f38491fd6399c624be5ad8ef5034ee438ff1cf219a5af796e66. 6 targeted tests, full Python115+1 skip, Node22, four open sets886 paired no label/price/FE regressions, seven item changes audited improvements. Frozen source pins, PR #8, E0–E3, E2 runtime, main unchanged. No human_val, fit, or deployment. Review separately after experiments; do not apply to evaluation.
