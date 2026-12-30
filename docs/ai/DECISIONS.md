# Keputusan teknis V5 (koordinator)

| ID | Status | Pilihan dan alasan | Alternatif ditolak / batas | Sumber |
|---|---|---|---|---|
| D01 | TERVERIFIKASI | V4 tetap production; kandidat baru branch ml-v5 saja; checkpoint 15 menit, semua klaim dapat dilacak. | Main merge/deployment tanpa persetujuan; ad hoc retraining. | Smoke HTTP 30 Des; initial commit 15dd1bea; HANDOFF. |
| D02 | TERVERIFIKASI | Freeze V4 artifact, cari korpus historis exact hash; tidak menyusun ulang lalu menamai V4. | Menganggap data hilang sebelum pencarian Library; memakai set lama sebagai final holdout. | docs/ai-handoff.md, hasil A1 akan disimpan. |
| D03 | RENCANA TERKUNCI SEBELUM FIT | Nested StratifiedGroupKFold; family sama tidak menyeberang train/test; model linear vs rules dan SVM dengan budget konsisten. | Random split yang menghafal templat; deep model tidak wajib. | [Scikit-learn grouped split](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html), EVAL_PROTOCOL.md (A3). |
| D04 | RENCANA | Apabila candidate logistic linear disahkan, SHAP eksak pada logit/margin; decision trace terpisah dari raw margin. | Menafsirkan SHAP sebagai kausalitas perilaku. | [Lundberg & Lee, 2017](https://papers.nips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767f-Abstract.html); kode antive/ai/explain. |
| D05 | RENCANA | Studi perilaku observasional prospektif dan RCT terpisah; tidak ada fit impulsivity baru di M0–M5. | Label DTI, Regret Lab, dataset survei agregat per orang sebagai outcome transaksi. | [Verplanken & Herabadi](https://doi.org/10.1002/per.423), [Moser et al.](https://yardi.people.si.umich.edu/pubs/Schoenebeck_ImpulseBuying19.pdf), [Riley](https://www.bmj.com/content/368/bmj.m441.full), IMPULSIVITY_STUDY_PROTOCOL.md. |
