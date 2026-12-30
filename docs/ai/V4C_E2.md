# E2: fitur bahasa sehari-hari, bukan aturan tambahan

Basis aplikasi `c359c31559994da42b400b2b0e9afc6de024addc` (V4-fixes PR #8). E2 menambah 14 cue kontekstual dalam blok TF-IDF kelima; fungsi `normalized()`, `event()`, `gate()` dan empat blok pertama identik dengan V4. `features()` menambahkan cue baru dan interaksi sepasang seperti resep V4. Tidak ada kata kunci yang langsung menentukan label, tidak mengubah penanganan transaksi masuk/transfer sendiri, threshold, parser, atau SHAP asli. Bobot V4 lama tidak memuat nama cue baru; 28 contoh kontras membuktikan skor V4 lama tetap sama hingga toleransi 1e-13. E2 akan belajar bobot baru dari E1 data, bukan memodifikasi bobot V4.

Perancangan hanya dari 60 data `human_dev` dan kelemahan agregat V5. Tidak membaca human_val, tidak melatih/menilai eksperimen di lane ini. Riset primer: [Wei & Zou 2019 EDA](https://aclanthology.org/D19-1670/) mendukung perturbasi yang menjaga label sebagai praktik yang dapat diuji, bukan bukti transfer ke Indonesia; [Elkan 2001](https://ijcai.org/proceedings/2001/133) memotivasi menilai biaya kesalahan (threshold dipilih oleh E3 terpisah, bukan E2). Pola bersifat umum; kontra-contoh buatan independen tersimpan di `tests/test_v4c_e2_signals.py`.

| Cue | Lingkup umum dan batas (kontra) |
|---|---|
| colloquial_money_word | Sebutan uang informal, bukan hitungan barang; bukan konversi nilai. |
| colloquial_spelling_spend | Ejaan singkat aktivitas + nominal; "pilih" saja bukan bentuk ejaan. |
| colloquial_service_past | Layanan/konsumsi dan waktu lampau dengan nominal; waktu depan tidak sama. |
| colloquial_cost_past | Habis/kena/keluar yang berhubungan dengan pembelian atau layanan; bukan isi saldo, refund, atau rencana. |
| colloquial_beneficiary_out | Aktivitas selesai untuk pihak lain; dibayari pihak lain berbeda. |
| colloquial_other_payer | Indikator pihak lain yang membayar/aktif atau pasif; pelaku sendiri membayar orang lain tidak sama. |
| colloquial_implicit_interest | Ketertarikan/penilaian harga dengan nominal; tanya harga/info, menyesal, dan peristiwa selesai dibedakan. |
| colloquial_saved_item | Wishlist/keranjang belum dibayar; sudah bayar atau batal dibedakan. |
| colloquial_experience | Reaksi pengalaman/kualitas dan nominal; informasi yang dikutip, masa depan, atau peristiwa pihak lain dibedakan. |
| colloquial_own_money_move | Isi saldo dan pindah dana sendiri; isi bensin atau biaya admin aktual dipisah. |
| colloquial_money_in | Gaji/penerimaan/refund; pembayaran yang keluar dibedakan. |
| colloquial_unpaid_or_processing | Pembayaran sedang berjalan/belum selesai/tagihan masa depan; sudah lunas dibedakan. |
| colloquial_mixed_english | Kata transaksi Inggris dengan konteks percakapan Indonesia; Inggris murni bukan ini. |
| colloquial_metaphoric_payoff | Ungkapan terbayar untuk usaha/latihan tanpa nominal; tagihan lunas tidak sama. |

Keempat tes kontrak lulus: setiap cue mempunyai positif+kontra, empat blok lama dan semua key lama identik, bobot V4 lama tidak terpengaruh, draf tidak menulis transaksi. Tidak membuat label dari satu cue; potensi kelemahan cue (pembayaran tersirat/tumpang tindih, negasi, makna uang slang) dinilai hanya melalui eksperimen official A5. Jangan mengubah pola berdasarkan hasil human_val. Checkpoint penelitian bukan release. Konfigurasi Vercel hanya pada branch runtime ini menonaktifkan deploy otomatis untuk `v4c-e2-runtime` sesuai [Git Configuration](https://vercel.com/docs/project-configuration/git-configuration#gitdeploymentenabled); production config tidak disentuh.

**Pemisahan model runtime:** V4 asli mengunci hash `signals.py`; bare source E2 sengaja ditolak (`Unexpected V4 extractor: signals.py`) oleh pemuat V4 dan tidak boleh dijadikan production. Pin lama tidak diubah. Tes kontrak fitur berjalan langsung. Pengujian kesetaraan aplikasi V4 di source E2 hanya boleh menggunakan overlay pin sementara dalam harness tes setelah hash source dan bobot lama cocok; bukan pengujian hasil model E2. A5 harus memakai model dan background hasil fit E2 dengan manifest loader yang memverifikasi hash fitur baru. Full candidate checks dijalankan hanya dengan artefak E2 yang benar; tidak melonggarkan pemeriksaan identitas.
