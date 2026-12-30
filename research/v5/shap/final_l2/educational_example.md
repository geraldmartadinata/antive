# Contoh jejak inferensi L2 (fiktif, bukan bukti akurasi)

Masukan: **Mau beli sepatu flash sale Rp275 ribu, bayar tunai**.
Dijalankan melalui HTTP aktual `POST /api/parse` di ASGI lokal dengan
kandidat riset L2 C=.5 yang sudah ditolak untuk rilis. Hash model,
background, runtime, manifest sementara, dan semua angka presisi penuh
tercatat di [educational_example.json](educational_example.json).

| Blok | Fitur aktif (nonzero TF-IDF) | Contoh kunci |
|---|---:|---|
| Character | 0 | blok ditiadakan L2 |
| Word | 0 | blok ditiadakan L2 |
| Ordered cue | 7 | t:plan, t:buy, t:pay, t:plan\|buy, t:buy\|pay |
| Context | 10 | flag:money, flag:plan, flag:action, flag:paid, and:action+money |
| Event | 55 | event:action, event:actualpay, event:intended, event:money, event:out |

72 koordinat aktif dari 2.060 koordinat fitur model. Logit terkalibrasi
(sudah mencakup penskalaan temperatur .8096070778971628) dan softmax:

| Kelas | Logit | Skor softmax |
|---|---:|---:|
| clarify | -1.675948 | .0129285 |
| expense | -0.956140 | .0265557 |
| purchase | +2.632088 | .9605158 |

Purchase skor .960516 ≥ ambang .60. Raw → threshold → V4 guard → U1 →
U2 → U3 → extractor → draft → HTTP seluruhnya purchase; setiap guard
pass, draft reason rencana_eksplisit. Satu pemanggilan predictor dan
satu extractor. Aturan mengisi harga Rp275.000, item Sepatu flash sale,
pembayaran cash, pressure true. Masih memerlukan konfirmasi dan
`transaction_written=false` (tidak mencatat transaksi).

SHAP membandingkan **purchase minus expense**, kedua kelas teratas.
Ekspektasi logit margin dari background 1.500 baris train adalah
0.3163993269; kontribusi situation +1.7337317202, sequence +1.5380964777,
lexical 0. Jumlah = margin 3.5882275248, sama dengan
2.6320879222 − (−0.9561396026); error additif 0.0. Ini satuan logit,
bukan persen, risiko impulsif atau probabilitas menyesal.

Reproduksi: gunakan hash model/bg persis pada JSON, manifest sementara
yang mengikat hash runtime `research/v5/src/runtime.py`, enter
`evaluation_context(manifest,root=...)`, POST fixture, lalu
`antive.ai.explain.antive_shap.vector(text)` dan
`class_explanations(text)` dalam konteks yang sama. Contoh hanya untuk
pendidikan; tidak mengubah kegagalan release safety L2, tidak mencakup
data locked atau transaksi nyata.
