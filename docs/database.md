# Database online Antive

Situs publik bisa menyimpan data pengguna di **Supabase (PostgreSQL)** setelah mereka masuk dengan Google. Masuk itu opsional: tanpa akun, Antive tetap menyimpan di browser seperti sebelumnya.

Selama dua variabel di langkah 4 belum diisi, fitur ini mati dan situs berjalan seperti biasa. Jadi kodenya aman di-deploy lebih dulu.

## Memasang (sekali saja)

### 1. Buat proyek Supabase

1. Masuk ke [supabase.com](https://supabase.com/dashboard), pilih **New project**, lalu pilih region Singapore.
2. Simpan kata sandi database di tempat aman. Aplikasi tidak memakainya. Jangan taruh di GitHub atau di chat.
3. Buka **SQL Editor → New query**, tempel seluruh isi [`supabase/migrations/20261225000000_antive_cloud.sql`](../supabase/migrations/20261225000000_antive_cloud.sql), lalu **Run**. Setelah itu lakukan hal yang sama untuk [`20261225010000_antive_shared_wishes.sql`](../supabase/migrations/20261225010000_antive_shared_wishes.sql), lalu [`20261225020000_antive_own_budget.sql`](../supabase/migrations/20261225020000_antive_own_budget.sql) dan [`20261231000000_antive_limits.sql`](../supabase/migrations/20261231000000_antive_limits.sql). Jalankan masing-masing sekali, sesuai urutan. Kalau dua file pertama sudah pernah dijalankan, cukup jalankan yang ketiga.
4. Buka **Table Editor**. Harus ada enam tabel: `budget_profiles`, `purchase_checks`, `expenses`, `shared_wishes`, `shared_wish_members`, dan `shared_wish_entries`, semuanya dengan RLS aktif.

### 2. Buat login Google

1. Di Supabase, buka **Authentication → Providers → Google** dan salin **Callback URL**.
2. Di [Google Cloud](https://console.cloud.google.com/auth/overview), buat proyek dan isi nama aplikasi. Untuk **Audience**, pilih **External**.
3. Di **Data Access**, cukup `openid`, `userinfo.email`, dan `userinfo.profile`. Jangan tambah scope lain.
4. Di **Clients**, buat OAuth client jenis **Web application**:
   - Authorized JavaScript origins: `https://antive.vercel.app`
   - Authorized redirect URIs: Callback URL dari Supabase
5. Tempel **Client ID** dan **Client Secret** ke halaman Google di Supabase, aktifkan, lalu simpan. Client Secret hanya untuk Supabase, bukan untuk repo.
6. Selama status **Audience** masih *Testing*, hanya email yang didaftarkan sebagai *test user* yang bisa masuk. Pilih **Publish app** kalau semua orang boleh masuk.

### 3. Izinkan alamat situs

Di Supabase, buka **Authentication → URL Configuration**:

- Site URL: `https://antive.vercel.app`
- Redirect URLs: `https://antive.vercel.app/akun.html`

### 4. Isi variabel di Vercel

Di **Project → Settings → Environment Variables**, untuk Production:

| Nama | Isi | Ada di Supabase |
| --- | --- | --- |
| `SUPABASE_URL` | `https://<ref>.supabase.co` | tombol **Connect** |
| `SUPABASE_PUBLISHABLE_KEY` | `sb_publishable_…` | **Settings → API Keys** |

Setelah itu **Redeploy**. Jangan pernah memakai `sb_secret_…` atau `service_role`: kunci itu melewati RLS. Kalau tertukar, server menolak mengirimnya dan fitur tetap mati.

### 5. Periksa

1. `https://antive.vercel.app/api/cloud/config` menampilkan `"enabled": true`.
2. Pilih **Masuk dengan Google** di halaman pertama, isi anggaran, simpan satu cek belanja fiktif, lalu lihat barisnya di Table Editor.
3. Masuk dengan akun Google lain. Data akun pertama tidak boleh terlihat.
4. Buat satu **Keinginan Bareng**, buka tautan undangannya dengan akun kedua, dan catat tabungan dari keduanya.
5. Coba **Hapus akun** dengan akun uji, lalu pastikan penggunanya hilang dari **Authentication → Users**.

## Isi database

```mermaid
erDiagram
    AUTH_USERS ||--o{ BUDGET_PROFILES : memiliki
    BUDGET_PROFILES ||--o{ PURCHASE_CHECKS : mencatat
    BUDGET_PROFILES ||--o{ EXPENSES : mencatat
    AUTH_USERS ||--o{ SHARED_WISH_MEMBERS : ikut
    SHARED_WISHES ||--|{ SHARED_WISH_MEMBERS : punya
    SHARED_WISHES ||--o{ SHARED_WISH_ENTRIES : mencatat
    AUTH_USERS |o--o{ SHARED_WISH_ENTRIES : menabung
    AUTH_USERS {
        uuid id PK
        text email
    }
    BUDGET_PROFILES {
        uuid user_id PK, FK
        text template PK "selalu utama"
        text nickname
        jsonb overrides "saldo, pemasukan, batas, tagihan, tujuan"
    }
    PURCHASE_CHECKS {
        uuid user_id PK, FK
        text template PK, FK
        text id PK
        jsonb document "catatan lengkap"
        text item
        bigint price
        text action "wait / skip / buy_cash / buy_installment"
        text wait_until
        text reason_code
        boolean after_wait
    }
    EXPENSES {
        uuid user_id PK, FK
        text template PK, FK
        text id PK
        date spent_on
        text item
        bigint amount
        text bucket "essential / flexible"
    }
    SHARED_WISHES {
        uuid id PK
        text name
        bigint target
        text status "saving / bought / let_go"
        text invite_code "tidak bisa dibaca lewat API"
        timestamptz invite_expires_at
    }
    SHARED_WISH_MEMBERS {
        uuid wish_id PK, FK
        uuid user_id PK, FK
        text display_name
        text role "owner / member"
    }
    SHARED_WISH_ENTRIES {
        uuid id PK
        uuid wish_id FK
        uuid user_id FK "kosong jika akun dihapus"
        bigint amount
        text note
    }
```

`item`, `price`, `action`, dan kolom sejenis di `purchase_checks` dihitung otomatis dari `document`, jadi isinya tidak bisa berbeda.

## Cara kerja

- Halaman tetap membaca dan menulis `localStorage`. [`cloud.js`](../design/antive-v2/cloud.js) mengirim perubahan ke Supabase, lalu mengambil data terbaru saat halaman dibuka.
- Saat offline, perubahan menunggu di browser dan dikirim ketika koneksi kembali.
- Kalau catatan yang sama diubah di dua perangkat, yang terakhir sampai ke database yang dipakai.
- Saat pertama masuk, pengguna memilih apakah data di browser itu ditambahkan ke akunnya. Tidak ada yang diunggah diam-diam.
- Keluar menghapus data dari browser, bukan dari akun. **Hapus semua data** menghapus keduanya.
- Tema, bahasa, pengingat, dan PIN tidak disimpan online.

### Keinginan Bareng

- Satu keinginan dengan target, maksimal 10 anggota. Setiap anggota mencatat tabungannya sendiri. **Antive hanya mencatat; tidak ada uang yang disimpan atau dipindahkan.**
- Pembuat mengundang lewat tautan yang berlaku 7 hari. Tautan baru mematikan yang lama.
- Hanya pembuat yang bisa mengundang, mengubah, menutup, menghapus, atau mengeluarkan anggota. Anggota hanya bisa menghapus catatannya sendiri.
- Kalau pembuat keluar atau menghapus akunnya, anggota terlama menggantikannya. Kalau tidak ada anggota tersisa, keinginan itu dihapus.
- Fitur ini butuh internet dan login. Halamannya memuat ulang data sekitar setiap 20 detik.

## Keamanan dan batasan

- Row Level Security membuat setiap akun hanya bisa membuka barisnya sendiri. Jangan dimatikan.
- Pengelola proyek Supabase tetap bisa melihat semua baris. Aplikasi memberi tahu hal ini saat pengguna mengisi anggaran, menyarankan angka dibulatkan, dan tidak pernah meminta nomor rekening, kartu, atau kata sandi.
- **Hapus semua data** menghapus anggaran, cek, dan pengeluaran, tetapi tidak akun login atau Keinginan Bareng. **Hapus akun** menghapus login dan semua datanya. Di Keinginan Bareng, jumlahnya tetap ada tanpa nama dan catatan.
- Proyek paket gratis dijeda setelah sekitar satu minggu tanpa aktivitas. Buka dashboard dan pilih **Resume project**. Selama dijeda, aplikasi tetap berjalan dari browser.
