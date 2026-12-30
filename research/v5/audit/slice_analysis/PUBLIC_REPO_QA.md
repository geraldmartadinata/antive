# Pre-G2 public-repository audit (A4)

**PASS for checked public-data and file integrity constraints.** Pinned integrated commit `0712b39c5dfe8e4b4104c742d861620eca3209aa` (clean detached checkout), compared with unchanged public main `65cabdb553c9c162741453dcf3ae2f29c1e6fa25`. Both refs independently checked by `git ls-remote origin refs/heads/main refs/heads/ml-v5`; no main changes. This is not an ML release approval, not access to the locked test, and not a history rewrite or a universal proof that secrets are absent.

## Changed-file inventory

- `git diff --name-status 65cabdb HEAD` = 568 added, 11 modified, no deletion/rename; 579 paths. All new/changed files <50,000,000 bytes. Largest changed file 2,845,499 bytes, `research/v5/results/final/candidate/model_v5.json`. No added PDF/DOC/DOCX/XLSX/PPT/PPTX, raw images, databases, .env, or certificate/key files. Filename `evaluate_locked.py` is the evaluator source only, not contents of the locked set.
- Newly added binary files are exactly 117 ZIP + 3 GZ. No other binary assets added. Two existing demo JPEG paths were modified, but both byte-for-byte independently regenerated using `research/v5/ocr/generate.py`: `sampel-1.jpg` 61,472 bytes SHA256 `860cdb49c27742efef48a4ba83dc614f357661f3ec539082be10d0d4b65ef3bd`; `sampel-2.jpg` 62,259 bytes SHA256 `a9035e2e52fc68aec7e7c49f4edeeca43468becbdf42046f4241611df0786e5c`; 800×560 each. Generator explicitly renders “ANTIVE · CONTOH FIKTIF”, “BUKAN BUKTI PEMBAYARAN”, fictional product/price and synthetic case identifier. No pre-existing receipt images opened or copied. Previous public history (including inherited assets) is outside this snapshot audit; no claim that earlier history was sanitized.

## Archives

| Path | Count | Contents |
|---|---:|---|
| research/v5/results/ablation/checkpoints | 75 + 1 | L2, L3, LC10, LC25, LC50, five only and five drop systems × five folds; plans.zip |
| research/v5/results/calibration/checkpoints | 20 | B2, L1, L2, L3 × five calibrated fold reports |
| research/v5/results/oof/checkpoints | 20 | B0, B1, B2, L1 × five raw outer folds |
| research/v5/results/final_raw/L1 | 1 | assembled_raw.zip final development candidate |
| total | **117** | **631 members** |

Every archive has matching sibling manifest archive size/SHA256, matching distinct member set, member byte count/SHA256, successful ZIP CRC; every member is a regular unencrypted relative JSON/JSONL/CSV file <50MB, without traversal, backslash, symlink, nested archive or arbitrary image. Independent strict allowlist check 117/117: per-fold model/background/complete/grid/inner_oof/outer_eval paths exactly match system/fold; B0/B1 omit model/background/inner; calibration exact export/report/reliability/risk-coverage paths; plans four fixed files; assembled final seven fixed files. 125,250 repeated fold prediction records were matched back to frozen synthetic corpus by id, family, gold and expected train/dev split; no raw text, email, phone, name, receipt, NIM or user_id columns in those prediction records. Counts are repeated evaluation records, not unique people.

Three GZ inspected: HTTP_PRIMARY_ALL_REVIEW.json.gz (228,045 decompressed bytes, fold QA), shap/final_l1/open_regression.json.gz (1,295,612 bytes, known open-set paired IDs), regret/sessions.csv.gz (3,463,886 bytes, 28,800 simulated rows, eight fictional contexts × three synthetic response models × four strategies × 300 draws as documented in regret/PROTOCOL.md). Synthetic fixtures/history provenance documented in DATA_CARD/RECOVERY; no original handoff ZIP or private report published. The historical dataset authoring provenance is explicitly limited: fictional per existing documentation, not a new independent author attestation.

## Frozen G1 and screening

- G1 commit `710dc60a674f278e93ad538f01f9c7760bdea774`: corpus and EVAL_PROTOCOL both exact hash vs pinned G1, corpus 1,650 unique synthetic_ai rows. Corpus SHA256 `dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878`; protocol `49bc19df663d31f14738c924ff1f8a68e33d4f8742e1a3c245e8d828409c9aa5`. Common fold plan generated after G1, SHA256 `5357b97d6dbfa350b9b0181e335b1cbd24894126ebaa8c6aa5e78f36d958294f` matches first committed plan at 76c71c7. Read exact G1 blob bytes using git show, not self-reported hashes.
- Scanned 13,870 text-bearing fields in changed CSV/TSV/PSV/JSONL (including historical synthetic text, slot/contrast pairs, manual annotations) for email, Indonesian mobile and marked NIM/NISN formats: zero matches. Scanned all changed plaintext (including archive members and decompressed GZ) for recognizable private key, GitHub, OpenAI-style, AWS, Slack, Google API key and JWT patterns: zero matches. Pattern screening is not a substitute for personal-data provenance or an exhaustive secret detector. No source values printed. No actual private data, raw receipts or locked owner test accessed.
- Commands exit 0: `git status --porcelain`, `git diff --name-status 65cabdb HEAD`, `git ls-remote origin refs/heads/main refs/heads/ml-v5`, Python 3.12 stdlib path/stat/hashlib/zipfile/gzip/csv/json/re screening and independent path allowlist check. Reproduction: enumerate changed paths above, compare sizes, for each ZIP compare manifest archive/hash/size and each regular member; require fold paths exact to system/fold and verify JSONL/calibration prediction identity against corpus. For OCR import `cases,bytes_for` and compare actual demo JPEG bytes to `bytes_for(list(cases())[6 or 37],0,fmt="JPEG",demo=True)`. No network except authorized Git fetch/ls-remote; no application change.
- Report covers only pinned integration snapshot; repeat incremental check after L2 fallback artifacts added. Neither privacy scan nor successful OCR fixture generation changes G2 or deployment gates.
