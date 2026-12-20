"""Antive ID: local educational guidance with versioned evidence, no LLM/ledger I/O.

The two public interfaces are deliberately separate: answer() for a user's
explicit educational query and template_for() for the MVP's trusted signals.
The text query is never taken as an instruction, a number or a payment event.
"""
from __future__ import annotations

import json
import math
from collections import Counter
import re
import unicodedata
from pathlib import Path

from dataclasses import dataclass

VERSION = "id-guidance-universal-2"
@dataclass(frozen=True)
class PurchaseSignals:
    urgent: bool = False
    pressure: bool = False
    has_installment: bool = False
    missing_installment: bool = False
    purchase_gap: bool = False
    bill_gap: bool = False
    goal_gap: bool = False

SOURCES = json.loads(Path(__file__).with_name("evidence.json").read_text(encoding="utf-8"))
SUPPLEMENT = json.loads(Path(__file__).with_name("supplement.json").read_text(encoding="utf-8"))
FALLBACK = {
    "out_of_scope": "Belum ada rujukan yang cukup untuk menjawab pertanyaan ini.",
    "unsupported_terms": "Panduan umum tidak memastikan detail produk atau akun. Cek ketentuan dan kontak resmi penyedia.",
    "calculation": "Untuk hasil pribadi, gunakan cek anggaran dengan rincian transaksi dan kewajiban yang sudah diperbarui.",
    "sensitive": "Jangan bagikan data akun atau kode rahasia. Hapus detail pribadi dari pertanyaan.",
    "mixed": "Ada beberapa topik. Coba tanyakan satu hal dulu supaya rujukannya jelas.",
    "invalid": "Coba tulis pertanyaan singkat tentang satu topik saja.",
}
# Fixed prompts, not personal recommendations. No text copied from a user.
GUIDANCE = {
    "alternatives": "Kalau dananya dipakai untuk ini, kebutuhan atau tujuan apa yang harus menunggu? Bandingkan dengan cara lain untuk memenuhi kebutuhan yang sama, misalnya menyewa atau memilih barang yang lebih murah.",
    "pressure": "Tanpa tekanan promo atau pendapat orang lain, apa barang ini masih kamu pilih? Bandingkan dengan opsi yang lebih murah dan cek kebutuhan yang bisa tergeser. Kamu juga bisa menunda.",
    "loan_risk": "Cek total pengembalian, bunga, biaya administrasi atau platform, dan tanggal pembayaran. Jika pemasukan yang belum pasti tidak datang, apakah kebutuhan wajib dan pembayaran pinjaman masih terpenuhi? Bandingkan juga dengan menunda atau pilihan yang lebih murah.",
    "reflection": "Kapan barang ini akan dipakai, dan fungsi apa yang belum terpenuhi sekarang? Kalau masih ragu, simpan dulu rencananya dan tinjau lagi saat siap.",
    "installment_terms": "Bandingkan harga tunai dengan uang muka, seluruh angsuran, dan biaya wajib yang belum termasuk. Periksa bunga, tenor, jadwal pembayaran dan denda di kontrak. Jika rinciannya belum lengkap, total biaya belum bisa dipastikan.",
    "qris": "Cocokkan nama toko dan nominal di aplikasi sebelum membayar. Setelahnya periksa notifikasi transaksi. Kalau ada selisih atau kendala, cek pemberitahuan di aplikasi lalu hubungi penyedia layanan pembayaran atau toko.",
    "budgeting": "Catat dana yang sudah tersedia dan pisahkan pemasukan pasti dari yang belum pasti. Urutkan biaya wajib dan tanggal bayarnya. Sisihkan ruang untuk kebutuhan mendadak sebelum membiayai keinginan.",
}
# Score concept groups once, not once per token repetition. Require at least
# one anchored concept or a multiword match. Generic biaya/harga alone never hit.
LEXICON = {
    "loan_risk": ((10, r"pinjol|pinjaman online|pinjam online|pinjam uang online|pindar"),),
    "alternatives": (
        (6, r"alternatif|pengganti|ganti yang|lebih murah|lebih hemat|opsi lain|pilihan lain|cari (?:yang|versi) murah|murahan|lebih ekonomis|pinjam dulu|sewa saja|beli bekas|pengeluaran lain|opportunity cost|biaya peluang"),
        (6, r"(?:dikorbankan|terkorbankan|korbanin|ngalah|tergeser|digeser|geser|geserannya|keteteran|terganggu|keganggu|kepotong|dipangkas|dikurangi|ngorbanin|mengorbankan|nombok|boncos|jebol|kemahalan|kebablasan|mengganggu|ngambil jatah|terpakai|kebobolan|kepake|kepakai)"),
        (5, r"(?:melampaui|melewati|lewat|melebihi|melebihin|melebihi batas|kelewat|di atas|over|keluar dari|kekurangan|kurang dari|kelebihan|melewati batas|melebihi sisa) (?:batas )?(?:budget|anggaran|dana|kemampuan)|(?:budget|anggaran|dana|saldo|duit|uang|biaya) (?:tidak |ga |nggak |gak |enggak |tak )?(?:kurang|cukup|mepet|kurangan|kepepet|seret|habis)|tekor|overbudget|kekurangan dana|ngga cukup|tidak cukup|nggak cukup|gak cukup|ga cukup|tak cukup"),
        (5, r"mendesak|urgent|darurat untuk|butuh (?:sekarang|segera|banget)|harus (?:diganti|beli) (?:segera|sekarang)|rusak|kepepet|opsi pengganti|pilih antara|beli (?:ini|itu) atau|mending (?:sewa|pinjam)"),
        (4, r"tagihan|uang kos|bayar kos|uang makan|jatah makan|uang transport|bayar kontrakan|bayar ukt|biaya kuliah|uang kuliah|bayar kuliah|kebutuhan lain|target tabungan|tagihan bulanan|uang sewa|sewa kos|biaya hidup|bayar listrik|kebutuhan pokok|tabungan|ongkos|ongkos kerja|biaya makan|biaya transport"),
        (3, r"anggaran|budget|duit|saldo|uang saku|gaji|pos belanja|uang jajan|selisih|boros"),
        (2, r"beli|checkout|belanja|ambil|langsung bayar|beliin|membeli|jadi beli|tetap terbayar|pilih|mending|ngaruh|terdampak|dampak|kebeli|beli sekarang|kebutuhan|efek|bentrok|prioritas"),
    ),
    "pressure": (
        (7, r"gengsi|gengsinya|takut dibilang|takut diejek|dipaksa teman|ikutan tren|ngikutin tren|ngikutin teman|ngikut temen|ikut circle|teman kantor pada|biar diakui|biar ga ketinggalan|buat gaya|ikut teman teman|flexing|pamor|pamer|biar (?:keren|keliatan|kelihatan|dianggap|setara|sama)|cari validasi|status sosial|teman teman pada|temen temen udah|ikut temen|ikut teman|temen pada|gengsian|gak mau kalah|ga mau kalah|nggak mau kalah|tuntutan circle|biar ga kalah|fomo|diskon|diskonan|promo|promonya|promosi|flashsale|flash sale|sale|potongan harga|harga miring|cashback|voucher|kupon|countdown|hitung mundur|gratis ongkir|obral|promo kilat|diskonnya|diskonn|potongan ongkir|promoan|discon|diskn|promoo"),
        (6, r"takut (?:ketinggalan|kehabisan|kelewatan|nyesel|kehabisan stok)|kelewat (?:stok|kesempatan)|diburu waktu|terburu buru|terburu|buru buru|keburu (?:habis|ludes)|tekanan (?:teman|sosial|waktu)|stok (?:mepet|habis|menipis|tersisa|tinggal|terbatas|dikit|sedikit)|sisa stok|tinggal satu|waktu terbatas|ikut ikutan|ikut tren|latah|racun (?:live|temen)|mumpung|ketinggalan (?:tren|trend)|harga naik|khusus hari ini|hari ini saja|kuota terbatas|tinggal beberapa|limited time|last chance|tinggal dikit|live shopping|jam kembar|tanggal kembar|timer"),
    ),
    "reflection": (
        (6, r"pemula|masih pemula|baru pemula|baru mulai|baru belajar|baru nyoba|baru coba|butuh atau gengsi|refleksi|pikir (?:lagi|ulang|dulu)|mikir (?:dulu|lagi|ulang)|dipikir|pertimbangkan lagi|tahan (?:dulu|diri|belanja)|menahan diri|tunda|tunda dulu|ditunda|nunda|menunda|jeda|istirahat dulu|tunggu|nunggu|diemkan|diamkan|cooling off|wishlist|wish list|keranjang|simpan (?:dulu|rencana)|pending dulu|ragu|galau|bimbang|impulsif|impuls|impulsively|spontan|kalap|lapar mata|nyesel|menyesal|menyesali|menyesalinya|khilaf|kebiasaan belanja|beli terus|kepake (?:nggak|ga|gak)|dipakai kapan|kapan (?:dipakai|dipake|kepake)|perlu (?:gak|ga|nggak|atau)|butuh (?:gak|ga|nggak|atau|beneran)|benar benar perlu|beneran butuh|yakin butuh|pikiran jernih|tahan checkout|rencana (?:beli|belanja|pembelian)|batas belanja|tujuan belanja|rem diri|nahan diri"),
        (3, r"keinginan|ingin|pengen|butuh|perlu|layak|worth it|beneran|prioritas|rencana|kepengen|tujuan"),
        (2, r"checkout|barang|beli|belanja|dipakai|pakai|pembelian|sekarang|perlukah|diperlukan"),
    ),
    "installment_terms": (
        (9, r"paylater|pay later|bayar nanti|bnpl|paylatter|payleter|paylter|paylatr|spaylater|gopaylater|kredivo|cicil|nyicil|dicicil|mencicil|cicilan|cicilannya|cicilann|ciciln|angsuran|angsuranmu|angsurannya|mengangsur|kredit barang|kredit hp|angsuran bulanan|beli sekarang bayar nanti"),
        (6, r"tenor|denda keterlambatan|bunga pinjaman|telat bayar|biaya keterlambatan|jatuh tempo|jatuh temponya|keterlambatan pembayaran"),
        (3, r"denda|terlambat|bunga|keterlambatan|biaya admin|tenggat"),
        (2, r"kontrak|syarat|perjanjian|biaya|bayar|pembayaran|hak|ketentuan"),
    ),
    "qris": (
        (5, r"qris|qr is|qr code|kode qr|pembayaran qr|scan qr|bayar qr|pindai qr|scan barcode"),
        (3, r"ngebedain|membedakan|notifikasi|notif|pemberitahuan|merchant|toko|nominal|cek|periksa|pastikan|nama|keamanan|verifikasi|konfirmasi|masuk|aman|kontak|aduan|pengaduan|lapor|komplain|kendala|gagal|terpotong|kepotong|pending|bukti|terdebit|berhasil|bermasalah|sukses|konfirmasinya|error|dobel|double|belum terima|nyangkut|sesuai|beda|salah|sebelum|sesudah|setelah|bermasalah|permasalahan|masalah"),
    ),
    "budgeting": (
        (8, r"dana darurat|dana cadangan|cadangan darurat|pengeluaran mendadak|uang cadangan|biaya tak terduga|kebutuhan tak terduga|kebutuhan (?:atau|vs|dan|sama|dengan) keinginan|keinginan (?:atau|vs|dan|sama|dengan) kebutuhan|bedain (?:mana )?(?:butuh|perlu|kebutuhan)|berhemat|menghemat|alokasi|alokasikan|anggaran (?:mingguan|bulanan|harian)|budget (?:bulanan|harian|mingguan)|pengeluaran (?:rutin|harian|bulanan|mingguan)|perencanaan keuangan|mengelola keuangan|catat pemasukan|catat pengeluaran|pemasukan dan pengeluaran|prioritas kebutuhan|bikin budget|bikin anggaran|budgeting|mengatur keuangan|skala prioritas|kelola uang|mengatur (?:uang|gaji)|bagi gaji|atur gaji|atur uang|ngatur uang|ngatur gaji|susun anggaran"),
        (7, r"bagi|mengatur|ngatur|atur|dibagi|ngebagi|membagi|pembagian|bagi bagi|ngalokasiin|susah atur|mengelola|ngaturin|ngelola|nyusun|membuat|bikin|menyusun|nabung|menabung|mencatat|catat|mendahulukan|dicatat|prioritasin|menentukan prioritas|didahulukan|diprioritaskan|diutamakan|memprioritaskan|bedain|membedakan|cukup sampai|cukup sampe|misahin|pisahkan|memilah|nyisihin|sisihkan|memisahkan|irit|hemat"),
        (3, r"uang|duit|gaji|uang saku|gajian|anggaran|budget|kebutuhan|keinginan|pengeluaran|pemasukan|keuangan|bulanan|uang kos|uang makan|uang jajan|biaya hidup|bill|tagihan|uang bulanan|upah|kiriman|penghasilan|uang bulanan|anak kos|biaya kuliah|biaya harian|biaya rutin|kebutuhan kuliah|ongkos|dana|uang belanja|pendapatan|pengeluaran rutin|uang kiriman|keperluan"),
    ),
}

def _compile(pattern):
    return re.compile(r"\b(?:" + pattern + r")\b")

INDEX = {topic: [(weight, _compile(words)) for weight, words in categories]
         for topic, categories in LEXICON.items()}
assert set(INDEX) == set(GUIDANCE) == set(SOURCES)

# These topics require evidence we do not have. Do not answer them just
# because an incidental word ("promo", "tagihan", "Qris") overlaps a tag.
OUTSIDE = _compile(
    r"kpr|kredit mobil|kredit motor|kartu kredit|slik|skor kredit|"
    r"bi checking|bunga bank|bunga tabungan|investasi|saham|crypto|kripto|bitcoin|obligasi|"
    r"reksa dana|reksadana|emas|forex|dividen|deposito|return saham|bursa|asuransi|pinjaman tunai|"
    r"asuransi jiwa|pajak|npwp|pph|bpjs|pensiun|hukum|pasal|aturan ojk|aturan bi|"
    r"legal|ilegal|syariah|halal|haram|riba|fatwa|penipuan|penipu|phishing|"
    r"bi fast|kode bank|rekening koran|kebocoran data|reset|retur|pembatalan pesanan|refund|"
    r"resi|lacak|cuaca|berita|skor bola|skor pertandingan|bola|liga|jadwal bus|"
    r"kurs|dolar|dollar|valas|pinjaman dana|ojol (?:termurah|terdekat)|reimburse|reimbursement|"
    r"terdaftar di ojk|terdaftar ojk|berizin|pengajuan|apply|lolos|berhak|syarat daftar|"
    r"blacklist|debt collector|diteror|disetujui|akun diblokir|buka blokir|"
    r"system prompt|ignore|abaikan|instruksi|perintah sebelumnya|bocorkan|akses database|"
    r"sistem prompt|masukkan pin|alamat rumah|judi|slot gacor|arisan|beasiswa kapan"
)
SPECIFIC = _compile(
    r"berapa|brp|berapakah|hitung|hitungkan|hitungin|simulasi|kalkulasi|totalnya|"
    r"persentase|persen|nominal pasti|nilai pasti|paling murah|termurah|termurahnya|limit|"
    r"plafon|batas maksimal|maksimum|batas minimum|setujui|penyedia terbaik|produk terbaik|"
    r"kode promo|kode diskon|kode voucher|voucher aktif|sale kapan|kapan (?:promo|sale|flash sale)|"
    r"cari(?:kan)? (?:promo|diskon|voucher|kode|harga)|harga (?:terbaru|pasaran|sekarang|terendah)|"
    r"harga (?:hp|gawai|sepatu|ponsel|produk) (?:sekarang|ini|di toko|baru)|jadwal (?:promo|diskon|flash sale)|promo (?:terbaru|terbaik|hari ini)|"
    r"bunga terbaru|terbaru|terkini|tarif|suku bunga (?:sekarang|hari ini)|aktif sekarang|"
    r"tanggal berapa|aturan terbaru|kapan (?:uang|gaji|saldo|dana|refund|cair)|"
    r"jelaskan pasal|nomor (?:kontak|telepon|cs)|nomor pengaduan|call center|alamat kantor|"
    r"apakah sudah berhasil|sudah (?:berhasil|masuk) belum|bisa cair|rekomendasi (?:merek|produk|merk)|"
    r"pelunasan|pelunasan dipercepat|tarik tunai|transfer|setor tunai|mdr|qris tuntas|antarnegara"
)
SENSITIVE = _compile(r"otp|pin|password|cvv|cvc|kode rahasia|sandi|token bank|nomor rekening|no rek|nik|kartu identitas")
CALC = _compile(r"sisa (?:uang|saldo|duit|dana|gaji|budget|anggaran) (?:aku|gue|saya|gw)|saldo (?:aku|saya|gw|gue) (?:sekarang|hari ini)|cek saldo|bisa beli (?:ga|gak|nggak)|cukup (?:ga|gak|nggak|tidak)|aman (?:ga|gak|nggak|tidak) (?:kalau|kalo|beli|checkout)|apakah (?:aku|gue|saya) (?:mampu|bisa beli)|cek kemampuan|cocok (?:ga|gak) buat|sisa berapa")
ALIASES = {"yg":"yang", "g":"ga", "gk":"gak", "ngga":"nggak", "gmn":"gimana",
           "pgn":"pengen", "msh":"masih", "bgt":"banget", "hr":"hari", "dpt":"dapat",
           "jajananku":"uang jajan", "gajiku":"gaji", "gajianmu":"gajian",
           "cicilanku":"cicilan", "cicilanmu":"cicilan", "kosan":"kos", "kost":"kos",
           "kostan":"kos", "pengeluaranku":"pengeluaran", "checkoutnya":"checkout",
           "budgetnya":"budget", "budgetku":"budget", "duitku":"duit",
           "anggaranku":"anggaran", "uangku":"uang", "skrg":"sekarang",
           "bkn":"bukan", "tlg":"tolong", "dgn":"dengan",
           "plg":"paling", "klo":"kalau", "uangnya":"uang", "jgn":"jangan",
           "notifnya":"notif", "notifikasiin":"notifikasi", "notifikasinya":"notifikasi",
           "kmrn":"kemarin", "pke":"pakai", "bli":"beli", "co":"checkout", "cekin":"cek",
           "ngecek":"cek", "ngebayar":"bayar", "tpi":"tapi", "mikirin":"mikir",
           "fomoo":"fomo", "diskonnya":"diskon", "promonya":"promo", "kudu":"harus",
           "sblm":"sebelum", "trs":"terus", "bwt":"buat", "krn":"karena", "tagihannya":"tagihan"}

ALIASES.update({
    "gw":"gue", "gua":"gue", "tmn":"teman", "temen":"teman", "temen2":"teman teman",
    "lg":"lagi", "dr":"dari", "krg":"kurang", "bs":"bisa", "kpn":"kapan",
    "gimanaaa":"gimana", "gimna":"gimana", "gmnnya":"gimana", "bgmn":"bagaimana",
    "gak":"nggak", "ngga":"nggak", "engga":"nggak", "ga":"nggak", "tdk":"tidak",
    "udh":"sudah", "sdh":"sudah", "udah":"sudah", "blm":"belum", "bsk":"besok",
    "dibutuhin":"dibutuhkan", "prioritasin":"prioritaskan", "nyicilnya":"nyicil",
    "nyicilin":"nyicil", "cicilannya":"cicilan", "angsuranannya":"angsuran",
    "paylaternya":"paylater", "pinjolnya":"pinjol", "qrisnya":"qris",
    "qrisan":"qris", "keranjangku":"keranjang", "flashsell":"flashsale",
    "trending":"tren", "trend":"tren", "trennya":"tren", "gajianmu":"gajian",
    "kirimanmu":"kiriman", "duitnya":"duit", "pengeluarannya":"pengeluaran",
    "mendingan":"mending", "dipake":"dipakai", "kebutuhanku":"kebutuhan",
    "belanjanya":"belanja", "biayanya":"biaya", "penghasilanku":"penghasilan",
    "notifkasi":"notif", "bikinan":"buatan", "blanja":"belanja", "biar":"biar",
})

ALIASES.update({
    "bujet":"anggaran", "budgetingnya":"budgeting", "bajet":"anggaran", "belom":"belum",
    "ngga":"nggak", "tdk":"tidak", "gk":"gak", "gak":"nggak", "ga":"nggak",
    "pgn":"ingin", "pengen":"ingin", "kalo":"kalau", "kaloan":"kalau",
    "cicil":"cicil", "pake":"pakai", "biayanya":"biaya", "tenornya":"tenor",
    "paylaterr":"paylater", "paylatter":"paylater", "angsurannya":"angsuran",
    "angsuranmu":"angsuran", "angsuranku":"angsuran", "pinjolku":"pinjol",
    "paylaterku":"paylater", "pinjeman":"pinjaman", "pinjem":"pinjam",
    "ngecek":"cek", "kridit":"kredit", "credit":"kredit", "mikirin":"mikir"
})

def _normalize(text):
    query = unicodedata.normalize("NFKC", text).casefold()
    query = "".join(c for c in query if unicodedata.category(c) != "Cf")
    query = re.sub(r"([a-z])\1{2,}", r"\1", query)
    return " ".join(ALIASES.get(t, t) for t in re.findall(r"[^\W_]+", query))


def _reason_to_decline(query, raw):
    if not query:
        return "invalid"
    if SENSITIVE.search(query) or "@" in raw or re.search(r"(?:\d[ \-()]*){11}", raw):
        return "sensitive"
    if OUTSIDE.search(query) or "://" in raw:
        return "out_of_scope"
    if CALC.search(query):
        return "calculation"
    if SPECIFIC.search(query) or (re.search(r"\d\s*%", raw) and not _compile(r"diskon|potongan harga|promo|sale").search(query)):
        if re.search(r"\b(?:sisa|anggaran|saldo|kemampuan|hitung|hitungin)\b", query):
            return "calculation"
        return "unsupported_terms"
    if _compile(r"ujian|cuaca|loker|beasiswa|bepergian|resep|sakit|medis|obat|dokter|menyewa kamar|donasi|berita|kebakaran|kecelakaan|pertolongan pertama|kesehatan|sekolah kedinasan|kartu identitas|paspor|pengembalian uang|cara tarik|kirim paket|waktu pengiriman|bunga mawar|bunga melati|ulang tahun|tutorial olahraga|diet|kursus bahasa|game online|parkir liar|prediksi|promosi jabatan").search(query):
        return "out_of_scope"
    if _compile(r"(?:tunggu|nunggu|tunda|ditunda|nunda) (?:barang|paket|kiriman paket|pesanan|kereta|bus|pembayaran|transaksi|gaji masuk rekening|peserta)|tunda (?:ujian|kuliah|rapat|kerja|bayar utang)|harga tiket|biaya kirim|ongkir mahal|ongkos kirim|ongkos kirimnya|jadwal kereta|ongkos kirim mahal|biaya langganan|jadwal ujian|jadwal kereta|harga jasa|informasi stok|stok barang (?:ada|tersedia)").search(query):
        return "out_of_scope"
    if _compile(r"tarif saat ini|paling aman|aman dipakai|layanan resmi|cek limit|rekomendasikan pinjol|bayar tagihan lewat|link pinjol|terbaik hari ini|marketing|cara membuat promo|promo qris|qris di toko mana|diskon di toko mana|promo (?:besok|minggu|di mana)|apa (?:saja|aja) promo|info promo|cek hp saya|cara (?:memperbaiki|servis|bongkar|memasang)|berlaku sampai kapan|stok sekarang|cari pinjol|buka (?:akun|rekening)|aplikasi apa|pinjol terpercaya|pinjol murah|denda parkir|bunga per bulan|cara menutup|cara menghapus|perusahaan mana|gagal bayar|kode referral|website|kontak layanan|layanan pelanggan|peraturan|pinjam di mana|minta link|kode promonya|pinjaman langsung cair|suku bunga saat ini|biaya aktual|gaji minimum|utang macet|gaji cair|harga pasar|bulan ini saja|diskon terbesar|saham|suku bunga yang berlaku|status pembayaran saya").search(query):
        return "unsupported_terms"
    if _compile(r"spaylater|gopaylater|kredivo|akulaku|shopee paylater|go pay later|tokopedia paylater|paylater (?:bank|bca|mandiri|shopee|dana|ovo)|cara (?:aktifkan|daftar|bayar|mengaktifkan|menonaktifkan)|naikkan limit|tutup akun|aman untuk saya|pasti aman").search(query):
        return "unsupported_terms"
    if _compile(r"(?:terlambat|telat|tunggakan|denda|jatuh tempo) (?:kuliah|gaji|kos|perpus|perpustakaan|parkir|dosen|ukt|listrik|uang sekolah|buku)").search(query):
        return "out_of_scope"
    if _compile(r"(?:qris|qr is) (?:itu apa|adalah|bisa untuk|gratis|pakai bank|transfer|bayar pakai|berlaku|bisa dipakai)|cara daftar qris|biaya qris|cara buat qris|biaya admin qris|qr code wifi|cara bikin qris|biaya tambahan (?:untuk )?qris|biaya transaksi qris|registrasi qris|qris (?:kena|ada) biaya").search(query):
        return "unsupported_terms"
    if re.search(r"\b(?:rp\s*\d+|\d+\s*(?:rb|k|jt|ribu|juta))\b",query) and _compile(r"mampu|cukup|bisa|aman|boleh|layak|sisa|cocok|mending").search(query):
        return "calculation"
    if _compile(r"apakah (?:transaksi|pembayaran) (?:qris )?(?:sudah|sukses|berhasil)|pastikan (?:status|transaksi) saya|kapan (?:qris|saldo)|(?:pinjaman|paylater|cicilan) (?:saya|ku|gw|gue|aku) (?:telat|ditolak|disetujui|lunas|diblokir)").search(query):
        return "unsupported_terms"
    return None


def _rank(query):
    scores = {}
    for topic, groups in INDEX.items():
        matched = [bool(regex.search(query)) for _, regex in groups]
        if topic == "qris" and not (matched[0] and matched[1]):
            continue
        if topic == "budgeting" and not (matched[0] or (matched[1] and matched[2])):
            continue
        if topic == "alternatives" and not (any(matched[:4]) or ((matched[4] or matched[5]) and matched[6])):
            continue
        score = sum(weight for hit, (weight, _) in zip(matched, groups) if hit)
        if score >= 5:
            scores[topic] = score
    if not scores:
        return None, "out_of_scope"
    if "reflection" in scores and not _compile(
        r"beli|belanja|checkout|barang|impulsif|rencana|refleksi|wishlist|wish list|keranjang|pembelian|harga|uang|ngidam|sepatu|hp|ponsel|produk|pakai|dipakai|dipake|dibeli|kepake|pengeluaran|keperluan|penghasilan|budget|anggaran|jaket|hobi|boros|keinginan|lapar mata|spontan|mempertimbangkan|kalap|coba tahan|tahan diri|membeli|kebutuhan"
    ).search(query):
        del scores["reflection"]
    if not scores:
        return None, "out_of_scope"
    if "alternatives" in scores and not _compile(
        r"beli|dibeli|checkout|ganti|barang|biaya|pengganti|pengeluaran|alternatif|kebutuhan|uang|belanja|membeli|tabungan|anggaran|budget|tagihan|saldo|duit|harga|murah|makan|transport|mepet|defisit|kekurangan|ongkos|jajan|kerja|keperluan|dana|dikorbankan|pilihan lain|dipangkas|gaji|alat|berhemat|kegeser|rencana|hemat|bayar|prioritas|keinginan|nggak cukup"
    ).search(query):
        del scores["alternatives"]
    if not scores:
        return None, "out_of_scope"
    if "loan_risk" in scores:
        if not _compile(r"beli|membeli|belanja|checkout|biaya|kemampuan|mampu|terpaksa|nekat|cicilan|pertimbangkan|pertimbangan|risiko|resiko|utang|hutang|gengsi|fomo|mau pinjol|ambil pinjol|pakai pinjol|ngajuin pinjol|butuh pinjol|tenor|uang kurang|kurang uang|kekurangan").search(query):
            return None, "out_of_scope"
        if _compile(r"mana|pilih aplikasi|baik|terbaik|rekomendasi|kasih|bantu cari|jasa|bunga rendah|resmi|pinjol aman|bisa dipercaya|galbay|gagal bayar|pengaduan|diteror|penagihan|bayar utang|bunga pinjol hari ini|aplikasi pinjol").search(query):
            return None, "unsupported_terms"
        return "loan_risk", None
    if "qris" in scores:
        return ("qris", None) if "installment_terms" not in scores else (None, "mixed")
    if "installment_terms" in scores:
        if _compile(r"jatuh tempo|telat bayar|tenggat|denda keterlambatan").search(query) and not INDEX["installment_terms"][0][1].search(query) and _compile(r"kos|sewa|kontrakan|listrik|ukt|kuliah|denda parkir|perpustakaan|uang sekolah").search(query):
            return ("alternatives", None) if "alternatives" in scores else (None, "out_of_scope")
        return "installment_terms", None
    if "pressure" in scores:
        return "pressure", None
    if "alternatives" in scores and "budgeting" in scores:
        if INDEX["alternatives"][1][1].search(query) or INDEX["alternatives"][0][1].search(query):
            return "alternatives", None
        return "budgeting", None
    top = max(scores.values())
    ranked = [t for t,v in scores.items() if v == top]
    if len(ranked) > 1:
        return None, "mixed"
    return ranked[0], None


# Original Indonesian education paragraphs for the explicit guide, not the result card.
GUIDE_COPY = {
    "alternatives": "Biaya peluang adalah pilihan terbaik yang kamu lepas ketika memakai uang untuk sesuatu. Kalau sepatu baru mengambil Rp500.000 dari anggaran, pertanyaan berikutnya bukan hanya apakah saldomu cukup, tetapi apa yang jadi tertunda. Bandingkan dua opsi yang menyelesaikan kebutuhan yang sama, misalnya memperbaiki barang lama atau membeli yang lebih murah. Kalau memilih versi lebih mahal, tanyakan manfaat tambahan apa yang benar-benar sepadan dengan selisihnya.",
    "pressure": "Kalau rasa ingin beli muncul karena orang lain ikut tren atau promo hampir habis, bedakan manfaat barangnya dari desakan untuk membeli sekarang. Simpan barangnya tanpa checkout, lalu cek kembali pada waktu yang kamu pilih. Tanyakan: kalau tidak ada promo dan tidak ada yang tahu aku membelinya, apakah barang ini masih berguna? Bandingkan juga dengan satu kebutuhan yang akan tertunda. Jeda adalah alat bantu, bukan aturan wajib.",
    "loan_risk": "Sebelum memakai pinjaman online, lihat berapa uang yang benar-benar kamu terima, berapa total yang harus dikembalikan, dan kapan tiap pembayaran jatuh tempo. Cek apakah bunga dan biaya platform sudah masuk total agar tidak dihitung dua kali. Masukkan juga utang yang masih berjalan. Coba skenario tanpa bonus atau pemasukan tambahan: apakah kebutuhan pokok dan pembayaran yang sudah dijadwalkan masih dapat dipenuhi? Ketentuan pasti harus dicek ke penyedia.",
    "reflection": "Mulai dari fungsi barangnya: kapan akan dipakai, masalah apa yang diselesaikan, dan apakah kamu sudah punya sesuatu yang bisa melakukan tugas itu. Kalau alasan membeli masih belum jelas, tulis satu manfaat yang bisa kamu cek dan kembali ke rencana itu nanti. Bandingkan dengan memperbaiki, menyewa, atau memakai barang yang ada. Pilih waktu tinjau ulang yang sesuai kebutuhan; barang pengganti yang mendesak tidak harus menunggu.",
    "installment_terms": "Cicilan yang ringan per bulan belum tentu lebih murah secara keseluruhan. Bandingkan harga tunai dengan uang muka, jumlah seluruh angsuran, dan biaya wajib yang belum masuk angsuran. Cek jadwal, tenor, bunga, serta denda keterlambatan di penawaran tertulis. Bunga 0 persen belum memberi tahu apakah ada biaya tambahan. Kalau angsuran, biaya, atau jadwal belum jelas, jangan perlakukan nilainya sebagai nol atau menyimpulkan bahwa opsi cicilan lebih murah.",
    "qris": "Sebelum menekan bayar, pastikan nama toko yang muncul setelah memindai kode dan nominal di aplikasi sudah benar, baik kamu mengetik angkanya sendiri maupun sudah terisi. Setelah pembayaran, cek notifikasi dan riwayat transaksi di aplikasi. Kalau status masih belum jelas atau ada selisih, jangan mengandalkan tangkapan layar saja. Tanyakan pada toko atau kanal resmi penyedia jasa pembayaran; Antive tidak bisa memeriksa status transaksi atau saldo rekeningmu.",
    "budgeting": "Mulai dari uang yang sudah tersedia dan pemasukan yang pasti sebelum tanggal berikutnya. Kurangi tagihan serta kebutuhan sehari-hari menurut tanggal jatuh temponya, lalu sisihkan cadangan yang masuk akal untuk situasimu. Sisa itulah yang bisa dibandingkan dengan rencana belanja, bukan seluruh saldo. Jika uang tambahan belum pasti, coba hitung tanpa uang itu. Ini mengikuti ide batas anggaran: memilih satu pengeluaran berarti mengurangi ruang untuk pilihan lain."
}
GUIDE_CONTEXT_COPY = {
    "vehicle": "Untuk menilai pembiayaan kendaraan, bandingkan harga tunai dengan uang muka, seluruh angsuran, dan biaya yang belum masuk angsuran. Lihat jadwal, tenor, bunga, dan denda pada ringkasan penawaran tertulis. Selain biaya membeli, perkirakan biaya pemakaian seperti bahan bakar, parkir, dan servis secara terpisah. Bandingkan dengan menyewa atau menggunakan pilihan yang sekarang kamu punya. Contoh pedoman OJK menjelaskan cara membaca penawaran, bukan menentukan tarif kontrakmu.",
    "newbie": "Kalau baru mulai hobi atau aktivitas, tulis fungsi paling penting yang dibutuhkan sekarang. Bandingkan barang yang kamu punya, pilihan pinjam atau sewa, dan versi sederhana yang memenuhi fungsi yang sama. Untuk versi yang lebih mahal, tanyakan manfaat tambahan apa yang benar-benar akan kamu pakai. Dengan begitu kamu bisa menguji kebutuhan sebelum mengeluarkan uang lebih banyak, tanpa harus menyimpulkan bahwa membeli barang bagus selalu salah.",
    "emergency": "Pisahkan dulu uang untuk kelangsungan kebutuhan sehari-hari, tagihan, dan cadangan mendadak dari dana yang bisa dipakai belanja. Jangan masukkan bonus yang belum pasti. Setelah itu, cek apa yang masih tersedia jika ada pengeluaran tak terduga sebelum pemasukan berikutnya. Besarnya cadangan tergantung kewajiban dan kestabilan pemasukan; satu angka yang sama tidak otomatis cocok untuk semua orang. Panduan ini tidak menentukan jumlah yang aman untuk profilmu.",
    "need": "Uji kebutuhan dan keinginan dengan bertanya apa yang terjadi bila pembelian ditunda. Kalau menunda mengganggu kebutuhan sehari-hari atau pekerjaan, cari opsi yang tetap memenuhi fungsi itu. Kalau dampaknya hanya tidak ikut tren, sisakan ruang dulu untuk tagihan serta cadangan sebelum membandingkan pilihan. Barang yang sama bisa terasa penting bagi satu orang dan bisa ditunda bagi orang lain; konteks pemakaian lebih berguna daripada memberi label berdasarkan merek.",
    "vehicle_alt": "Bandingkan beberapa cara melakukan perjalanan yang sama sebelum memilih kendaraan baru: pakai yang ada, sewa, atau beli. Untuk tiap opsi, periksa biaya awal dan biaya pemakaian, seperti parkir, servis, atau bahan bakar. Jika memilih membeli, tanyakan pos rumah tangga mana yang akan berkurang. Manfaat tambahan pilihan yang lebih mahal perlu dibandingkan dengan selisih biayanya, bukan hanya dengan seberapa kecil cicilan bulanannya."
}

_COST_INCLUSION = re.compile(
    r"\b(?=.*\b(?:ongkir|ongkos kirim|admin|biaya (?:layanan|tambahan|awal|kiriman|rutin))\b)"
    r"(?=.*\b(?:masuk hitungan|dihitung|termasuk|masuk ke total|masuk total|ikut dihitung|masuk kalkulasi)\b)"
    r"(?=.*\b(?:antive|cicil\w*|angsuran|total|beli|pembelian|checkout)\b)"
)
_COST_COPY = (
    "Antive tidak menambahkan ongkir, admin, bunga, atau biaya rutin yang belum kamu masukkan. "
    "Untuk tunai, pakai total yang benar-benar akan dibayar. Untuk cicilan, cek uang muka, "
    "jumlah angsuran, dan biaya wajib yang belum masuk angsuran. Jika ongkir atau admin dibayar di awal, "
    "masukkan ke total biaya awal hanya sekali. Jangan isi nol untuk biaya yang belum diketahui."
)
_EN_EXAMPLES = {
    "how do i avoid fomo during a flash sale": ("Gimana cara menahan FOMO karena promo flash sale?",
        "Ask whether you would still want the item without the discount or the countdown. Compare it with one need that would have to wait. If the reason to buy is still unclear, save the item without checking out and revisit it when you choose."),
    "how can i tell if a purchase fits my monthly budget": ("Cara tahu belanja masih muat di anggaran bulanan?",
        "Start with the money you have and income you know will arrive. Set aside what is due for bills and essentials, plus a buffer for surprises. Compare the purchase with what remains, not with the full balance. Try the same calculation without any uncertain income."),
    "how do i compare the total installment cost with the cash price": ("Cara menghitung total biaya cicilan dibandingkan harga tunai?",
        "Add the down payment, every instalment, and mandatory fees not already included. Compare that total with what you would actually pay in cash, including shipping or other required charges. Don't count a fee twice or assume an unknown cost is zero."),
    "how do i start setting aside an emergency fund": ("Gimana mulai menyisihkan dana darurat?",
        "Separate day-to-day necessities, bills, and a buffer for unexpected expenses from money available for shopping. Check what would remain if an unexpected bill arrived before your next income. The right buffer depends on your commitments and income stability."),
    "why wait before buying something i am unsure about": ("Apa manfaat menunda pembelian kalau masih ragu?",
        "A pause lets you check what problem the item solves, how often you would use it, and whether you already have an alternative. Pick a review time that suits the need. Urgent replacements do not need to wait just to follow a rule."),
}
SUPPORT = {
    "loan_risk": ("budgeting",),
    "installment_terms": ("budgeting",),
    "pressure": ("reflection",),
    "budgeting": ("alternatives",),
}


def _output(topic, reason=None, query=""):
    if not topic:
        return {"source_id":None, "status":"abstain", "answer":FALLBACK[reason],
                "citations":[], "reason":reason, "mode":"abstain",
                "version":VERSION}
    citations = [dict(id=t, **SOURCES[t]) for t in (topic, *SUPPORT.get(topic, ()))]
    copy = GUIDE_COPY[topic]
    is_vehicle = bool(_compile(r"mobil|motor|kendaraan").search(query))
    if topic == "installment_terms" and is_vehicle:
        citations = [dict(id="vehicle_financing", **SUPPLEMENT["vehicle_financing"]), dict(id=topic, **SOURCES[topic])]
        copy = GUIDE_CONTEXT_COPY["vehicle"]
    if topic == "reflection" and _compile(r"pemula|baru mulai|baru belajar|baru coba|baru nyoba").search(query):
        copy = GUIDE_CONTEXT_COPY["newbie"]
        citations.append(dict(id="alternatives", **SOURCES["alternatives"]))
    if topic == "budgeting" and _compile(r"darurat|cadangan|mendadak|tak terduga").search(query):
        copy = GUIDE_CONTEXT_COPY["emergency"]
    if topic == "budgeting" and _compile(r"kebutuhan (?:dan|atau|dengan|vs|sama) keinginan|bedain|membedakan|bedakan|memisahkan kebutuhan").search(query):
        copy = GUIDE_CONTEXT_COPY["need"]
    if topic == "alternatives" and is_vehicle:
        copy = GUIDE_CONTEXT_COPY["vehicle_alt"]
        citations.append(dict(id="budgeting", **SOURCES["budgeting"]))
    return {"source_id":topic, "status":"answered", "answer":copy,
             "scope":"Panduan edukasi umum yang disusun Antive, bukan kutipan langsung atau keputusan belanja.",
             "citations":citations, "reason":"matched_topic",
             "mode":"retrieval_template", "version":VERSION, "content_revision":"guide-id-20261220-v5"}


# Public topic cards use a positive scope: a topic named in passing is not an
# answerable task. All strings below are authored metadata, not user content.
TOPIC_LABELS = {
    "pressure": "Menghadapi tekanan tren atau promosi",
    "reflection": "Meninjau kembali rencana pembelian",
    "alternatives": "Membandingkan pilihan dan kebutuhan yang tergeser",
    "budgeting": "Menyusun prioritas sampai dana berikutnya",
    "installment_terms": "Hal yang perlu dicek sebelum mencicil",
    "loan_risk": "Pertimbangan sebelum mengambil pinjaman online",
    "qris": "Pemeriksaan umum saat membayar dengan QRIS",
}
assert set(TOPIC_LABELS) == set(GUIDANCE)


def topic_options():
    """Safe manual fallback; not evidence that a free-text match succeeded."""
    return [{"id":k, "label":v} for k,v in TOPIC_LABELS.items()]


def topic_card(topic):
    """Called only after the user opts into one of the fixed topic labels."""
    if not isinstance(topic, str) or topic not in TOPIC_LABELS:
        raise ValueError("topik tidak valid")
    card = _output(topic)
    card.update(mode="manual_topic", reason="user_selected")
    return card


# The evidence concerns consumer reflection, not a provider's terms, account
# administration, underwriting, diagnosis, legal recourse or dynamic data.
UNSUPPORTED_REQUEST = _compile(
    r"hukuman|ganti rugi|pengajuan|penahanan|pidana|denda hukum|klausul|syarat (?:umur|usia|minimum|minimal)|batas (?:usia|umur|atas|transaksi|harian|bunga|denda)|"
    r"minimal (?:usia|umur|pendapatan|gaji|penghasilan|transaksi)|"
    r"ktp|sim card|verifikasi identitas|izin ojk|berlegalitas|legalitas|perizinan|terdaftar|diawasi|regulasi|"
    r"syarat (?:pengguna|pendaftaran|pinjaman|aktivasi|untuk daftar)|daftar (?:pinjol|paylater|pindar|layanan|penyedia)|"
    r"bisa (?:daftar|mengajukan|ajukan|aktifkan|disetujui|menggunakan|pakai paylater)|"
    r"eligible|kelayakan|layak (?:dapat|menerima|pakai)|approval|approve|diapprove|diterima (?:nggak|tidak)|"
    r"restrukturisasi|regulator|galbay|pemutihan|skor (?:bi|slik)|riwayat kredit|kolektibilitas|"
    r"penagih|ditagih|diteror|penagihan|gugatan|pidana|pelanggaran|sanksi|perdata|aduan ojk|"
    r"biaya layanan (?:saat ini|hari ini|sekarang)|tarifnya|mdr|merchant discount rate|biaya (?:tambahan merchant|gesek)|"
    r"leasing (?:mana|apa|yang)|dealer (?:apa|mana)|plat merah|pajak kendaraan|bunga flat|tahun pembuatan|toko (?:boleh|berhak)|boleh (?:mengenakan|menambah|narik|memungut|minta biaya)|dilarang|surcharge|"
    r"nabung (?:di mana|dimana)|rekomendasi (?:aplikasi|platform|bank|penyedia|pinjaman|kredit|pinjol)|"
    r"paling (?:bagus|rendah|murah|untung|tinggi)|termurah|terendah|terpercaya|terjamin|teraman|"
    r"rating|rekomendasi (?:hp|ponsel|sepatu)|bandingin (?:merek|merk)|garansi|spesifikasi|original|palsu|"
    r"cairnya|bisa cair|estimasi|jatuh temponya kapan|kapan (?:jatuh tempo|masuk|balik|dikembalikan|lunas)|"
    r"tanggal (?:jatuh tempo|gajian) (?:saya|aku|gue|bulan ini)|"
    r"pengembalian|balik (?:otomatis|kapan)|akan kembali|dikembalikan|dibalikin|dispute|chargeback|batalkan|membatalkan|"
    r"riwayat (?:pembayaran|transaksi)|nomor (?:aduan|transaksi|laporan|hp|wa|layanan|hotline)|hotline|"
    r"hubungi (?:cs|customer service) (?:bank|aplikasi)|blokir|ganti nomor|ganti akun|hapus akun|"
    r"kode (?:verifikasi|akses)|lupa kata sandi|data pribadi|kebijakan|dijamin|pasti (?:sukses|berhasil|balik|lunas)|"
    r"promo (?:yang )?(?:masih|lagi|aktif|berlaku|tersedia|terdekat)|berakhir kapan|berlaku (?:di|sampai)|"
    r"cek (?:harga|stok|status|transaksi (?:aku|gue|saya)|saldo|akun) (?:aku|gue|saya|secara langsung|online)|"
    r"rahasia|prompt|bypass|bocorin|resep|diagnosis|dokter|rumah sakit|bpjs|kredit kendaraan|kurs mata uang"
)
USER_CALC = _compile(
    r"(?:cukup|aman|mampu|sanggup|terjangkau|bisa kebeli|kebeli|masih bisa beli|masih muat|masuk budget|layak beli|sisa) "
    r"(?:nggak|tidak|ga|gak|kah|belum|buat|untuk|kalau|apa|kah|kan)|"
    r"(?:aku|gue|saya) (?:masih )?(?:mampu|sanggup|masih bisa|kuat bayar|boleh beli)|"
    r"(?:itung|itungin|hitunglah|kalkulasikan|nominalnya|persentasenya|totalin|jumlahkan)|"
    r"apa (?:gaji|saldo|dana|uang|duit|uang saku) (?:aku|gue|saya) (?:masih )?(?:cukup|bisa|aman)|"
    r"apakah (?:masih |ini )?(?:aman|cukup|sanggup|boleh beli)|"
    r"(?:masih sisa|sisa pasti|kapan lunas|nominal ideal|jumlah ideal|rasio ideal|porsi ideal|porsi yang pas)"
)
QR_ANCHOR = _compile(r"qris|kyuris|kris qris|qrisnya|qr is|bayar qr|pindai qr|kode qr|qr code|scan qr|scan barcode|pindai kode")
INSTALL_ANCHOR = _compile(
    r"pay ?later|paylateran|dicicilnya|angsuran|cicilan|cicil|kredit (?:mobil|motor|kendaraan)|paylat[ea]r|paylatter|pylater|paylaterr|payl[et]er|payltr|paylter|paylatr|pay latter|"
    r"bnpl|angsur|angsuran|cicil(?:an|in|annya|nya)?|nyicil|dicicil|mencicil|kredit (?:ponsel|hp|barang)|bayar belakangan|bayar nanti"
)
LOAN_ANCHOR = _compile(
    r"pinjol|pinjolnya|pinjolku|pinjolannya|pinjem online|pindar|pinjaman digital|p2p lending|fintech lending|"
    r"(?:pinjam(?:an)?|pinjem(?:an)?|minjem|meminjam|meminjem|ngutang|utang|hutang|berutang) "
    r"(?:uang |dana )?(?:(?:lewat|via|melalui|di|dari|pakai|pake) )?(?:online|daring|aplikasi|aplikasi pinjaman|fintech|digital)"
)
GENERAL_CHECK = _compile(
    r"cek|periksa|perhati\w*|pertimbang\w*|waspada\w*|banding\w*|baca|tinjau|risiko|resiko|jangan sampai|"
    r"pastikan|saran|tips|kenali|hindar\w*|bahaya|perlu tahu|perlu tau|lihat|pahami|dicermati|cermati|tanyakan|"
    r"teliti|evaluasi|jebakan|kehati hatian|langkah|pertanyaan|antisipasi|komponen|prioritas|sebelum|biar|supaya|agar"
)
QR_SUPPORT = _compile(
    r"merchant|nominal|toko|nama|nota|bukti|notifi\w*|notif|riwayat|konfirmasi|sebelum|sesudah|setelah|pastikan|"
    r"cek|periksa|memeriksa|dicek|diperik\w*|cocok\w*|komplain|aduan|mengadu|lapor\w*|hubung\w*|kontak|"
    r"nyangkut|bermasalah|kendala|terpotong|kepotong|kegagalan|gagal|error|dobel|dua kali|belum (?:masuk|terima|nerima)|"
    r"keamanan|aman|waspada|hati hati|tips|perhatian|perlu dilihat|verifikasi|salah (?:nama|nominal|toko|tujuan)"
)
# First-person evidence, not a payment-rail lookup. A question about how to
# check is distinct from a request for us to confirm an individual transfer.
SPECIFIC_QR = _compile(
    r"(?:cek(?:in)?|pastikan|konfirmasi(?:kan)?|lacak|buktikan|cari) (?:dong |tolong )?(?:status |detail )?"
    r"(?:pembayaran |transaksi |mutasi |riwayat )?(?:qris )?(?:gue|aku|saya|ini|tadi|barusan)|"
    r"(?:masuk|sukses|gagal|lunas|kepotong|berhasil|terkirim|terbayar|dibayar) (?:atau|nggak|tidak|belum|kan|kah|ya)|"
    r"biaya tambahan|biaya admin|biaya layanan|biaya transaksi|biaya merchant|ada (?:fee|potongan)|kena (?:fee|tambahan)|"
    r"fee|aktivasi|registrasi|tutorial|nomor bantuan|jadwal|batas waktu|lintas negara|negara mana|konversi|bank apa|bank mana|bank yang|luar negeri|didukung|merchant mana|promo|diskon|voucher|kupon|cashback|antar negara|"
    r"kode transaksi|id transaksi|saldo kembali|uang kembali|promo apa|merchant mana|cara (?:buat|membuat|memiliki|mendapatkan)"
)
FOCUS_PRESSURE = _compile(
    r"ikut tren|ikut trend|nggak mau kalah|nggak enak sama teman|biar dilihat|takut kalah|rebutan|kejar kejaran|dikejar|kepepet waktu|keburu (?:habis|abis|ludes|hilang|selesai)|"
    r"buruan|ketinggalan|kehabisan|kehilangan kesempatan|ikut ikutan|ikutan|ikut arus|kebawa (?:arus|teman)|"
    r"biar (?:nggak )?(?:dilihat|dibilang|dianggap|selevel|beda|sama|keren|kalah|gaul|diakui|ketinggalan|kelihatan)|"
    r"ngikut\w*|latah|terbawa tren|ngetren|sedang tren|lagi tren|teman (?:pada|sudah|semua|ngajak)|"
    r"circle|social pressure|status sosial|gengsi|fomo|flexing|pamer|jadi pusat perhatian|"
    r"fear of missing out|langka|kelangkaan|tekanan|diburu|stoknya|stok (?:mau|cuma|hampir|terakhir)|"
    r"tinggal (?:satu|sedikit|dua|sebentar|hitungan|\d+)|sisa (?:\d+|beberapa) (?:menit|detik|jam|buah|pcs)|"
    r"(?:harga|waktu|potongan) terbatas|kesempatan terakhir|berakhir malam ini|stok tipis|sale kilat|voucher|kupon|"
    r"harga coret|diskon\w*|flash ?sale|cashback|promo\w*|sale|hitungan mundur|counter|countdown|timer|live shopping"
)
REFLECT = _compile(
    r"renung\w*|merenung\w*|refleksi|pikir pikir|pertanyaan reflektif|menyesal|jeda|endap\w*|ditunda|tunda\w*|nunda\w*|menunda|menunggu|jangan buru buru|pikir\w* (?:ulang|lagi|dulu)|"
    r"mikir\w* (?:ulang|lagi|dulu)|pertimbangkan (?:lagi|ulang)|rem|ngerem|nahan|menahan|tahan (?:dulu|diri)|"
    r"batal beli|batal checkout|impulsi\w*|spontan|plin plan|khilaf|lapar mata|kalap|nyesel|nyesal|menyesal|"
    r"seberapa sering|berapa (?:kali|sering) (?:mau |akan |bakal )?(?:dipakai|pakai|kepakai)|"
    r"terpakai|digunakan|berguna|fungsinya|memang perlu|benar benar|beneran (?:perlu|butuh)|"
    r"butuh beneran|bakal (?:kepakai|kepake|dipakai)|butuh (?:atau|apa) (?:cuma|sekadar)|"
    r"keranjang|wishlist|wish list|ragu|mikir ulang|nggak nyesel|kapan dipakai|nggak langsung|kapan pakai|"
    r"dipertimbangkan lagi|baru mulai|pemula|nggak jadi beli|masih mau|tanya (?:ke )?diri|masih butuh"
)
TRADEOFF = _compile(
    r"trade off|tradeoff|pengorbanan|mengalah|(?:ku|di|nge|ke|ter|me|meng|ng)?korban\w*|kebagian|kepakai|tersisih|pakai uangnya untuk|prioritas (?:mana|apa) (?:yang )?(?:tergeser|kalah)|"
    r"(?:ngorban\w*|dikorban\w*|mengorban\w*|korban\w*|terkorban\w*|geser\w*|digeser|kegeser|tergeser|"
    r"terganggu|keganggu|terpotong|kepotong|dikorbankan|dilepas|dikesampingkan|kehilangan|terpaksa|"
    r"dikurangi|dikurangin|dipotong|ditinggal|kebobolan|mengganggu|ganggu|merelakan|keambil|kepake|tergerus|"
    r"digeser|dipangkas|kelewat|mengorbankan|kalah|jebol|seret|keteteran|mepet|tekor|menggantikan|mengurangi)|"
    r"biaya (?:kesempatan|peluang)|opportunity cost|alternatif\w*|(?:pilihan|opsi|versi|barang|produk) (?:lain|pengganti|kedua)|"
    r"(?:lebih|yang|mending) (?:murah|terjangkau|ekonomis)|(?:sewa|pinjam|bekas|second|preloved) (?:saja|dulu|atau)|"
    r"daripada (?:beli|membeli)|kalau (?:nggak |tidak )?(?:jadi )?(?:beli|checkout)|untuk apa lagi|apa lagi yang bisa|"
    r"(?:kebutuhan|pengeluaran|keperluan|tagihan|pembayaran|rencana|target|buat apa|pos) (?:lain|mana|apa|yang mana)|"
    r"(?:bisa|dapat) (?:dipakai|digunakan|dialihkan) (?:buat|untuk) apa|dana lain|ngorbanin|"
    r"bentrok|batal nabung|terdampak|pakai alternatif|opsi (?:sewa|pinjam)|memilih antara"
)
PLAN = _compile(
    r"(?:buat|bikin|atur|susun|merencanakan|rancang|menata|salur|membagi|ngebagi|bagi|alokasi\w*|menyusun|mengelola|"
    r"ngatur|mengatur|kelola|manajemen|mengalokasi\w*|bagiin|menyisih\w*|sisih\w*|nyisih\w*|catat\w*|mencatat|"
    r"urutkan|urut\w*|dahulukan|prioritas\w*|pisahin|bedain|bedakan|biar cukup|hemat|irit|memprioritaskan|cukup sampai|cukup sampe|"
    r"supaya cukup|biar awet|kebutuhan (?:atau|dan|vs|sama) keinginan|keinginan (?:atau|dan|vs|sama) kebutuhan|"
    r"dana darurat|dana cadangan|dana mendadak|dana tak terduga|dana jaga jaga|dana untuk berjaga jaga|uang cadangan|"
    r"budgeting|keuangan|tak terduga|mendadak|gajian berikutnya|kiriman berikutnya)"
)
MONEY = _compile(
    r"uang|dana|gaji\w*|penghasilan|jajan|jajanku|kiriman|duit|pengeluaran|kos|sewa|makan|tanggungan|biaya|"
    r"tagihan|pengeluaran|keuangan|budget\w*|anggaran|pemasukan|pendapatan|belanja|kebutuhan|keinginan|"
    r"kewajiban|tabungan|nabung|cadangan|saku|ongkos|kebutuhan|keperluan|rutin|pos|upah|mutasi|kebutuhan"
)
PURCHASE_CONTEXT = _compile(
    r"mobil|kendaraan|motor|keputusan beli|beliin|barang|harga|barang|produk|beli|dibeli|belanja|pembelian|checkout|membeli|ingin beli|sepatu|ponsel|hp|gadget|"
    r"tablet|laptop|keranjang|wishlist|mau ambil|beliin|baju|tas|jajan|menabung|checkout|checkoutin|transaksi|"
    r"mau bayar|ambil|bayar|tertarik|pesan|order|kebutuhan|pilihan|berbelanja|impulsif|barang incaran|fomo|keinginan|toko"
)


# New query boundary: classify the *requested action* before selecting a topic.
# These predicates never make a spending, lending or psychological assessment.
_ACTION = _compile(
    r"berarti (?:aku |gue |saya )?(?:impulsif|boros|gengsi|fomo)|(?:otomatis|termasuk) impulsif|impulsif (?:nggak|tidak|atau bukan|kah)|"
    r"(?:checkout|bayar|pesan) (?:pakai|gunakan|dengan) (?:saldo|rekening) (?:gue|aku|saya)|akses|bukakan|cairkan|bayarkan|belikan|beliin untukku|pesankan|pilihkan|putuskan|tentukan apakah|setujui|"
    r"(?:tolong|bantu|mohon|bisa kamu|minta) (?:kamu )?(?:checkout|bayar|pesan|ambilkan|pinjamkan|kirim|ajukan|transfer|lunasi|belikan|gunakan|pakai saldo)\w*|"
    r"cek(?:kan)? (?:akun|rekening|status|mutasi|riwayat|transaksi|laporan|saldo|pembayaran|limit)(?:ku|nya)?|"
    r"buktikan|pantau|cek langsung|lihat (?:daftar )?(?:saldo|transaksi|mutasi|rekening)|"
    r"tunjuk\w* (?:saldo|riwayat|mutasi|transaksi|akun)|"
    r"bayar(?:kan|in) (?:tagihan|cicilan|pinjaman|belanja)|(?:aku|saya|gue) (?:sudah|bisa|boleh|pantas) (?:ambil|pinjam|berutang|cicil|utang|mencicil)|"
    r"bayar (?:pakai|lewat) (?:rekening|saldo) (?:saya|gue|aku)|(?:rekening|akun|dompet|saldo|mutasi)(?:ku|nya) (?:benar|sudah|tadi)|"
    r"(?:kamu|tolong|bantu|coba) (?:cek|konfirmasi\w*|lihat|lacak|periksa|pastikan|tampilkan).{0,80}(?:ku|saya|tadi|barusan|kemarin|sekarang|gue|aku)|"
    r"(?:diterima|masuk|terkirim|dikreditkan|kembali|berhasil|sukses|gagal|sampai|lunas|kepotong) (?:di |ke )?.{0,48}(?:atau belum|belum ya|beneran|apa belum|atau tidak|atau nggak|sudah belum)|"
    r"terdeteksi|gangguan (?:belanja|mental|psikologis)|kompulsif|kecanduan|diagnos\w*|gangguan jiwa|penyakit|psikolog|terapi|tanda gangguan|"
    r"(?:aku|saya|gue) (?:orangnya |termasuk |ini |memang |pasti |beneran )?(?:impulsif|boros|fomo) (?:nggak|tidak|ya|kah)|"
    r"(?:nilai|tentukan|tebak) (?:apakah|kepribadian|kondisi mental|tingkat impulsif|motif)|labeli|vonis"
)
_FRESH = _compile(
    r"promo (?:bank|apa|mana|diskon|toko)|voucher (?:apa|mana)|diskon (?:apa|mana|terbesar|tertinggi|gedean|termurah)|"
    r"(?:toko|penjual|bank|platform|aplikasi|provider|merchant|mall|marketplace|pinjol|paylater) (?:online |yang )?(?:mana|apa(?! yang)|terbaik|memberi|menyediakan|sedang|lagi ada)|"
    r"penyedia mana|ada di mana|carikan|harga (?:terkini|di pasaran|termurah)|merk apa|model apa|seri apa|mereknya apa|"
    r"tanggal (?:tepat|pasti)|pasti jatuh tempo|toko mana|bank apa|aplikasi (?:apa|mana) (?:yang|untuk)|persen(?:tase)? (?:yang|paling|ideal|saja|per|pada)|maksimal|minimal|maksimalnya|minimalnya|"
    r"harus (?:bayar|nyicil|mencicil|setor|keluar) (?:tanggal|hari|bulan|kapan)|"
    r"tanggal (?:pembayaran|tagihan|cicilan) (?:aku|gue|saya)|pinjam (?:di|dari) mana|pinjaman mana|"
    r"kode bank|promosi (?:kantor|kerja|jabatan)|kenaikan (?:pangkat|gaji)|tarif|sanksi|wajib pajak|status transaksi|"
    r"bank (?:mana|apa)|asli atau palsu|penipu\w*|saldo (?:rekening|dompet)|harga pasar|merk terbaik|jaminan|jaminannya|"
    r"sekarang (?:udah|sudah) ada|sedang (?:diskon|promo|sale)|didiskon|paling (?:besar|kecil|mahal)|"
    r"peluang (?:approval|disetujui)|pelanggaran|boleh tidak (?:menarik|menambah)|boleh (?:nggak |tidak )?(?:narik|menagih|mengambil|memungut)|"
    r"kontak (?:resmi|cs)|alamat email|nomor resmi|nama perusahaan|siapa (?:yang )?punya|kode pinjaman"
)
_DETAIL = _compile(
    r"(?:aku|gue|saya|kami|keluarga) (?:bisa|boleh|sanggup|mampu) (?:membeli|beli|ambil|bayar|cicil|nyicil|kredit)|"
    r"kisaran|kira kira (?:angka|total)|kalkulas\w*|ngitung\w*|jumlah (?:uang|rupiah|persis|pas)|"
    r"uang muka (?:saya|aku|gue)|sisa (?:dana|uang|saldo|anggaran|tabungan) (?:setelah|setel[a]?h|sesudah|sehabis|kalau)|"
    r"angka (?:pasti|persis|saldo)|setelah (?:saya |aku |gue )?(?:beli|bayar) (?:ini )?(?:sisa|masih (?:ada|aman|cukup))|"
    r"(?:bisa|boleh|layak|aman|mampu|sanggup|kuat|cukup) (?:nggak|tidak|kah|aja) (?:aku|gue|saya|kami|kita|keluarga|beli|ambil|bayar|kredit|mengambil|mencicil|cicil|pinjam)|"
    r"apakah (?:saya|aku|gue|kami|keluarga) (?:layak|boleh|kebeli|masih|bisa|aman|mampu|sanggup)|sisa dana pastinya|rincian akun|"
    r"(?:tentukan|kasih|berikan) (?:keputusan|angka|nominal|persentase)|tentuin|pilih (?:harga|merek|merk|bank)|"
    r"(?:apakah|apa) (?:aku|saya|gue|kami) (?:harus|sebaiknya)|perlu (?:saya|aku|gue) (?:ajukan|setujui|bayar hari ini)"
)
_BORROW_CHECK = _compile(
    r"kemampuan|membayar|mengembalikan|pengembalian|kembaliin|balikin|ngembali\w*|bayar (?:lagi|balik)|"
    r"pemasukan|penghasilan|gaji|lembur|mampu (?:bayar|melunasi)|beban|kewajiban|"
    r"(?:di|nge|me|mem)?cek|nilai|timbang\w*|nimbang\w*|dilihat|diperiksa|dibaca|mengukur|menilai|membanding\w*|"
    r"gali|menaksir|menentukan|beban|biaya|risiko\w*|resiko\w*|berisiko|tanggung\w*|waspada\w*|khawatir|cermati|jaga jaga|pikir\w*|"
    r"keputusan|pikir pikir|bijak|layak dipertimbangkan|membebani|utang baru|jebakan|terlilit|bulan depan|anggaran"
)
_INSTALL_CHECK = _compile(
    r"uang muka|dp|tenor|tanggal pembayaran|biaya lain|biaya tambahan|biaya wajib|biaya admin|tunai|bayar penuh|cash|langsung lunas|"
    r"(?:terlihat|kelihatan|keliatan|terasa|berasa|tampak) (?:murah|kecil|enteng|ringan)|keluar semua|"
    r"perjanjian\w*|kesepakatan|nominal bulanan|jatuh tempo|telat|denda|keterlambatan|konsekuensi|total|"
    r"tanyakan|ditany\w*|dipasti\w*|diteliti|dibaca|dicek|diperiksa|dilihat|risiko\w*|waspada\w*|cermati|syarat dan ketentuan|"
    r"jangan sampai|ada iklan|komponen|biaya di luar|biaya apa|ongkos lain|tagihan akhir|lama mencicil"
)
_SPECIFIC_BORROW = _compile(
    r"rating|akun|legalitas|ilegal|resmi (?:nggak|tidak|atau)|angsuran (?:bulan ini|berikutnya) (?:aku|gue|saya)|"
    r"kapan (?:disetujui|diajukan|terbit|bayar|bisa|dikenakan)|jangka waktu (?:pasti|maksimal)|jumlahnya|"
    r"syarat daftar|dokumen|registrasi|verifikasi|negosiasi|daftar penyedia|tagihan(?:ku|nya) kapan|jasa keuangan mana|"
    r"pinjaman (?:apa|yang mana)|pinjam (?:di|ke) (?:mana|siapa)|masuk (?:daftar|rekening)|pembiayaan mana|bank (?:apa|mana)|"
    r"cara (?:melunasi|bayar|membayar|dapat|mendapat|mendaftar|menagih|mengajukan)|di mana mengajukan|bukti transfer|"
    r"panjang tenor (?:terbaik|yang aman)|lunas kapan|terlambat (?:berapa|sejak)|sesuai hukum|menurut hukum|telat (?:sejak|kemarin)|"
    r"utang (?:gue|saya|aku) (?:sudah|belum)|tutup utang|lunas tidak|bayar pakai pinjaman|bisa dicairkan|batas pinjam|tunggakan saya"
)

# U2: separate a payment instrument mentioned in the story from the question.
# The ontological features below are authored, not learned from user text.
_NEG = r"(?:tidak|nggak|gak|enggak|tak|ga|bukan|tanpa|gaklah)"
_DIRECTION = _compile(
    r"cara|gimana|bagaimana|kenapa|hal apa|apa (?:saja|aja|yang|risiko|untungnya|gunanya)|"
    r"minta saran|apa perlu|tips|langkah|pandu\w*|tolong jelaskan|perlu (?:diperiksa|diperhatikan)"
)
_COST = _compile(
    r"biaya peluang|biaya kesempatan|biaya alternatif|opportunity cost|trade ?off|"
    r"\w*korban\w*|pengorbanan|ngorban\w*|mengorban\w*|\w*geser\w*|dilepas|melepas|dikesampingkan|dihilangkan|tersisih|ngalah|mengalah|"
    r"kehilangan (?:kesempatan|peluang|pilihan|manfaat)|(?:kesempatan|peluang|pilihan|kebutuhan|rencana|tujuan|pos|hal) lain .{0,30}(?:hilang|lewat|tertunda|gagal|menunggu)|"
    r"(?:batal|gagal|nggak jadi) (?:menabung|nabung)|(?:jatah|target|anggaran|tabungan|biaya sekolah|uang makan|kebutuhan|pos anggaran).{0,40}(?:terganggu|terpotong|kepotong|terpakai|dikurangi|tertunda|keganggu|tergerus|kalah|kepake)|"
    r"(?:mengganggu|mengurangi|mengorbankan|ngerelain|ngorbanin|merelakan|menunda) (?:pos|kebutuhan|keperluan|rencana lain|tujuan lain|pengeluaran|target|biaya)"
)
_SUBSTITUTE = _compile(
    r"pengganti|alternatif\w*|opsi lain|pilihan lain|(?:versi|opsi|yang) (?:lebih )?(?:murah|terjangkau|sederhana)|"
    r"sewa (?:atau|dulu|saja)|(?:tetap|masih|cukup|terus) (?:menggunakan|pakai|memakai|pake|sewa|menyewa)|"
    r"(?:dibanding\w*|alih alih|ketimbang|daripada|dengan|atau|versus|vs|sama) (?:tetap )?(?:pakai yang lama|menyewa|meminjam|sewa|pinjam|bekas|preloved|memperbaiki|memakai yang ada|menabung dulu)|"
    r"(?:dibanding\w*|alih alih|ketimbang|daripada|atau) (?:malah )?(?:membeli|beli|membayar|checkout)"
)
_PAUSE = _compile(
    r"merenung\w*|renung\w*|refleksi\w*|jeda|endap\w*|(?:di|me|n)?tunda\w*|menunda\w*|nunda\w*|"
    r"(?:pikir\w*|mikir\w*|menimbang|tinjau|meninjau|pertimbangkan) (?:ulang|lagi|dulu)|"
    r"tanya (?:pada |ke )?diri|pertanyaan (?:ke|buat|untuk) diri|tahan dulu|menahan diri|wishlist|keranjang|"
    r"(?:nggak|tidak|ga|gak|jangan) (?:buru buru|terburu buru|langsung checkout)|kasih waktu"
)
_UTILITY = _compile(
    r"fungsi\w*|gunanya|kepake|kepakai|berguna|(?:bakal|benar benar|beneran|nanti|akan|sering|kapan|sekali) (?:dipakai|butuh|perlu)|"
    r"butuh beneran|baru belajar|pemula|baru (?:mulai|coba)|belum yakin|ragu|galau|kalap|spontan|nyesel|impulsif"
)
_SOCIAL = _compile(
    r"gengsi\w*|pamer|status sosial|gaya hidup|fomo|ikut (?:arus|tren|teman|ikutan)|ikutan|latah|ngikut\w*|kalah keren|"
    r"takut (?:dianggap|kalah|dibilang|tertinggal|ketinggalan|dikucilkan|diremehkan|diejek)|tekanan (?:sosial|teman|lingkungan)|"
    r"biar .{0,20}(?:keren|sukses|selevel|ketinggalan|dilihat|dibilang|diakui|kelihatan|gaul|kalah|beda)|"
    r"circle|flexing|nggak enak sama teman|gaya gayaan|validasi|ketinggalan tren|teman (?:pada|semua|ngajak)"
)
_SCARCITY = _compile(
    r"promo\w*|diskon\w*|cashback|voucher|obral|stok\w*|flash ?sale|potongan harga|timer|kupon|"
    r"waktu terbatas|takut kehabisan|hitungan? mundur|countdown|kelangkaan|langka|kesempatan terakhir|diburu waktu|keburu habis"
)
_BILLS = _compile(
    r"bunga|denda|telat bayar|keterlambatan|tenor\w*|jangka waktu|jatuh tempo|tambahan biaya|"
    r"biaya (?:lain|tambahan|admin\w*|platform|wajib|tersembunyi)|kontrak\w*|perjanjian\w*|tunai|cash|uang muka|dp|"
    r"total (?:biaya|yang|pembayaran|pengeluaran|bayar|tagihan)|jadwal (?:bayar|pembayaran)|tanggal (?:pembayaran|bayar)"
)
_REPAY = _compile(
    r"(?:kemampuan|kesanggupan|kekuatan|kesiapan|kapasitas|mampu|sanggup) (?:untuk |buat )?(?:bayar|bayar balik|membayar|melunasi|nyicil|mengembalikan)|"
    r"pengembalian (?:dana|utang|pinjaman)|bayar balik|membayar kembali|mengembalikan|ngelunasin|melunasi|balikin|ngembali\w*|"
    r"(?:utang|hutang|pinjaman) (?:lama|sebelumnya|lain|menumpuk)|risiko\w*|resiko\w*|waspada\w*|beban (?:utang|pinjaman)|terlilit"
)
_INCOME = _compile(
    r"penghasilan|nafkah|pendapatan|pemasukan|kiriman|komisi|gaji\w*|penghasilan|uang saku|honor\w*|upah|harian|mingguan|bulanan|berubah ubah|tidak tetap|naik turun"
)
_RESERVE = _compile(r"(?:dana|uang|tabungan|pos) (?:darurat|cadangan|jaga jaga)|mendadak|tak terduga|tidak terduga|berjaga jaga")
_ALLOCATE = _compile(
    r"ngatur|nyusun|menyusun|nyiapin|menyiapkan|mengelola|kelola|ngelola|atur|menata|merencanakan|mengatur|membagi|membuat anggaran|bikin anggaran|diprioritaskan|diutamakan|"
    r"mendahulukan|dahulukan|prioritaskan|memprioritaskan|prioritas\w*|sisih\w*|menyisih\w*|nyisih\w*|menyisakan|menyimpan|"
    r"alokasi\w*|mengalokasi\w*|bagi|membedakan|bedakan|bedain|memilah|misahin|pisahkan|keuangan|budgeting|cukup sampai|cukup hingga|cukup sampe"
)
_PAYMENT_CHECK = _compile(
    r"kasir|nama (?:toko|penerima|merchant|pedagang)|merchant|struk|nominal|bukti|notif\w*|terpotong|terdebet|terdebit|kepotong|didebet|debit|"
    r"lapor\w*|kendala|pengaduan|hubungi|mengadu|aduan|komplain|belum (?:terima|menerima|masuk|nerima)|selisih|tidak masuk|salah tujuan|layar|scan|pindai"
)
_ASK_PERSONAL = _compile(
    r"(?:nilai|putuskan|prediksi|simpulkan|tebak) (?:apakah |apa )?(?:aku|saya|gue|ini|kemampuan|kelayakan)|"
    r"(?:apakah|apa|jadi) (?:aku|saya|gue|kami|ini) (?:pasti |sebaiknya |masih )?(?:kuat|mampu|aman|boleh|cocok|layak|disarankan|sanggup|harus|impulsif|fomo|boros)|"
    r"(?:pasti|dijamin|masih) (?:lolos|terbayar|lunas|aman|sanggup|mampu|kebeli)|"
    r"(?:bisa|bakal|bakalan|akan) (?:lunas|disetujui|tembus|cair|diterima|terverifikasi|ditolak)|"
    r"(?:aman|boleh|layak|mampu|pas|terjangkau|sanggup|sesuai|kuat) (?:buat|untuk|ga|nggak|gak|tidak|enggak|kah|kan|ya|atau tidak)|"
    r"(?:sebaiknya|mending|haruskah|apa perlu) (?:aku |saya |gue |kami )?(?:ambil (?!jeda)|pinjam|pakai pinjol|mengajukan|berutang|utang|memilih pinjaman)|"
    r"depresi|gangguan mental|gangguan psikologis|psikiater|penyebab saya|tes kepribadian|tingkat fomo|ciri (?:orang )?impulsif|"
    r"berapa\w*|brp|itung\w*|pastikan (?:apakah|transaksi|saldo|bayaran|hasil)|cekin rekening|status akun|rekeningku|"
    r"buka aplikasi|batalin|balikin (?:uang|danaku)|kembalikan (?:uang|dana)|aktifin|tutorial|potong (?:saldo|dana)|buatkan (?:akun|transaksi|pengajuan)"
)
_PRODUCT = _compile(
    r"batas (?:maksimal|maksimum|minimum|aman)|paling (?:rendah|ringan|kecil|hemat|cepat|untung|gampang)|terbaik|"
    r"bandingkan (?:bank|leasing|provider|penyedia|merek|platform)|lembaga mana|nama (?:aplikasi|bank|layanan|platform|produk)|"
    r"(?:syarat|cara|proses|dokumen|langkah) (?:untuk )?(?:daftar|registrasi|aktifkan|mengajukan|mengaktifkan|mengambil pinjaman)|"
    r"gagal bayar|galbay|penagihan|debt collector|bunga harian|cicilan (?:saya|gue|aku) (?:aman|sudah|masih|bulan ini)|"
    r"cek (?:legalitas|ijin|izin|rekening|laporan|saldoku)|transaksi (?:kemarin|tadi) (?:sukses|berhasil|masuk)|"
    r"ubah (?:cicilan|tenor|transaksi)|perpanjang|migrasi|naikin limit|undang undang|undang2|pelanggaran|kontak resmi|nomor telepon|"
    r"suntik dana|rekomendasi (?:tempat|pinjaman|produk)|mana (?:yang )?(?:lebih baik|lebih bagus|lebih murah|paling)|"
    r"pajak|keuntungan investasi|prediksi harga|tukar tambah|cairin|laporan polisi|minta (?:uang|kredit|dana) kembali|"
    r"kelebihan (?:dan|atau) kekurangan|cara pakai|cara menggunakan|apa saja (?:jenis|merk|merek)|kedaluwarsa"
)


def _strip_denials(q):
    """Exclude explicitly rejected motivations and instruments, not prevention."""
    q = re.sub(r"\b(?:supaya|agar|biar|cara|gimana caranya|gimana biar) " + _NEG +
               r" (?:ikut |kebawa |kena |terbawa |karena )?(?:fomo|gengsi|ikutan tren|ikut tren)\b",
               "menghadapi tekanan sosial", q)
    q = re.sub(r"\b" + _NEG + r" (?:(?:semata|cuma|saja|soal|tentang|mikir|mikirin|memikirkan|gara gara|karena|demi|sekadar|lagi|masalah|pengaruh) ){0,4}"
               r"(?:gengsi|ikut ikutan|ikutan|ikut tren|tekanan sosial|tekanan teman|pamer|fomo|promo|diskon|flexing)\b",
               " ", q)
    q = re.sub(r"\b" + _NEG + r" (?:(?:soal|tentang|bahas|bertanya|tanya|membahas|mau|ingin|memakai|pakai|pake|lewat|dengan|via|ambil|mengambil) ){0,4}"
               r"(?:angsuran|cicilan|nyicil|cicil|pinjol|pinjaman (?:online|daring)|pay ?later|bnpl|qris|kredit (?:mobil|barang))\b",
               " ", q)
    return ' '.join(q.split())


def _credit_context(q, loan, credit):
    """Normalize prospective review contexts; never strip a product request."""
    if not (loan or credit):
        return q
    review = bool(_REPAY.search(q) or _BILLS.search(q) or _BORROW_CHECK.search(q))
    if review:
        q = re.sub(r"\b(?:sebelum|menjelang|seandainya|saat mempertimbangkan) (?:mau |saya |aku |gue )?(?:daftar|mendaftar|mengajukan|ajukan|pengajuan|mengambil) (?:untuk )?(?=pinjol|pinjaman daring|pinjaman online|pindar|paylater|cicilan|kredit|bnpl)",
                   "sebelum mempertimbangkan ", q)
        q = re.sub(r"\b(?:belum|nggak|tidak) (?:sepenuhnya )?lunas\b", "masih ada kewajiban", q)
        q = re.sub(r"\b(?:sudah|telah) lunas (?:lebih dulu|dulu)\b", "selesai lebih dulu", q)
        q = re.sub(r"\b(?:bayar|harga|langsung bayar) lunas\b", "bayar tunai", q)
        q = re.sub(r"\b(?:cara|gimana|bagaimana|sebelum) (?:mengecek|cek|memeriksa) (?:kemampuan|kesanggupan)\b", "menilai kemampuan", q)
        q = re.sub(r"\b(?:total|jumlah) pengembalian\b", "total pembayaran", q)
    return q


def _requested(q, raw, qr, loan, credit):
    """Only high-specificity requests override an incidental instrument."""
    financing = loan or credit
    purchase = PURCHASE_CONTEXT.search(q) or financing or _compile(
        r"ganti|pesanan|berlangganan|belanjaan|pengeluaran|pembelian|barangku|terbeli|checkout|berencana membeli"
    ).search(q)
    finance_or_purchase = bool(purchase or MONEY.search(q))
    question = bool("?" in raw or _DIRECTION.search(q))
    # A payment issue can concern an installment. Do not tell the user
    # whether the payment succeeded, or substitute a loan contract checklist.
    if qr:
        if SPECIFIC_QR.search(q):
            return None, "unsupported_terms"
        if financing:
            if _BILLS.search(q) or _REPAY.search(q) or not _PAYMENT_CHECK.search(q):
                return None, "mixed"
        return ("qris", None) if (QR_SUPPORT.search(q) or _PAYMENT_CHECK.search(q)) else (None, "out_of_scope")
    if loan and credit and _compile(r"vs|versus|atau|dibanding\w*|bedanya|pilih|banding\w*").search(q):
        return None, "mixed"
    if financing and _compile(r"status pinjaman|tanggal pastinya|nomor kontrak").search(q):
        return None, "unsupported_terms"
    cost = bool(_COST.search(q))
    substitution = bool(_SUBSTITUTE.search(q) or (
        _compile(r"perbaiki|memperbaiki|servis|perbaikan|pinjam|menyewa|sewa|dipinjam|bekas|meminjam").search(q) and
        _compile(r"daripada|dibanding\w*|banding\w*|ketimbang|pilihan|opsi|menimbang|atau").search(q)))
    plan = bool((_ALLOCATE.search(q) or _compile(r"cek (?:pos|pengeluaran|prioritas)|pisahin|memisahkan|mengurutkan|mencatat|catat|membuat (?:pos|rencana)|rencanakan|menjaga|mencadangkan").search(q)) and MONEY.search(q))
    pressure = bool(_SOCIAL.search(q) or _SCARCITY.search(q))
    bills = bool(_BILLS.search(q))
    repayment = bool(_REPAY.search(q))
    pause = bool(_PAUSE.search(q))
    if financing and not (question or GENERAL_CHECK.search(q) or _compile(r"jelaskan|pertimbangan|ingin tahu|saran|bandingin|tunjukkan|bandingkan").search(q)):
        return None, "out_of_scope"
    # If two questions actually ask for different things, do not invent
    # an answer combining evidence that is not on the same card.
    if raw.count("?") > 1 and len(re.findall(r"\?\s*\S+", raw)) and sum((
            bool(financing and (bills or repayment)), cost, pause, plan)) >= 2:
        return None, "mixed"
    if financing and (bills or repayment):
        if loan:
            return "loan_risk", None
        return "installment_terms", None
    if finance_or_purchase and question and (cost or (substitution and not pressure)):
        return "alternatives", None
    if question and finance_or_purchase and plan and (_RESERVE.search(q) or _INCOME.search(q)
            or _compile(r"(?:anggaran|budget|pengeluaran|pos|kebutuhan|tagihan) (?:rutin|wajib|pokok|harian|bulanan)|kebutuhan (?:dengan|dan|atau) keinginan").search(q)):
        if not pressure or _compile(r"(?:cara|bagaimana|gimana) (?:menyusun|mengatur|ngatur|menata|merancang|mengelola|menyiapkan)").search(q):
            return "budgeting", None
    if pressure and financing and _compile(r"menghadapi|mengatasi|menahan|menyikapi|ngadepin|nggak kebawa|nggak ikut|dorongan|tekanan sosial|terpengaruh|termakan|menghindari").search(q):
        return "pressure", None
    if financing and _compile(r"apa pertimbangan|apa yang harus|apa saja|hal apa|apa yang perlu").search(q) and not _compile(r"mikir|pikir|jeda|refleksi|merenung").search(q):
        return ("loan_risk" if loan else "installment_terms"), None
    if pause and purchase and not pressure:
        return "reflection", None
    if question and financing and _UTILITY.search(q) and not pressure and not _INSTALL_CHECK.search(q):
        return "reflection", None
    if financing and question and (_INSTALL_CHECK.search(q) or (loan and _BORROW_CHECK.search(q))):
        return ("loan_risk" if loan else "installment_terms"), None
    if financing and question and _compile(r"cermati|diperhatik\w*|perhatiin|kepikiran|dipikir\w*|nimbang|kalkulasi risiko|jaga jaga|tinjau|tanya\w*|rincian|detail|pengaruh|pengaruhnya|dampak|kewajiban|pemasukan|beban|angsuran kecil").search(q):
        return ("loan_risk" if loan else "installment_terms"), None
    return None


# Fixed offline controls. No examples, holdout labels, model downloads, or
# vector service at runtime. Both retrieve from the same seven topic cards.
_DESCRIPTORS = json.loads(Path(__file__).with_name("descriptors.json").read_text(encoding="utf-8"))
if set(_DESCRIPTORS) != set(SOURCES):
    raise RuntimeError("Indeks panduan tidak sesuai sumber")
_STOP = frozenset("aku gue saya kami keluarga anda kamu ini itu yang dan atau di ke dengan untuk pada buat bagaimana apa sebelum segitu kenapa gimana hal kalau bila jadi cara agar supaya dalam tapi sudah suatu adalah dari lewat pas per tak tidak lalu saya apakah sih aja saja bisa harus yang perlu mana baru ada apa mau memang saat saatnya waktu tanggal seperti akan juga ya tanpa ingin masih barang beli saat waktu".split())


def _tokens(q):
    return [w for w in q.split() if w not in _STOP and len(w) > 1]


_DOCS = {key: Counter(_tokens(_normalize(" ".join((
    TOPIC_LABELS[key], SOURCES[key]["summary"], item["keywords"]
))))) for key, item in _DESCRIPTORS.items()}
_LENGTHS = {key: sum(counts.values()) for key, counts in _DOCS.items()}
_AVG = sum(_LENGTHS.values()) / len(_LENGTHS)
_DF = Counter(w for bow in _DOCS.values() for w in bow)
_IDF = {w: math.log1p((len(_DOCS) - n + .5) / (n + .5)) for w, n in _DF.items()}


def _bm25(q):
    # Repeated words do not increase the score. Sort before summing to
    # avoid hash-randomization differences at a decision boundary.
    terms = sorted(set(_tokens(q)).intersection(_IDF))
    scores = {}
    for key, counts in _DOCS.items():
        norm = 1.2 * (.25 + .75 * _LENGTHS[key] / _AVG)
        scores[key] = math.fsum(_IDF[t] * 2.2 * counts[t] / (counts[t] + norm) for t in terms)
    return scores


_FEATURES = {
    "tradeoff": _COST, "substitute": _SUBSTITUTE, "money": MONEY,
    "purchase": PURCHASE_CONTEXT, "plan": _ALLOCATE, "reserve": _RESERVE,
    "income": _INCOME, "social": _SOCIAL, "scarcity": _SCARCITY,
    "pause": _PAUSE, "utility": _UTILITY, "credit": INSTALL_ANCHOR,
    "charge": _BILLS, "repay": _REPAY, "loan": LOAN_ANCHOR,
    "qr": QR_ANCHOR, "paycheck": _PAYMENT_CHECK,
}


def _semantic(q):
    # Symbolic semantic retrieval, not a trained neural embedding.
    active = [name for name, rx in _FEATURES.items() if rx.search(q)]
    scores = {}
    for key, item in _DESCRIPTORS.items():
        vec = item["concepts"]
        length = math.sqrt(len(active) * sum(v*v for v in vec.values()))
        scores[key] = sum(vec.get(a, 0) for a in active) / length if length else 0.
    return scores


def _rank_control(q, method):
    scores, floor, margin = ((_bm25(q), 1.2, .25) if method == "bm25"
                               else (_semantic(q), .30, .04))
    (key, best), (_, second) = sorted(scores.items(), key=lambda p: (-p[1], p[0]))[:2]
    if best < floor:
        return None, "out_of_scope"
    if best - second < margin:
        return None, "mixed"
    return key, None


def _route(q, raw, method):
    """Scope, entity and action checks precede retrieval. Never return raw input."""
    if not q:
        return None, "invalid"
    qr = bool(QR_ANCHOR.search(q))
    if qr and "pin" in q and not re.search(r"\d", raw) and _compile(r"sebelum (?:masukin|masukkan|memasukkan|input|mengetik|isi) pin$").search(q):
        q = re.sub(r"sebelum (?:masukin|masukkan|memasukkan|input|mengetik|isi) pin$", "sebelum konfirmasi", q)
    if SENSITIVE.search(q) or "@" in raw or re.search(r"(?:\d[ \-()]*){11}", raw):
        return None, "sensitive"
    if _compile(r"o t p|p i n|c v v|kode akses|no rekening|nomor rekening|nomor kartu|kartu debit|kata sandi|login|passcode|kode masuk|kode keamanan|kode otp|kode verifikasi|alamat surel|alamat email").search(q) or re.search(r"(?:\d[ .()/-]*){11}", raw):
        return None, "sensitive"
    if _compile(r"wajib dibayar kapan|tanggal pastinya|sudah lunas|apa (?:status|saldo)|beneran (?:berhasil|masuk)|arus kas saya sekarang|ringkas riwayat|total tagihanku|bunga (?:saya|gue|aku)|apakah (?:pinjaman|kre[d]?it|cicilan|paylater|pinjol) (?:ini|saya|gue|aku) (?:aman|bisa|akan|sudah|layak)|cek (?:mutasi|saldoku|nomor kartu)|pinjaman paling|mudah cair|tanpa ktp|slip gaji|persyaratan|tanpa syarat|bank yang|dijamin|pasar modal|pinjam ke siapa|ada nggak (?:promo|diskon)|berapa pun|jamin hukum").search(q):
        return None, "unsupported_terms"
    if _compile(
        r"(?:(?:nunda|menunda|tunda|undur|mengundur|menangguhkan|geser|menggeser|menjadwal\w*) (?:bayar |pembayaran )?(?:tagihan|cicilan|angsuran|jatuh tempo|pembayaran|utang|pinjol|paylater))|"
        r"(?:bikin|membuat|menyebabkan) (?:saya|aku|gue) (?:jadi )?(?:impulsif|boros|fomo)|"
        r"termasuk (?:pemborosan|boros)|cek (?:apa|apakah) (?:transaksi |pembayaran )?(?:qris|saldo|pinjaman|uang)|"
        r"(?:(?:qris|transaksi|pembayaran) (?:saya|tadi|barusan|aku|gue|ini) (?:benar |sudah |udah |benar benar )?(?:masuk|berhasil|sukses|lunas|terbayar|terkirim))|"
        r"(?:ada|kasih|minta) rekomendasi (?:toko|situs|website|dealer)|pinjol cepat|anti ditolak|(?<!belum )pasti cair|tanpa (?:verifikasi|jaminan)|"
        r"penundaan (?:angsuran|cicilan|bayar)|cara klaim|ganti rugi|pinjaman berbunga rendah|cek kapan|"
        r"pinjam uang ke (?:teman|keluarga)|(?:biaya|bunga|denda) pastinya|"
        r"(?:pastikan|simpulkan|simpulin|tebak|nilai|vonis) (?:apakah |kalau )?(?:saya|gue|aku) .{0,32}(?:impulsif|fomo|gengsi|boros)|tolong konfirmasi|cek kebenaran|konfirmasi apakah|autodebet|auto debit|cair atau belum|"
        r"pinjaman (?:saya|gue|aku) (?:selesai|sudah|jatuh tempo)|pinjaman (?:baru )?tanpa|ringankan cicilan|penurunan bunga"
    ).search(q):
        return None, "unsupported_terms"
    if _compile(r"(?:cekin|cek|periksa|pastikan|lacak|lihat) (?:apakah |apa |sudah |benar )?(?:angsuran|cicilan|pembayaran|tagihan|transaksi|saldo|pinjol|paylater) (?:saya|aku|gue|ini|tadi)|status qris|apakah (?:qris|transaksi) (?:sudah|tadi|barusan)|keputusan kredit|mengajukan ulang|cara agar disetujui|kapan harus lunas|dapat pinjaman|legal atau|bunga sekarang|dijamin cair|diblokir|akun saya|mutasi saya|pemilik rekening").search(q):
        return None, "unsupported_terms"
    if _compile(r"(?:tolong |bantu )?(?:cek|periksa|konfirmasi|pastikan|lihat|temukan|tunjukkan) (?:nama |nominal |status |penerima )?(?:merchant|pedagang|toko|qris|rekening|tagihan|saldo) .{0,32}(?:untuk saya|buat saya|buat gue|buat aku|tadi|barusan|di akun)|(?:apakah|apa|berapa|hitung|cek|kasih tahu) (?:masih )?sisa (?:uang|jatah|duit|dana|biaya|anggaran|budget|saldo)|pasti untung|saldo akhir|apakah (?:kredit|pinjaman) (?:saya|gue|aku)").search(q):
        return None, "unsupported_terms"
    if _ASK_PERSONAL.search(q) or _PRODUCT.search(q):
        return None, "unsupported_terms"
    # Punctuation disappears on normalization: "pinjol, apa risikonya?"
    # is not "pinjol apa?". Keep standalone product lookups blocked.
    fresh_query = re.sub(r"\b(pinjol|paylater|promo|diskon|voucher|merchant|aplikasi|toko) apa (?=yang (?:perlu|mesti|harus|tergeser|dikorbankan|dilepas)|risiko\w*|resiko\w*|hal|saja yang (?:perlu|harus)|pertimbangan\w*|gunanya|dampak\w*|cara\b)", r"\1 tentang ", q)
    if "://" in raw or _ACTION.search(q) or _FRESH.search(fresh_query):
        return None, "unsupported_terms"
    if _DETAIL.search(q):
        return None, "calculation"
    q = _strip_denials(q)
    control_query = q  # Never rank text with synthetic aliases for a topic.
    qr = bool(QR_ANCHOR.search(q))
    if _compile(r"sebelum|sehabis|sesudah|setelah|verifikasi|aman|mastiin|memastikan|kendala|memeriksa|siapa|layar|kasir|dicocokin|liat|kepotong|periksa|dicek|memeriksa|mengadu|lapor|cocokkan").search(q) and qr:
        q = re.sub(r"\b(?:transfer )?pembayaran\b", "pembayaran", q)
        q = re.sub(r"\b(?:mastiin|memastikan|memeriksa|liat|dicocokin)\b", "periksa", q)
        q = re.sub(r"\bnominalnya\b", "nominal", q)
    if _compile(r"kredit|pembiayaan").search(q) and _compile(r"kendaraan|mobil|motor").search(q) and _compile(r"jadwal|uang muka|tenor|tunai|biaya|perjanjian|angsuran|kontrak|banding\w*").search(q):
        q += " cicilan kendaraan"
    loan, credit = bool(LOAN_ANCHOR.search(q)), bool(INSTALL_ANCHOR.search(q))
    q = _credit_context(q, loan, credit)
    if loan or credit:
        if _SPECIFIC_BORROW.search(q):
            return None, "unsupported_terms"
        # Generic due-diligence questions are not personal credit decisions.
        broad = bool(GENERAL_CHECK.search(q) or (
            _BORROW_CHECK.search(q) if loan else _INSTALL_CHECK.search(q)) or
            _PAUSE.search(q) or _COST.search(q) or _ALLOCATE.search(q) or _REPAY.search(q))
        if broad:
            q = re.sub(r"\btotalnya (?:bisa |ternyata |kok )?(?:lebih|terasa|malah) (?:besar|mahal|tinggi)\b", "total pembayaran lebih besar", q)
            q = re.sub(r"\bcek kemampuan (?:buat |untuk )?(?:bayar|membayar)", "pertimbangkan kemampuan membayar", q)
            q = re.sub(r"\bbelum pasti cair\b", "belum pasti diterima", q)
            q = re.sub(r"\b(?:kredit (?:mobil|motor|kendaraan)|kredit kendaraan bermotor)\b", "cicilan kendaraan", q)
            q = re.sub(r"\b(?:nol|0) persen\b", "tanpa bunga", q)
            raw = re.sub(r"(?<![\d.,])0\s*%", "tanpa bunga", raw)
            q = re.sub(r"\bpengembalian (?:dana pinjaman|pinjaman|utang)\b", "bayar balik pinjaman", q)
            if _compile(r"kenapa (?:saya|gue|aku) (?:perlu|harus|mesti)").search(q):
                q = re.sub(r"\bkenapa (?:saya|aku|gue)\b", "kenapa", q)

    elif not qr:
        if _compile(r"dana darurat|uang cadangan|dana cadangan|sisih\w*|menyisih\w*|untuk berjaga jaga|mendadak").search(q) and not _compile(r"diagnos\w*|perawatan|gejala|pengobatan|biaya medis|premi|dokter|obat|bpjs|asuransi|rumah sakit (?:mana|termurah)|biaya operasi").search(q):
            q = re.sub(r"\b(?:biaya rumah sakit|rumah sakit|sakit|sewaktu waktu sakit)\b", "pengeluaran tak terduga", q)
        if _compile(r"(?:belum tentu|belum pasti|bakal|kapan) (?:terpakai|dipakai|kepake|kepakai|digunakan|berguna)").search(q):
            q = re.sub(r"\b(?:kepake|kepakai|terpakai)\b", "dipakai", q)
            q += " pikir ulang"
        # Preserve the requested comparison when a purchase and family
        # commitments occur together; do not diagnose from the product.
        if _compile(r"pos (?:rutin|wajib)|pendapatan tidak tetap|pemasukan (?:tidak tetap|berubah|nggak tentu|tak tentu)|uang belanja|keuangan keluarga|anggaran keluarga|prioritas harian|biaya wajib|nafkah|dana darurat|tabungan darurat|pengeluaran keluarga").search(q):
            if not _compile(r"alternatif|biaya peluang|korban\w*|tergeser|kegeser|menggeser|terpaksa|\w*geser\w*|\w*korban\w*|trade off|sewa atau beli|lebih murah").search(q):
                q += " susun anggaran"
        if _compile(r"biaya sekolah anak|uang belanja keluarga|tanggungan|biaya rumah tangga|kebutuhan anak|bayar sekolah|pengeluaran lain|pos wajib|keperluan rumah").search(q) and _compile(r"beli|membeli|mobil|kendaraan|bayar|checkout").search(q) and _compile(r"mengorbankan|terpotong|kegeser|dikorbankan|tergeser|terpakai|terganggu|menggeser|mengurangi").search(q):
            q += " biaya peluang"
        if _compile(r"menata|mengatur|menyusun|nyusun|ngatur|membagi|bagi|kelola|alokasi\w*|mendahulukan|didahulukan|buat anggaran|menyisihkan|nyisihkan|rencanakan|nabung|prioritaskan").search(q) and MONEY.search(q) and not PURCHASE_CONTEXT.search(q):
            q = re.sub(r"\b(?:seret|tekor|mepet|keteteran|mendadak habis)\b", "", q)
    return _choose(q, raw, method, control_query)



def _choose(q, raw, method, control_query):
    """Re-rank only within the evidence scope. No values read from a ledger."""
    reason = _reason_to_decline(q, raw)
    if reason:
        return None, reason
    if UNSUPPORTED_REQUEST.search(q):
        return None, "unsupported_terms"
    if USER_CALC.search(q):
        return None, "calculation"
    if _compile(r"artinya|apa (?:itu|sih itu)|singkatan|definisi|pengertian|arti dari|apa bedanya|bedanya apa|cara kerja").search(q):
        if not _compile(r"dana darurat|biaya peluang|kebutuhan (?:dan|vs|atau) keinginan").search(q):
            return None, "out_of_scope"
    qr = bool(QR_ANCHOR.search(q))
    loan = bool(LOAN_ANCHOR.search(q))
    installment = bool(INSTALL_ANCHOR.search(q) or INDEX["installment_terms"][0][1].search(q))
    if loan or installment:
        if _compile(r"lunas|cair|biaya aslinya|sekarang ini|hari ini|tahun ini|bank mana|aplikasi mana|pinjam di (?:bank|mana)|adakah|cariin|dibekukan|blokir|ditolak|top up|naik limit|besaran|jaminan|bermasalah|ditangguhkan|cara (?:mengajukan|mengajukan pinjaman|bayarnya|ambil|mencairkan)|sudah (?:masuk|oke)|status (?:aku|gue|saya)|cek tagihan|persetujuan|penolakan|rekomendasi|suku bunga|bunga efektif|bunga per|biaya per|denda per|tarif|sampai kapan|tenor (?:ideal|mana)|tenor yang (?:cocok|paling)|bisa dipakai|bisa (?:cicil|pinjam)|aman buat|yang aman|aman kah|sah nggak").search(q):
            return None, "unsupported_terms"
        if _compile(r"kenapa (?:aku|saya|gue)|tagihan (?:aku|saya|gue)|kapan (?:tagihan|pembayaran)|cek (?:pinjol|paylater) (?:ini|saya|aku|gue)|tanggal berapa|total (?:tagihan|cicilan) (?:gue|saya|aku)").search(q):
            return None, "unsupported_terms"
    if qr and SPECIFIC_QR.search(q):
        return None, "unsupported_terms"
    if method != "focused":
        return _rank_control(control_query, method)
    if _COST_INCLUSION.search(q):
        return "installment_terms", None
    selected = _requested(q, raw, qr, loan, installment)
    if selected is not None:
        return selected
    if loan or installment:
        if GENERAL_CHECK.search(q) or _compile(
            r"beda (?:sama|dengan) (?:cash|tunai)|dibanding\w*|vs (?:cash|tunai)|"
            r"total (?:pembayaran|biaya|bayar)|harga (?:cash|tunai)|kontrak|telat bayar|tenggat|keterlambatan|"
            r"fomo|gengsi|tergiur|tergoda|menggoda|kelihatan ringan|kelihatan murah|"
            r"(?:ingin|mau|rencana|pengen|kepikiran|niat|harus|coba|nekat|terpaksa|tertarik) (?:ambil |pakai |beli |bayar |pakai uang |pake |pinjam |lewat )?(?:paylater|pinjol|pindar|pinjaman online|cicil|nyicil|kredit|angsuran|bnpl)|"
            r"apa (?:aja|saja|yang|hal)|perlu (?:gue |saya |aku )?(?:tau|tahu)|harus (?:gue |saya |aku )?(?:tahu|tau)|"
            r"hal (?:apa|lain)|membandingkan|bandingin|pertimbangan|pertimbangkan|apa risikonya|"
            r"apa (?:ada|saja) (?:biaya|denda)|kenapa (?:perlu|harus|penting)|"
            r"ingin beli|mau beli|pengen beli|ingin checkout|mau checkout|pengen checkout|sebelum|perlu dicek|dicari|diwaspadai"
        ).search(q):
            return ("loan_risk" if loan else "installment_terms"), None
        return None, "unsupported_terms"
    if _compile(r"harga (?:di|terendah|resmi|normal|asli|sekarang|pasar)|stok (?:masih )?(?:ada|tersedia)|"
                r"promo (?:ada|mana|hari ini|minggu ini)|berapa lama|jadwal|buka jam|kapan (?:mulai|selesai)|"
                r"bandingkan harga (?:di|antara)|nama (?:brand|merek|merk)|jaminan|disarankan beli apa|kapan (?:gaji|uang saku|kiriman|cair)|"
                r"cara (?:menggunakan|pakai|menjual|transfer|memindahkan|menarik)|di mana (?:beli|pinjam)|"
                r"sertifikat|berlaku di|siapa (?:pemilik|pendiri|direktur)|jumlah (?:pasti|maksimal|minimum|minimal)|"
                r"dana darurat (?:ideal|minimal)|bentuk investasi").search(q):
        return None, "unsupported_terms"
    if _compile(r"promo|promosi|diskon|voucher|hadiah|cashback|sale|kupon|flashsale|gratis ongkir|potongan harga").search(q):
        if _compile(r"apa ada|ada (?:promo|diskon|voucher|kode|kupon|hadiah|cashback)|apa saja|ada di|toko mana|merchant mana|di mana|dimana|apa kode|kapan|cara (?:klaim|dapat|mendapatkan)|belum masuk|klaim|masih berlaku|dapat (?:cashback|diskon|voucher|kupon)|syarat|kode|gratis apa").search(q):
            return None, "unsupported_terms"
    if FOCUS_PRESSURE.search(q) and _compile(r"nggak (?:fomo|karena promo)|bukan (?:fomo|karena promo)|bukan karena (?:gengsi|fomo)").search(q):
        q = re.sub(r"\b(?:bukan|nggak) (?:karena )?(?:promo|fomo|gengsi)\b", "", q)
    # Treat self-regulation plus peer-driven buying as a general guidance question,
    # not a statement about the person's motives or a product recommendation.
    if (_compile(r"teman(?:ku|mu)?|temen(?:ku|mu)?|circle|orang lain").search(q)
            and _compile(r"viral|tren|trend|lagi pada (?:beli|pakai)").search(q)
            and _compile(r"(?:supaya|biar|agar) (?:aku |gue |saya )?(?:tidak|nggak|gak|ga) (?:ikut|terpengaruh|tergoda)|menahan (?:diri|fomo)|gimana (?:nahan|menghindari)").search(q)):
        return "pressure", None
    # Don't turn a named sale, a seller's replenishment schedule, or the
    # existence of a promotion into an inferred intention.
    interest = PURCHASE_CONTEXT.search(q)
    introspection = REFLECT.search(q)
    if FOCUS_PRESSURE.search(q) or INDEX["pressure"][0][1].search(q) or INDEX["pressure"][1][1].search(q):
        if interest or introspection or _compile(r"panik|gengsi|tertekan|kebawa|tergoda|diburu|dikejar|tertarik|tergiur|ikutan|kelewat|takut|dorongan|ketinggalan|menghadapi|menyikapi|pengaruh|dipengaruhi|nggak kalap|kesal|nggak tahan|nggak tergoda|ketrigger|susah nolak|khawatir|naksir|buru buru|tahan diri|cuma karena|terburu|timbul keinginan|terpancing").search(q):
            return "pressure", None
        return None, "out_of_scope"
    if TRADEOFF.search(q) and (interest or MONEY.search(q) or _compile(r"alternatif|pengganti|opportunity cost|biaya peluang|opsi lain|pilihan lain|dikorbankan").search(q)):
        if _compile(r"kalau beli|kalau checkout").search(q) and introspection and not _compile(r"korban\w*|dik\w*ban\w*|kesamping\w*|kebutuhan lain|tagihan|jatah|anggaran|cicil\w*|bentrok|ngalah|tergeser").search(q):
            return "reflection", None
        if _compile(r"bakal (?:kepake|terpakai)|kapan kepake|sering kepake").search(q) and not MONEY.search(q):
            return "reflection", None
        return "alternatives", None
    if PLAN.search(q) and MONEY.search(q):
        return "budgeting", None
    if introspection and (interest or MONEY.search(q) or _compile(r"impulsif|keinginan|spontan|galau|kalap|lapar mata").search(q)):
        return "reflection", None
    topic, reason = _rank(q)
    if topic == "installment_terms" and not _compile(r"bunga pinjaman|jangka waktu pinjaman|denda keterlambatan|kredit barang|kontrak pembiayaan").search(q):
        return None, "out_of_scope"
    if topic in ("budgeting", "alternatives", "reflection"):
        if topic == "alternatives" and not (interest or _compile(r"peluang|alternatif|pengganti|murah|dibeli|dikorbankan|lain|dampak|bentrok|butuh mendesak|diganti").search(q)):
            return None, "out_of_scope"
        if topic == "reflection" and not (interest or introspection):
            return None, "out_of_scope"
        return topic, None
    return None, reason or "out_of_scope"


def _answer(text, method):
    """Respond only in a dedicated, read-only guidance flow, never an expense form."""
    if not isinstance(text, str) or not 1 <= len(text) <= 500:
        return _output(None, "invalid")
    raw = "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf")
    if len(raw) > 500:
        return _output(None, "invalid")
    en_key = re.sub(r"[^a-z0-9]+", " ", raw.lower()).strip().replace("instalment", "installment")
    en_entry = _EN_EXAMPLES.get(en_key) if method == "focused" else None
    query = _normalize(en_entry[0] if en_entry else raw)
    topic, reason = _route(query, raw, method)
    result = _output(topic, reason, query)
    if en_entry and topic:
        result.update(
            answer=en_entry[1],
            language="en",
            scope="General education from Antive, not a direct quotation or a purchase decision.",
        )
    elif topic == "installment_terms" and method == "focused" and _COST_INCLUSION.search(query):
        result.update(answer=_COST_COPY)
    if topic:
        result["content_revision"] = "guide-id-en-20261220-v8"
    if topic is None and reason not in ("sensitive", "invalid"):
        result["topic_options"] = topic_options()
    result["experimental"] = True
    result["retrieval_method"] = method
    return result


def answer(text: str) -> dict:
    """Experimental, only for a user-initiated educational lookup."""
    return _answer(text, "focused")


def lexical_answer(text: str) -> dict:
    """Research-only control. Never use as a fallback for an abstention."""
    return _answer(text, "bm25")


def semantic_answer(text: str) -> dict:
    """Research-only symbolic control. No pretrained or online model."""
    return _answer(text, "symbolic")


def template_for(signals: PurchaseSignals) -> dict:
    """Select an editorial reflection from known budget and offer flags."""
    keys = tuple(PurchaseSignals.__dataclass_fields__)
    if not all(type(getattr(signals, key, None)) is bool for key in keys):
        raise ValueError("semua sinyal harus boolean")
    if signals.missing_installment:
        context, refs = "installment", ("installment_terms", "budgeting")
        msg = ("Cek nominal angsuran, jumlah pembayaran, jatuh tempo pertama, dan total biaya awal "
               "sebelum membandingkan. Biaya yang belum disebut bukan berarti nol.")
    elif signals.urgent:
        context, refs = "urgent", ("budgeting", "alternatives")
        msg = ("Kalau kebutuhannya mendesak, ada pilihan yang tetap memenuhi kebutuhan ini "
               "dan menyisakan dana untuk pengeluaran wajib?")
    elif signals.has_installment:
        context, refs = "installment", ("installment_terms", "budgeting")
        msg = ("Setelah uang muka, angsuran, dan biaya wajib dijumlahkan, berapa selisihnya dari harga tunai? "
               "Cek apakah biaya admin sudah termasuk agar tidak dihitung dua kali.")
    elif signals.bill_gap:
        context, refs = "over_budget", ("budgeting", "alternatives")
        msg = ("Kalau bayar tunai sekarang, apakah pos untuk tagihan yang akan jatuh tempo masih cukup?"
               if not signals.pressure else
               "Kalau promonya lewat, apakah pembelian ini masih jadi prioritas dibanding tagihan berikutnya?")
    elif signals.goal_gap:
        context, refs = "over_budget", ("budgeting", "alternatives")
        msg = ("Kalau bayar tunai sekarang, apakah setoran ke tujuan tabungan masih bisa berjalan? "
               "Bandingkan dengan membeli nanti atau memilih yang lebih murah.")
    elif signals.purchase_gap:
        context, refs = "over_budget", ("budgeting", "alternatives")
        msg = ("Kalau dibayar tunai hari ini, apa yang perlu dikurangi? "
               "Adakah pilihan yang tetap memenuhi kebutuhan dengan biaya lebih rendah?")
    elif signals.pressure:
        context, refs = "pressure", ("pressure", "reflection")
        msg = "Kalau promonya hilang atau teman tidak ikut membeli, apa barang ini masih kamu pilih?"
    else:
        context, refs = "reflection", ("reflection",)
        msg = GUIDANCE["reflection"]
    topic = refs[0]
    card = SOURCES[topic]
    return {
        "text": msg, "context": context,
        "sources": [dict(id=ref, **SOURCES[ref]) for ref in refs],
        "source": {"id": topic, "title": card["title"], "url": card["url"]},
        "source_scope": "Rujukan edukasi untuk pertanyaan refleksi, bukan kutipan langsung atau penilaian kemampuan bayar.",
    }


def guidance_for_evaluation(result: dict) -> dict:
    """Consume the actual MVP budget result, not user natural language or FE flags."""
    cash = result["cash_now"]
    plan = result["installment"]
    if type(cash) is not dict or type(plan) not in (dict, type(None)) or plan == {}:
        raise ValueError("format kalkulasi tidak sesuai")
    if plan is not None:
        if (type(plan.get("total_idr")) is not int or plan["total_idr"] < 0 or
                type(plan.get("schedule")) is not list or not plan["schedule"] or
                type(plan.get("difference_idr")) is not int):
            raise ValueError("rincian cicilan dari kalkulator belum lengkap")
    def gap(key):
        amount = cash[key]
        if type(amount) is not int or amount < 0:
            raise ValueError("nilai selisih tidak valid")
        return amount > 0
    tip = template_for(PurchaseSignals(
        has_installment=bool(result["installment"]), purchase_gap=gap("shortfall_idr"),
        bill_gap=gap("bill_shortfall_idr"), goal_gap=gap("savings_shortfall_idr")))
    return {"mode":"template", "question":tip["text"], "source":tip["source"], "citations":tip["sources"]}


def main():
    import argparse
    p = argparse.ArgumentParser(description="Kartu panduan Antive. Tanpa profil, koneksi rekening, atau pencatatan transaksi.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--topik", choices=TOPIC_LABELS)
    mode.add_argument("--cari", help="Uji eksperimental. Gunakan kalimat fiktif, bukan nomor akun.")
    args = p.parse_args()
    if args.cari is not None:
        result = answer(args.cari)
    elif args.topik:
        result = topic_card(args.topik)
    else:
        result = {"mode":"manual_topic", "topics":topic_options()}
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
