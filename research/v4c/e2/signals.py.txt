"""Indonesian event cues. No identities, income thresholds, segment or account IDs."""
from collections import Counter
from functools import lru_cache
import re
import unicodedata
from .v3 import intent as v3

@lru_cache(maxsize=240)
def _rx(pattern):
    return re.compile(r"\b(?:" + pattern + r")\b")

# Normalize orthography but keep direction (bayar vs dibayar vs dibayarin).
SYNONYMS = {
    "aku":"gw gue gua guwe saya sy aing aq w ak gua",
    "tidak":"ga gk gak nggak kagak enggak nggk ngga nda gaak tdk engga ndak g ngak gapernah",
    "belum":"blm belom blom belom belom blum",
    "sudah":"udah udh uda dah ud sdh telah udahh wis",
    "kemarin":"kemaren kmrn kmren semalem semalam kemaren kemaren wingi",
    "baru":"barusan brusan brsan barusan td tdi tadi tadii barusann",
    "habis":"abis abisnya abs abiss abis",
    "bayar":"byr byrnya byar bayarnya membayar ngebayar bayarkan membayarkan",
    "lunas":"lunasin lunasi melunasi melunasin ngelunasin",
    "transfer":"tf trf mentransfer kirim ngirim tf-in tfkan",
    "pakai":"pake pk pke menggunakan make",
    "beli":"membeli membeliin beliinn belanja belinya belanjain",
    "checkout":"co cekot cekout cekot checkout-in checkot",
    "pesan":"pesen pesenin memesan pesenkan order ngorder booking",
    "teman":"temen temenku temanku tmn kawan sahabat bestie temanku",
    "yang":"yg yng",
    "mau":"bakal pengen pengin pgn pengenbeli pengennya pngn ingin kepingin pingin mw mo kepengen kepengin pgnnya hendak",
    "rencana":"rencananya rencanaku berencana niat niatnya berniat niatku plannya planning",
    "besok":"bsk bsok lusa",
    "nanti":"ntar ntr nti nnti",
    "kalau":"kalo klu kl klo jk jika andai seandainya bila",
    "sekarang":"skrg skang",
    "tapi":"tp tetapi tpi",
    "akhirnya":"ujungnya akhirnya akhirnyaa akhirnya jadiannya jadinya",
    "uang":"duit duid duwit duitnya uangnya",
    "dari":"dr",
    "bukan":"bkn",
    "cukup":"sanggup muat mampu",
    "aman":"amankah amanlah",
    "masuk":"masuknya terkredit dikreditkan cair masukkk",
    "sukses":"berhasil kelar beres suksesnya success suksesful successful",
    "pembayaran":"pembayarannya payment transaksinya",
    "keluar":"keluarin ngeluarin terpotong kepotong motong terdebet terdebit berkurang didebet didebit kepake kepotongnya kepake",
    "pending":"diproses tertunda ketahan ditahan processing dipending tertahan",
    "gagal":"ditolak expired kadaluarsa kedaluwarsa failed decline timeout ditolak gagal hangus error",
    "batal":"cancel dibatalin dicancel dibatalkan diurungkan cancelin gajadi urung dibatal",
    "reimburse":"reimburs reimbursed reimbursement reimbursenya reimbursean reimbursable reimburseannya",
    "refund":"refundnya direfund direfundnya refundan diretur dikembalikan dibalikin pengembalian reversal refunded",
    "saldo":"saldonya",
    "sisa":"sisanya",
    "sama":"sm ama",
}
ALIAS={v:k for k,vs in SYNONYMS.items() for v in vs.split()}
OTHER=r"(?:teman|rekan|kolega|keluarga|ibu|ayah|mama|papa|adik|kakak|nyokap|bokap|ortu|mamak|adek|abang|kak|panitia|kantor|perusahaan|atasan|bos|supervisor|sponsor|mereka|dia|diaw|roommate|company|pacar|istri|suami|om|tante|sepupu|saudara|dosen|senior|ketua|pelatih|klien|pembeli|auntie|orang lain|orang tua)(?:ku|nya)?"
ACT=r"(?:bayar|bayarin|beli|beliin|lunas|transfer|checkout|keluar|talangin|nalangin|traktir|nraktir|patungan|setor|mengganti|berikan|kasih|serahkan|tebus|gantiin|ganti|titip uang|ganti|belikan|ambil|gesek)"
CONSUME=r"(?:makan|ngopi|ngemil|ngopi|jajan|naik|minum|sarapan|ngojek|ngeteh|ngafe|nyantap|ngabisin|nyemil|nyeruput|isi bensin|laundry|berangkat pakai|pesan|brunch|lunch|dinner|nonton|parkir|potong rambut|cukur|buka puasa|ngeprint|fotokopi|maksi|ngerental|servis|ngekos|isi pulsa)"
ATTR=r"(?:(?:yang|sudah|baru|sukses|habis|aja|akhirnya|memang|malah|sendiri|juga|sempat|semua|tadi|hanya|lebih dulu|dulu|ikutan|langsung|juga|baru saja|kemarin|pagi|malam|siang|ini|jadi) ){0,6}"
WALLET=r"(?:rekening|uang|saldo|kartu|kantong|dompet|dompet digital|pulsa|ewallet|tabungan|gopay|ovo|dana|shopeepay|kantong pribadi)"
PAST=r"(?:kemarin|baru|tadi|barusan|pagi ini|siang ini|sore ini|malam ini|tadi pagi|lalu|habis|semalam|baru saja|usa[i]|setelah|abis|just|already|dulu)"
DONE=r"(?:sudah|sukses|lunas|dibayar|kebayar|terbayar|terbeli|kebeli|keluar|paid|charged|went through|bought|debit otomatis|autodebit|autodebet|auto debit|debet otomatis|ditarik|confirmed|diambil pulang|dicatat|masukkin|masukin)"
PREF=r"(?:mau|rencana|tertarik|incar|ngincer|kepikiran|pertimbangkan|mempertimbangkan|mikir|mending|sebaiknya|boleh|andaikan|worth|should|wanna|thinking|apakah|kalau|andai|ambillah|bakalan|baiknya|bagusnya|berminat|minat|pertimbangin|akan|pengen|niatan|niatannya|butuh|perlu)"
FUT=r"(?:nanti|besok|minggu depan|bulan depan|pekan depan|gajian berikutnya|akan|bakal|setelah gajian|sehabis gajian|abis gajian|pas gajian|ntaran|nanti)"
PRICE=r"(?:harga|budget|anggaran|saldo|sisa|patokan|batas|limit|target|perkiraan|estimasi|taksiran|katalog|menu|screenshot|brosur|plafon|maksimal|normal|kisaran)"
SIMPLE=r"(?:ceban|goceng|goban|cepek ribu|gopek ribu|sejuta|seribu|seratus ribu|[a-z]+ ewu)"
def normalized(text):
    s=unicodedata.normalize("NFKC",text).casefold()
    s=re.sub(r"([a-z])\1{2,}",r"\1\1",s)
    s=re.sub(r"\bdi[- ](?=bayar|transfer|refund|tanggung|beli|traktir|tf\b|kembali|talang|cover|debet|debit|kirim)",'di',s)
    s=re.sub(r"\bku(?=bayar|transfer|beli|tebus|lunas|ambil|pesan|berikan|serahkan|titip|talang|catat|ganti|kirim|setor)",'aku ',s)
    s=re.sub(r"\b(?:check out|c/o)\b","checkout",s)
    s=re.sub(r"\b(?:ga|gak|nggak|gk|tidak)\s*jadi\b","batal",s)
    s=re.sub(r"(?<=\d)(?=[a-z])"," ",s)
    s=re.sub(r"\d+(?:[.,]\d+)*"," nominal ",s)
    return " ".join(ALIAS.get(w,w) for w in re.findall(r"[a-z]+",s))


def event(text):
    s=normalized(text)
    def has(p): return bool(_rx(p).search(s))
    def last(p):
        matches=list(_rx(p).finditer(s))
        return matches[-1].start() if matches else -1
    money=bool(v3.MONEY.search(text)) or has(SIMPLE+r"|nominal (?:rebu|perak|rban|rb|k|jt|juta|ribu|rebu|rupiah)")
    action=has(ACT+"|"+CONSUME+"|cicil|booking|sewa|langganan|bayar|dibayar|transaksi|beliin|pesan|get|buy|tuku|spend|pesan|beliin|ngambil|ngikut|ikutan|daftar|nyicil|sewa|inap|berlangganan|perpanjang|checkout|top up|ambil|diambil|dicatat|catat|catet|masukkin|masukin|habisnya|ditarik|had|buying|beliin|pulang pakai|bikin|ganti|ikut")
    past=has(PAST)
    settled=has(DONE)
    direct=has(r"aku "+ATTR+ACT+r"|"+ACT+r" pakai "+WALLET+r" (?:aku|sendiri|pribadi)|(?:dari|pakai|lewat) "+WALLET+r"(?:ku| aku| sendiri| pribadi)|"+WALLET+r"(?:ku| aku) "+ATTR+r"keluar|aku (?:keluar uang|yang bayar|bayarin|duluan yang|sendiri yang)|"+ACT+r" sendiri|aku duluan|bagianku|bagian aku|porsiku|jatahku|my card (?:got |was )?charged|out of my own|i paid|i bought")
    payment=has(r"qris|debet otomatis|bayar|bayarin|transfer|talangin|nalangin|pengeluaran|saldo keluar|keluar|setor|setoran|serahkan|lunas|terbayar|kebayar|tebus|pembayaran|lunas|autodebit|debit otomatis|auto debit|gesek|dibayar|charged|went through|paid|sukses pakai|settled")
    consumption=has(CONSUME+"|had|breakfast|makanannya|makananku|minumannya|makanannya|kumakan")
    completed=(past or settled or has(r"kena|habisnya|abisnya|beli tadi|habiskan|keluar|jadi beli|sukses|lunas|habis|habisnya|berhasil")) and (action or payment or has(r"kebeli|dibayar|bought|autodebet|terbayar"))
    nonpersonal=has(OTHER+r" (?:\w+ ){0,2}"+ATTR+r"(?:bayar|bayarin|beli|beliin|transfer|pesan|traktir|talangin|checkout|makan|minum|ikut|paid|cover|ngebayarin|belikan|jajan)|(?:yang "+ACT+r" (?:itu |aku )?(?:si |mas |mbak )?[a-z]+)$|(?:teman|orang|rekan|adik|kakak) aku (?:yang |mau )?(?:bayar|beli|pesan|makan|naik|transfer|checkout)")
    gift=has(r"dititipin|ditraktir\w*|dibayar(?:in|kan oleh|i|inlah)|dibelii?n|dibelikan|digratiskan|dikasih|dapat gratis|traktiran|dicover|ditanggung|sumbangan|disubsidi|dibiayai|ditalang\w*|dipinjamin|diundang|dibawain|gratisan|gratis dari|komplemen|complimentary|free (?:drink|reward|ticket|meal)|gifted|on the house|paid for (?:me|us|my|it)|covered by|tanpa bayar|tidak ada uang|tidak keluar uang|tidak pakai uang|yang (?:bayar|bayarin|traktir|talangin) (?:aku )?(?:si\s+|mas\s+|mbak\s+)?"+OTHER+r"|(?:yang )?(?:bayar|bayarin|traktir|talangin) aku (?:si \w+|itu \w+)|dibayar "+OTHER+r"|dibayar (?:oleh|sama) (?!aku\b)|(?:aku|gue) "+ATTR+r"dibayar|(?:baru|kemarin|sudah) dibayar (?:nominal|oleh)")
    if has(r"gratis|gratisan|hadiah") and not has(r"gratis (?:ongkir|pengiriman|kirim)|(?:ongkir|pengiriman) gratis|(?:beli|bayar) (?:kado|hadiah)") and not direct: gift=True
    income=has(r"uang saku|gaji|gajiku|bayaran|bonus|tunjangan|pemasukan|penjualan|salary|honor|komisi|subsidi|beasiswa|uang bulanan|uang jajan|payroll|reimburse|klaim|cashback|uang makan|kiriman|allowance|tambahan saldo|uang lembur|insentif|bantuan")
    inward=has(r"terima(?:nya)?|nerima|ditransfer\w*|ditf\w*|dikirim(?:i|in)|dikasih|diberi\w*|dipinjamin|(?:masuk|nambah|dapat) (?:ke |dari |rekening|transfer|uang|kiriman|upah|honor|bayaran|bonus|gaji|beasiswa|cashback|tambahan|saldo|tunjangan)|(?:masuk (?:ke|dari)|ke "+WALLET+r"(?:ku| aku)|transfer (?:\w+ ){0,4}ke aku|(?:bayar|kirim|transfer|kasih|titip uang) (?:\w+ ){0,5}(?:ke|buat) aku|(?:transfer|kiriman|uang) dari "+OTHER+r")|(?:uang|saldo|rekening|dananya|gaji|uangnya) "+ATTR+r"masuk|(?:penghasilan|pendapatan|transferan|refund|uang kembali|dikreditkan|dibayar klien|diterima)")
    inward = inward or (income and has(r"masuk|dapat|disetujui|cair|approved|diapprove|dapet|turun|terkirim|masuknya|sudah dibayar|diterima|dikirim|dibayarkan"))
    if has(r"(?:bukti|resi|nota|struk|notifikasi) (?:\w+ ){0,4}masuk (?:ke )?(?:email|emailku|inbox|wa|whatsapp)") and not income: inward=False
    actualpay=has(r"(?:bayar|bayarin|talangin|nalangin|transfer|keluar|beli|lunas|setor|gesek|traktir|serahkan|tebus|gantiin|ganti uang|patungan|tagihannya|biaya admin)")
    out=(direct and (settled or past or has(r"pakai|sekarang|tunai|sendiri|sukses|akhirnya|beneran|tercatat"))) or has(r"(?:sudah|sukses|baru|kemarin|akhirnya) "+ATTR+r"(?:aku )?"+ATTR+ACT+r"|(?:keluar (?:dari|uang)|kepotong|berkurang|sukses pakai|lunas|bayar (?:tunai|pakai|sendiri)|saldo keluar|card got charged|payment went through|already paid|just paid|finally paid|bought|paid out of|akhirnya kebeli)")
    future=has(FUT)
    pref=has(PREF+r"|layak|kemahalan|gimana|gas|overbudget|lanjut|masuk akal|overkill|wdyt|are[p] tuku|aman|cukup")
    intended=has(PREF+r" (?:\w+ ){0,5}(?:"+ACT+r"|"+CONSUME+r"|sewa|cicil|pakai|pesan|nyicil|beliin|ambil|beli|pilih|upgrade|langganan|beli|buy|checkout|order|tuku|ganti|top up|spend|ikutan|ikut|berlangganan|daftar|booking|ngambil|nyoba\w*)|(?:cek|simulasi|pertimbangkan|pertimbangin|minat|merencanakan|calon beli|hitung|mikir|ngincer|incar|pengen|mau|rencana|ingin|tertarik|should i|about to buy|thinking of buying|are[p] tuku|sikat|skip atau|gas atau|langsung gas|ambil tidak|layak beli|beli tidak|worth it|worth|mending|masih aman|mendingan|beli sekarang|sebelum beli|bisa beli|boleh tidak)")
    plan=intended or (action and (pref or future)) or (money and has(r"aman|cukup|muat|kebeli tidak|kebeli ga|mending|masih masuk|kira kira cukup|mampu|kepikiran|kemahalan|cek ruang|sanggup|mau|rencana|incar|ingin|ikutan|upgrade"))
    planned_action=has(r"(?:rencana|mau|minat|niatan|pertimbangin|pengen|berminat|kalau|niat|nanti|mending|sebaiknya|kalau aku|sebelum) (?:\w+ ){0,5}(?:"+ACT+r"|"+CONSUME+r"|sewa|cicil|pesan|nyicil|upgrade|ambil|langganan|buy|checkout|order|tuku|ikutan|join|ganti)|(?:beli|checkout|ambil|bayar) (?:\w+ ){0,6}(?:besok|nanti|tidak ya|gas tidak|apa engga|gimana|worth)") and not has(r"(?:(?:akhirnya|ternyata|malah|tapi|kemudian|setelah itu) (?:\w+ ){0,6}(?:bayar|lunas|beli|keluar|transfer|berhasil)|(?:sudah|kemarin|baru) (?:aku )?(?:bayar|keluar|transfer|lunas))")
    rejection=has(r"bukan (?:aku|saya|gw)(?: yang)? (?:\w+ ){0,5}(?:bayar|beli|checkout|transfer|talangin|traktir)|(?:bukan|tidak) (?:uang|dari uang|pakai uang|aku yang|aku kok)|tidak (?:pernah )?(?:aku )?(?:bayar|beli|keluar|checkout|ambil|niat|beli|mau|pesan|ada transaksi|ikut|keluar uang)|bukan (?:punya|milik|transaksi) (?:aku|sendiri)|bukan (?:uang|milik|transaksi)ku|jangan (?:\w+ ){0,2}(?:catat|catet|masuk\w*|simpan|hitung)|bukan (?:mau|ingin|transaksi|belanja|pengeluaran)")
    if has(r"(?:worth|boleh|cukup|bisa|aman|jadi|sanggup|bener) tidak (?:aku )?(?:bayar|beli|checkout|ambil|pesan)|bukan (?:mau|ingin) jual (?:\w+ ){0,5}mau beli"): rejection=False
    uncertain=has(r"tidak (?:yakin|tahu|tau|ingat|kenal|jelas|pasti|ngerti|sadar)|belum (?:yakin|tahu|tau|jelas|pasti|tentu|fix|ada kepastian)|entah|lupa|siapa yang|yang bayar siapa|ragu|bingung|gatau|statusnya|belum dicek|atau (?:tidak|belum)|kurang (?:tau|tahu)|salah (?:tekan|input|pencet|klik)|mengecek status|masih dicek|masih diselidiki|penipuan|duplikat|dua kali|tidak sengaja|bisa dibatalkan|unknown|by mistake|nope")
    unrelated=has(r"contoh\w*|template|templat|kode promo|contohnya|ilustrasi|simulasi soal|tugas (?:bahasa|sekolah|kampus) saja|chat (?:teman|orang|dia|dari)|teman (?:aku )?bilang|kutip\w*|screenshot|screenshotnya|kata (?:teman|dia|orang)|translate|bahasa inggris|bahasa jawa|ditulis pakai bahasa|terjemah\w*|grammar|novel\w*|adegan|cerita fiktif|dialog|window shopping|cuma (?:lihat|liat|info|minta contoh|lewat|tanya|gambar|cek harga|nanya|rencana doang)|papan (?:menu|harga)|sekadar informasi|cek status|cek resi|cara (?:bayar|hapus|kerja)|(?:tolong|bisa) (?:ubah|terjemah\w*)|(?:ubah|hapus|batalkan|edit|revisi) (?:pengeluaran|catatan|transaksi)|data palsu|test (?:aplikasi|doang)")
    unrelated=unrelated or (bool(re.search(r"(?:[\"“”‘’]|(?<![a-z])'[^']+')",text,re.I)) and has(r"chat|status|bilang|balas|pesannya|caption|teman|katanya|kata|menulis|tulis|soal|pesan|baca|nulis"))
    value_other=has(r"(?:itu|cuma|hanya|sekadar|masih|merupakan|sebatas) (?:\w+ ){0,2}(?:harga (?:asli|menu|normal|brosur|di|katalog)|limit|batas|anggaran|sisa|budget|plafon|estimasi|patokan)|(?:nominal|rb|k|ribu|rebu|juta|jt|ceban|goceng) (?:mah |itu |hanya |adalah |cuma )?(?:sisa|budget|batas|jatah|limit|harga di|plafon|tabungan)|harga normal\w*|di brosur|belum pilih|berapa harga|harga jual|sisa (?:uang|saldo|tabungan)|dana darurat (?:aku )?tersisa")
    value_other=value_other or (has(r"saldo|sisa|budget|uang saku|batas") and not out and not intended and not (consumption and past and not has(PRICE)))
    canceled=last(r"gagal|batal|refund|dikembalikan|balik lagi|uang balik|kembali semua|masuk lagi|dibalikin|kembali utuh|dibalikin|tidak diteruskan|tidak berhasil|tidak jadi|tidak lolos|tidak sukses|cancelled|reversed|didn t go through|uang sudah balik|uang kembali|batalin")
    waiting=has(r"pending|belum (?:aku |juga |sempat |bisa |jadi |ada |berhasil |pernah |selesai )?(?:bayar|dibayar|kebayar|transfer|lunas|ada pembayaran|pembayaran|keluar|berhasil|ditagih|dipotong|diterima|jadi beli|beli|checkout|terkonfirmasi|dikonfirmasi|terdebit|didebet|disetujui|diproses)|belum sukses|menunggu pembayaran|nunggu (?:pembayaran|transfer|konfirmasi|verifikasi)|masih (?:proses|diproses|menunggu|verifikasi)|hanya pesan|baru (?:pesan|klik|scan)|akan (?:ditagih|didebet|didebit|dipotong|dibayar)|jatuh tempo|bayar (?:pas|saat|kalau|nanti)|cod|belum ada (?:debit|tagihan|transfer|pembayaran)|paylater|pay later|jatuh tempo|belum deal|belum ada pembayaran|belum ada tagihan|masih utuh|belum lunas|belom bayar|baru dipesan|baru masuk keranjang|belum checkout|belum booking|baru sebatas")
    # Delivery and reimbursement are distinct events from settlement. Partial debit is
    # not full price. A prior failed attempt counts only if the retry clearly settled.
    partial=has(r"dp|uang muka|tanda jadi|uang tanda jadi|down payment|cicilan pertama|angsuran|biaya (?:admin|awal|batal)|ongkir") and out
    fulfilled=has(r"(?:pengiriman|paket|barang|kiriman|unitnya|klaim(?:nya)?|reimburse|orderan) (?:masih |yang |aku |belum |sudah ){0,3}(?:pending|menunggu|diproses|belum|datang|sampai|diantar|dikirim|diterima|disetujui)|(?:nunggu|menunggu|pending) (?:pengiriman|barang|paket|kiriman|dikirim|diantar|klaim|reimburse)|(?:belum|pending) (?:dikirim|diterima|diantar|sampai|datang|tiba)|reimburse (?:nanti|besok|belum)|belum (?:ganti|diganti)|masih nunggu (?:pengiriman|paket|barang|reimburse|klaim)") and out
    if partial or (pref and not consumption and not (settled or out)): value_other=False
    if has(r"(?:saldo|uang|dana|nominal) (?:\w+ ){0,3}(?:belum|tidak) (?:keluar|berkurang|terpotong)|(?:bayar|uang muka|dp) (?:\w+ ){0,5}(?:gagal|pending|batal|belum sukses)|pembayaran (?:\w+ ){0,3}(?:tertunda|pending|belum sukses|belum lunas)"):
        fulfilled=partial=False
    recovery=(canceled>=0 and last(r"(?:akhirnya|malah|lalu|tapi|ternyata|sekarang|baru|kemudian|ulangi|ulang|kedua|nyatanya|lagi|retry|setelah itu) (?:\w+ ){0,7}(?:sukses|lunas|keluar|sudah (?:aku )?(?:bayar|beli|transfer)|aku bayar|pakai debit|bayar tunai)")>canceled and not has(r"refund|batal setelah|dikembalikan|balik lagi|tidak jadi")) or (out and has(r"(?:akhirnya|sekarang|malah|tapi|ternyata|sebagai gantinya|eh|ujungnya|jadi) (?:\w+ ){0,4}aku (?:sudah |yang |baru ){0,3}(?:lunas|gantiin|bayar|transfer|beli|kirim)|aku (?:sudah |baru |akhirnya )?(?:gantiin|ganti uang|mengganti|bayar balik|balikin)|sudah (?:aku )?(?:ganti|gantiin|mengganti)\b"))
    denial=has(r"bukan (?:aku|uang aku|uangku|saya)(?: yang)? (?:\w+ ){0,5}(?:bayar|beli|transfer|keluar|traktir|ambil)|jangan (?:\w+ ){0,2}(?:catat|masuk\w*|simpan)|bukan (?:punya|milik|transaksi) aku")
    if denial: recovery=False
    own_move=has(r"(?:pindah\w*|mutasi|mindahin|pindahin|geser|setor|narik|tarik|isi ulang|top up|topup|tabung|nabung|menabung|nyisihin|sisihin|sisihkan|kusisihin|transfer|masukkin|masukin) (?:\w+ ){0,8}(?:rekening sendiri|rekeningku|rekening aku|kartu (?:transport|elektronik)\w*|dompet sendiri|dompetku|tabungan|e money|dompet digital|uang elektronik|saldo|kantong|atm|tunai|gopay\w*|ovo|dana|shopeepay|tabunganku)|antar (?:rekening|akun|dompet)|(?:tarik|setor) tunai|transfer (?:internal|sendiri)|top up (?:dompet|gopay|saldo)|tarik uang|dari rekeningku ke rekeningku|pindah saldo") and not has(r"bayar (?:untuk |buat |pakai )?(?:tiket|laundry|biaya admin)|bayar biaya|biaya admin (?:sudah |aku )?keluar|(?:biaya admin|ongkos admin) (?:\w+ ){0,4}keluar|isi pulsa|kuota|paket data")
    if has(r"keluar dari (?:rekening|saldo|dompet)|(?:transfer|bayar) (?:\w+ ){0,4}(?:pakai|dari) "+WALLET+r"|(?:transfer|bayar) (?:\w+ ){0,4}ke (?:toko|penjual|teman|ibu|bapak|pemilik)") and not has(r"ke (?:rekening|dompet|tabungan|akun) (?:kedua|sendiri|aku)|pindah|top up|tarik tunai"): own_move=False
    if has(r"(?:transfer|mindahin|pindah\w*|tarik|geser|mutasi|top up|topup) (?:\w+ ){0,12}(?:sendiri|akun satu lagi|akun lainku|akun kedua|sesama akun|antar bank|antar rekening|nabung|dompetku|rekeningku|atmku)") and not has(r"biaya admin|adminnya|biaya transfer|biaya tarik|ke (?:toko|penjual|kasir|teman|kakak|adik|ibu|ayah)"): own_move=True
    group=has(r"patungan|urunan|share bill|split(?: bill)?|berdua|bertiga|berempat|berlima|berenam|rame rame|ramai ramai|bagi rata|dibagi (?:\w+ )?(?:orang|dua|tiga|empat)|nominal orang") and not has(r"bagian (?:aku|ku)|bagianku|jatah (?:aku|ku)|jatahku|porsiku|porsi aku|share (?:aku|ku)|aku (?:sudah |yang |baru )*(?:talangin|bayarin semua|traktir|transfer|lunas)|aku duluan|pakai "+WALLET+r"(?:ku| aku| sendiri| pribadi)|dibayar sendiri|bayar sendiri|masing masing (?:sudah )?bayar sendiri")
    if has(r"boleh (?:tidak |tidak sih |tidak ya )?(?:aku )?beli|(?:minat|rencana) (?:aku )?(?:makan|beli|jajan|naik|minum|checkout|pesan)|pengin beli|boleh beli|mau beli|kalau beli|kalau aku beli") and not has(r"(?:sudah|akhirnya|malah|berhasil|jadi) (?:aku )?(?:bayar|keluar|lunas|beli)|(?:aku|ternyata) (?:sudah |akhirnya )?(?:lunas|bayar|keluar)"):
        planned_action=True
        recovery=False
    mixed=has(r"(?:bayar|beli|checkout|transfer|lunas) (?:\w+ ){1,14}(?:terus|juga|lalu|sekalian|dan|sama|sekarang|besok|nanti|mau) (?:\w+ ){0,4}(?:mau|rencana|beli|bayar|checkout|transfer|pesan|beliin|pesan)") and len(v3.MONEY.findall(text))>=2 and not partial
    protected_beneficiary=direct and has(r"aku "+ATTR+r"(?:bayarin|beliin|talangin|nalangin|traktir|nraktir|gantiin)|(?:buat|untuk|ke|dari) "+OTHER+r"|pakai "+WALLET+r"(?:ku| aku| sendiri| pribadi)|(?:aku )?yang (?:bayar|transfer|keluar|gantiin) sendiri|aku duluan|aku (?:sendiri|yang) (?:bayar|transfer|keluar|gantiin)|bagianku|jatahku|aku (?:bayar|keluar) sendiri|dari kantong sendiri")
    agency=(nonpersonal and not protected_beneficiary) or gift
    plan_exception=plan and has(r"(?:\w+ ){0,2}(?:aku )?(?:mau|rencana|kepikiran|tertarik|sebaiknya|mending|kalau aku|kalau beli|akan beli|ingin|cek budget|mau beli|langsung ambil)") and not has(r"(?:belum (?:aku )?(?:bayar|lunas)|pesan|order|co|checkout) (?:\w+ ){0,7}(?:gagal|pending|belum bayar|batal|ditolak|belum aku bayar)|pembayaran (?:\w+ ){0,4}(?:belum|pending|batal)|refund|batal$|tidak jadi$")
    planned_debt=has(r"paylater|cicil\w*|nyicil|kredit|pinjol|pinjam\w*|utang|ngutang|angsuran|tenor") and plan and not has(r"^(?:barusan|sudah) (?:aku )?(?:pesan|checkout)|(?:sudah|baru) (?:aku )?(?:bayar|keluar|transfer|lunas)|kemarin (?:aku )?bayar|pembayaran (?:\w+ ){0,3}(?:gagal|pending)")
    plan_exception=plan_exception or (pref and not (out or settled or agency or inward or canceled>=0)) or planned_debt
    reference=unrelated or mixed or (rejection and not recovery) or (uncertain and not recovery) or (value_other and not intended and not direct) or denial
    blocker=reference or ((agency or inward or waiting or canceled>=0 or own_move) and not (recovery or partial or fulfilled))
    names=("money action past settled direct payment consumption completed nonpersonal gift income inward actualpay out future pref intended plan planned_action rejection uncertain unrelated value_other waiting partial fulfilled recovery denial own_move group mixed protected_beneficiary agency plan_exception planned_debt reference blocker")
    state=locals()
    return {name:bool(state[name]) for name in names.split()} | {"canceled":canceled>=0}

# E2: new features only. The legacy normalizer/event() and gate() below stay
# byte-for-byte unchanged, preserving the rule path and the original model's
# feature values. New keys are learned by the fifth TF-IDF block, not vetoes.
def colloquial_cues(text):
    s=normalized(text)
    # Common alternate spellings, not product- or sentence-specific patterns.
    slang={"bli":"beli","belii":"beli","blanja":"beli","mingdep":"minggu depan",
           "ngisi":"isi","ngisii":"isi"}
    s=" ".join(slang.get(w,w) for w in s.split())
    s=re.sub(r"\bpen (?=(?:beli|ambil|checkout|pesan)\b)","mau ",s)
    raw_text=unicodedata.normalize("NFKC",text).casefold()
    def has(p): return bool(_rx(p).search(s))
    def raw(p): return bool(_rx(p).search(raw_text))
    money=bool(v3.MONEY.search(text)) or has(SIMPLE+r"|(?:ceban|goceng|goban|gocap|gopek|cepek|nominal (?:rb|ribu|rebu|k|jt|juta|rupiah|perak))")
    past=has(PAST+r"|kemaren|tadi|baru|earlier|yesterday|last night|bought|paid|spent")
    done=has(DONE+r"|kebeli|kebayar|keluar|sudah|lunas|terbayar|paid|spent|bought")
    future=has(FUT+r"|besok|nanti|bulan depan|minggu depan|next week|later")
    nonact=has(r"tidak jadi|hampir|batal|gagal|refund|retur|belum (?:aku )?(?:bayar|lunas|keluar|beli)|tidak (?:aku )?(?:bayar|lunas|keluar|beli)")
    report=has(r"kata(?:nya)?|bilang|nanya|tanya|contoh|template|scene|kutipan|caption|chat")
    ask=has(r"berapa(?:an)?|bagaimana cara|cara kerja|apa itu|arti")
    third=has(OTHER+r" (?:\w+ ){0,3}(?:bayar|bayarin|beli|beliin|traktir|nraktir|transfer|paid|bought)|(?:dibayar(?:in|kan)?|dibelikan|dibeliin|ditraktir|ditanggung)(?: oleh| sama)? "+OTHER+r"|(?:aku )?(?:dibayarin|dibelikan|dibeliin|ditraktir|dicover|ditanggung)")
    first_beneficiary=has(r"(?:beli(?:in)?|bayar(?:in)?|belikan|traktir|nraktir|nalangin|talangin|mentraktir)(?: \w+){0,5} (?:buat|untuk) "+OTHER+r"|aku (?:\w+ ){0,3}(?:beliin|belikan|bayarin|traktir|nraktir|mentraktir|nalangin|talangin) "+OTHER)
    service=has(r"jajan|ngopi|ngemil|nongkrong|parkir|ngeparkir|fotokopi|fotocopy|print|ngeprint|servis|service|cukur|potong rambut|isi bensin|isi pulsa|isi kuota|laundry|nyuci|ojek|ngojek|naik angkot|makan|minum|sarapan|nonton|bayar sewa|ngegym")
    spending=has(r"kena|habis|keluar|spend|spent|kehabisan|ngabisin|menghabiskan|kepake|kebayar")
    buy=has(r"beli(?:in)?|belikan|checkout|ambil|tebus|pesan|jajan|bayar(?:in)?|lunas|kebeli|bought|buy|paid|pay")
    desire=has(PREF+r"|wishlist|keranjang|naksir|eyeing|worth|wise|kepengen|mending|gas|menarik|tergiur|mau")
    appraisal=has(r"(?:murah|mahal|bagus|menarik|worth|wise|cakep|luc[u]|keren|recommended|tertarik)(?: banget| aja| sih| doang)?|flash sale|diskon tinggal|discount")
    experience=has(r"enak|puas|mantap|nagih|nyesel|menyesal|kecewa|kapok|regret")
    reload=has(r"(?:top up|topup|isi ulang|isi saldo|isi dompet|pindah saldo|mindahin saldo|transfer antar rekening|transfer sendiri|tarik tunai|setor tunai)|(?:isi|top up|topup|pindah|transfer) (?:\w+ ){0,4}(?:saldo|e wallet|ewallet|gopay|ovo|dana|shopeepay|rekening sendiri|rekeningku|tabungan)")
    incoming=has(r"gajian|uang masuk|gaji masuk|saldo masuk|pemasukan|uang saku|bonus cair|ditransfer|transferan masuk|refund|retur|uang kembali|reimburse|terima gaji")
    unpaid=has(r"(?:lagi|sedang|masih) (?:\w+ ){0,2}(?:bayar|checkout|pembayaran)|(?:belum|tidak) (?:\w+ ){0,2}(?:bayar|lunas|keluar)|(?:bayar|tagihan|angsuran|paylater|cicilan) (?:\w+ ){0,4}(?:nanti|besok|bulan depan|minggu depan|jatuh tempo|pending)|(?:nanti|besok|bulan depan|minggu depan) (?:\w+ ){0,3}(?:tagihan|jatuh tempo)")
    idiom=has(r"(?:usaha|perjuangan|kerja keras|belajar|latihan|grinding|begadang|jerih payah|pengorbanan)(?: \w+){0,10} (?:terbayar|membuahkan hasil)|(?:terbayar|membuahkan hasil)(?: \w+){0,8} (?:usaha|perjuangan|jerih payah|kerja keras)")
    flags={
        "colloquial_money_word":has(r"ceban|goceng|goban|gocap|gopek|cepek"),
        "colloquial_spelling_spend":money and raw(r"bli|belii|blanja|ngisi|ngisii|byr|bayarin|ngetraktir"),
        "colloquial_service_past":money and service and past and not (nonact or future or third or report),
        "colloquial_cost_past":money and spending and (past or done) and (service or buy or has(r"kartu|debit|qris|uang|saldo|ongkos|biaya")) and not (nonact or future or reload or incoming or report),
        "colloquial_beneficiary_out":money and first_beneficiary and (past or done) and not (third or nonact or report),
        "colloquial_other_payer":third and (money or past or done),
        "colloquial_implicit_interest":money and (desire or appraisal) and not (past or done or experience or nonact or third or report or ask) and not unpaid,
        "colloquial_saved_item":has(r"wishlist|keranjang|cart|saved item|favorite|favorit") and not (done and has(r"checkout|bayar|lunas|keluar|paid")) and not (nonact or report),
        "colloquial_experience":money and experience and not (future or report or ask or nonact or third) and (past or done or buy or has(r"enak|puas|mantap|nagih")),
        "colloquial_own_money_move":reload and not has(r"biaya admin (?:\w+ ){0,3}(?:keluar|bayar)|(?:bayar|keluar) (?:\w+ ){0,3}biaya admin"),
        "colloquial_money_in":incoming and not has(r"gaji (?:\w+ ){0,4}(?:habis|keluar)|setelah gaji|sesudah gaji"),
        "colloquial_unpaid_or_processing":money and unpaid and not has(r"(?:sudah|baru|kemarin) (?:aku )?(?:bayar|lunas|keluar)|bayar (?:\w+ ){0,2}(?:sudah|lunas)"),
        "colloquial_mixed_english":raw(r"buy|bought|paid|spend|spent|payment|worth|wise|groceries|credit card") and has(r"aku|kemarin|baru|mau|habis|pakai|beli|bayar|nanti|besok|cuma|banget"),
        "colloquial_metaphoric_payoff":idiom and not money,
    }
    return flags

def features(text):
    cues=event(text)
    cues.update(colloquial_cues(text))
    on=sorted(k for k,v in cues.items() if v)
    f=Counter("event:"+k for k in on)
    f.update("both:"+u+":"+v for i,u in enumerate(on) for v in on[i+1:])
    return (*v3.blocks(text),f)

def gate(raw,f):
    # Negative evidence vetoes a debit. A proposal is never a ledger event.
    if raw=="clarify": return raw
    if f["unrelated"] or f["mixed"] or f["denial"]: return "clarify"
    if f["reference"] and not (raw=="purchase" and f["plan_exception"] and not f["uncertain"]): return "clarify"
    if f['planned_action'] and raw=="expense" and not (f["recovery"] or f["partial"]):
        return "purchase" if f["plan_exception"] and not (f["agency"] or f["canceled"] or f["waiting"] or f["inward"] or f["rejection"]) else "clarify"
    if raw=="expense":
        if f["group"]: return "clarify"
        if f["blocker"] or f["own_move"] or (f["canceled"] and not f["recovery"]): return "clarify"
        if (f["gift"] or f["inward"] or f["agency"]) and not f["recovery"]: return "clarify"
        if f["waiting"] and not (f["partial"] or f["fulfilled"] or f["recovery"]): return "clarify"
        if f["intended"] and not (f["out"] or f["settled"]): return "clarify"
        if not (f["completed"] or f["out"] or (f["direct"] and f["payment"]) or (f["consumption"] and f["money"] and (f["past"] or f["settled"]))): return "clarify"
        if f["consumption"] and not (f["money"] or f["payment"] or f["out"]): return "clarify"
    elif f["nonpersonal"] and not (f["direct"] or f["protected_beneficiary"]) and not f["plan_exception"]: return "clarify"
    elif (f["agency"] or f["waiting"] or f["canceled"] or f["inward"]) and not f["plan_exception"]: return "clarify"
    return raw

