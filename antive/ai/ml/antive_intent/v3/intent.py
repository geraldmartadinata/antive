"""Compact Antive v3 intent model. Runtime: Python stdlib only."""
from collections import Counter
from functools import lru_cache
from math import exp, isfinite, log, sqrt
from pathlib import Path
import json
import re
import unicodedata

LABELS = ("clarify", "expense", "purchase")
ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "model.json"
MAX_CHARS = 500
NUM = re.compile(r"\d+(?:[.,]\d+)*")
TOKEN = re.compile(r"[a-z]+|[?!.;:,]")
REP = re.compile(r"([a-z])\1{2,}")
# Light normalization, not stemming: retain tense, speaker, contrast, negation and questions.
VARIANTS = {
    "aku":"gw gue gua gwa w sy saya aq aing diriku",
    "belum":"blm belom blom belom blom belom belom blom",
    "sudah":"udah udh dah ud uda udahh sdh usai telah",
    "tidak":"ga gk nggak enggak engga ngga ngga kaga kagak gak ngk g ngak nda ndak tak enggak ngga gaak",
    "bukan":"bkn bukannya",
    "jangan":"jgn jangann",
    "mau":"mo mw pengen pengin pgn pingin kepengen kepingin ingin hendak minat niat berniat mauu",
    "nanti":"ntar entar ntaran ntr kelak later",
    "besok":"bsk bsok esok lusa",
    "tadi":"td barusan barusan tadiiii",
    "kemarin":"kemaren kmrn semalem semalam smalem",
    "habis":"abis abs",
    "beli":"bl membeli belanja beliin belinya beliinn",
    "bayar":"byr byar membayar ngebayar bayarin bayarnya bayarinn",
    "terbayar":"dibayar kebayar dibayarkan pembayarannya",
    "lunas":"lunasin lunasin melunasi pelunasan settle settled paid",
    "pesan":"pesen pesenin pesanan memesan order mesen",
    "checkout":"co cekot c/o cekout cekaut checkot",
    "ambil":"ngambil mengambil angkut",
    "catat":"catet catetin catetin catatkan dicatat dicatet mencatat rekam log nyatet",
    "masukkan":"masukin masukkin masukin masukin masukin masukin tambahin",
    "kalau":"kalo klo kl kalo klu kalo",
    "karena":"krn gara",
    "pakai":"pake pke memakai",
    "uang":"duit uangnya duid",
    "teman":"tmn temen kawan sahabat bestie temenku kawanku sahabatku tmnku doi",
    "ibu":"nyokap emak mama nyokapku",
    "ayah":"bokap papa",
    "kakak":"kak kaka abang kakakku",
    "adik":"adek adikku",
    "dia":"beliau dy doi",
    "yang":"yg yng",
    "aku":"aku gw gue gua gwa w sy saya aq aing diriku",
    "cuma":"cuman hanya sekadar sekedar doang cm cmn",
    "tetapi":"tapi tp tpi namun",
    "rencana":"rencananya rencanakan merencanakan direncanakan calon planning wishlist",
    "pertimbangkan":"pertimbangin pertimbangkan menimbang menimbang mempertimbangkan mikir mikirin kepikiran kepikiran dilema",
    "cek":"cekin check ngecek periksa memeriksa evaluasi evaluate",
    "simulasi":"simulasikan simulasiin estimasikan hitung itung itungin hitungin",
    "cukup":"muat sanggup mampu keterjangkauan terjangkau",
    "jadi":"jdi jd",
    "berhasil":"sukses suksesnya berhasil approved confirmed captured berhasil suksesnya",
    "selesai":"selese beres kelar selesai terselesaikan",
    "pending":"menunggu nunggu tertunda proses diproses awaiting hold",
    "gagal":"ditolak gagal failed decline declined ditolak",
    "batal":"dibatalkan dibatalin batalin kuurungkan urungkan skip dibatalkan dibatalin",
    "refund":"pengembalian direfund dibalikkan dibalikin rollback reversal",
    "keluar":"ngeluarin ngeluarin keluarin pengeluaran terdebit terdebet kepotong terpotong kedebet didebet terdebet terpakai kepake kepakai",
    "harga":"harganya seharga harga nominal senilai",
    "info":"informasi katalog brosur infonya etalase referensi",
    "lihat":"liat ngeliat melihat melirik",
    "kata":"katanya dibilang bilang",
    "tunai":"cash kontan kes kas",
    "kartu":"debit kredit",
    "transfer":"trf tf mentransfer",
    "simpan":"simpen",
    "sebelum":"sblm",
    "setelah":"setelahnya sesudah abisn",
    "paket":"pkt",
    "bingung":"lupa bingung ragu",
    "atau":"apaatau",
    "cicil":"cicilan mencicil angsuran",
}
NORM = {token: main for main, words in VARIANTS.items() for token in (main+" "+words).split()}
TAG_GROUPS = {
 "me":"aku kita", "other":"teman kakak adik ibu ayah dia mereka sepupu tante paman orang lain",
 "plan":"mau rencana pertimbangkan ngincer incar minat tertarik naksir",
 "prep":"sebelum", "future":"besok nanti bakal akan mendatang gajian payday",
 "hyp":"kalau misal misalnya seandainya andai andaikan mending andaikan ibarat",
 "budget":"cukup simulasi anggaran budget bandingin bandingkan layak worth aman keterjangkauan mampu",
 "ask":"apakah apakahkah apakah gmn gimana bagaimana kenapa mengapa kapan tanya",
 "past":"tadi kemarin barusan habis semalam lalu",
 "done":"sudah lunas selesai berhasil struk kuitansi kwitansi nota receipt terbeli terbayar",
 "pay":"bayar transfer pembayaran transaksi gesek qris keluar", "buy":"beli pesan checkout ambil pembelian tebus nebus",
 "method":"tunai kartu ewallet", "log":"catat catatan masukkan rekam log riwayat",
 "not":"tidak belum bukan jangan tanpa", "stop":"batal refund gagal pending",
 "info":"info harga lihat kata foto gambar link contoh screenshot promo",
 "unsure":"bingung entah lupa yakin status belumjelas",
 "contrast":"tetapi ternyata malah justru akhirnya nyatanya eh melainkan",
 "altern":"atau", "just":"cuma", "uncertain":"mungkin kayaknya",
 "need":"butuh perlu", "money":"nominalangka", 
}
TAGS = {w:t for t,ws in TAG_GROUPS.items() for w in ws.split()}
BUY_PAY={"buy","pay","done","log","stop","plan"}
STATE={"me","other","not","stop","past","done","future","hyp","plan","ask","unsure","log","budget","prep","info","contrast","altern","just"}
CLITIC = re.compile(r"^ku(beli|bayar|tebus|lunasi|lunasin|pesan|ambil|transfer|catat|keluarin|bayarkan)$")
def normalized(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = REP.sub(r"\1\1", text)
    return " ".join(NUM.sub(" nominalangka ",text).split())
def word_sequence(raw):
    # represent clitics as an actor and action instead of dropping ownership.
    out=[]
    for tok in TOKEN.findall(raw):
        m=CLITIC.match(tok)
        if m:
            out.extend(("aku",NORM.get(m[1],m[1])))
        else:
            if tok.endswith("ku") and tok[:-2] in ("teman","sahabat","kakak","adik","sepupu","saldo","uang","duit"):
                tok=tok[:-2]
            out.append(NORM.get(tok,tok))
    return out
def shingles(tokens, widths, prefix=""):
    n=len(tokens)
    return Counter(prefix+"|".join(tokens[i:i+k]) for k in widths for i in range(n-k+1))
def base_blocks(text):
    raw=normalized(text)
    chars=" "+raw.replace("nominalangka","0")+" "
    c=Counter(chars[i:i+n] for n in (2,3,4,5) for i in range(len(chars)-n+1))
    seq=word_sequence(raw); w=shingles(seq,(1,2,3))
    ordered=[(i,t,TAGS[t]) for i,t in enumerate(seq) if t in TAGS]
    # Ignoring product/filler tokens in the semantic channel makes it possible
    # to see a past-tense cue *after* a long product name. Word & char channels
    # retain the original context, including words outside this small lexicon.
    tags=[tag for _,_,tag in ordered if tag not in {'method','money'}]
    sig=shingles(tags,(1,2,3),"t:")
    # Phrase-level features learn that "belum bayar" differs from "sudah bayar".
    negs={"tidak","belum","bukan","jangan","tanpa"}
    for j,(i,t,tag) in enumerate(ordered):
        if tag in BUY_PAY:
            prev=[(u,s) for k,u,s in ordered[:j] if i-k<=9 and s in STATE]
            after=[(u,s) for k,u,s in ordered[j+1:] if k-i<=9 and s in STATE]
            for u,s in prev[-3:]:
                sig["prev:"+s+">"+tag]+=1
                if u in negs: sig["neg:"+u+">"+tag]+=1
            for u,s in after[:3]:
                sig["post:"+tag+">"+s]+=1
                if u in negs: sig["negpost:"+tag+">"+u]+=1
        if tag=="not":
            sig["negtype:"+t]+=1
    transitions = [i for i,t in enumerate(seq) if TAGS.get(t)=="contrast"]
    if transitions:
        latter=[a for i,_,a in ordered if i>transitions[-1] and a not in {"method","money"}]
        sig.update(shingles(latter,(1,2,3),"last:"))
    if not tags: sig["no-semantic-cues"]+=1
    if "?" in seq: sig["question-mark"]+=1
    return (c,w,sig)


# V3: extend soft lexical cues. Roles are directional: paid/paid for me and
# outgoing/incoming are not synonyms. Preserve event evidence in word n-grams.
for canonical, variants in {
    "makan":"mkn mam mamam maksi makanannya makanannya kumakan makannya breakfast sarapan lunch dinner makanlah",
    "jajan":"jajanin jajanku jajannya ngemil nyemil kudapan ngemilnya ngunyah nyicip nyobain nyobainnya nyantap menyantap cobain",
    "minum":"ngopi ngopinya ngopi2 ngafe ngafein ngopi-ngopi nyeruput ngeteh",
    "naik":"naek naik naikkin ngojek",
    "pakai":"pake make pakai memakai pakek pakein menggunakan",
    "biaya":"biayanya kena kenanya abisnya habisnya ngabisin habisin habisnya tarif bertarif ongkos ongkosnya modal jatohnya",
    "penghasilan":"income gaji honor upah komisi pemasukan penjualan bayaran pendapatan dijual menjual jual jualan jualin kujual",
    "pemberi":"pembeli pembelinya pelanggan pelangganmu customer klien client konsumen pembeliku",
    "menerima":"terima nerima dikirim dikirimi dikirimin ditransfer ditransferin ditf dikasih dikasihin diberikan diberi terima menerima dibeliin dibelikan dibayarin dibayarkanoleh ditraktir ditraktirin ditraktirnya digantiin digantikan ditalangin disubsidi disponsorin dibayari ditanggung",
    "masuk":"masuk dikreditkan cair nambah bertambah bertambahnya terkredit",
    "gratis":"free gratis gratisan cuma-cuma hadiah bonus disubsidi gratisan",
    "kembali":"balik kembali dibalekin balikin diretur kembali dikembalikan",
    "berkurang":"berkurang ketarik ditarik terpotong tertarikdana potongan kepake kepotong kupakai berkurangnya kepotongnya berkurang berkuranglah debitnya diambil terpotong",
    "kasih":"kasih membayarkan transferkan setorkan setor ngasih kuberikan memberikan serahkan kirim ngirim kirimin",
    "gantiin":"gantikan talangin nalangin talangi ganti mengganti menggantikan gantiin bayarin traktir nraktir membayari menalangi traktirin bayarin",
    "kakak":"kakakku kaka kak abang abangnya kakaknya abangku masnya",
    "oranglain":"panitia bos kantor perusahaan sponsor ortu saudara pacar pacarku istriku suami suamiku rekan kolega dia ayahku bundaku nyokapnya bosku",
    "mahal":"lumayan murah meriah enak enakan enaknya nikmat mantul mantep enakkk nikmat banget bgt doang seenak",
    "uang":"duit dana uang uangku uangnya duid duitku dananya saldoku rekeningku dompetku danaku",
    "sekarang":"skrg tadiini hariini",
    "ragu":"ragu gatau belumyakin bingung nggaktau",
    "gagal":"failed ditolak ditolak batalin gagal gagal ditangguhkan hangus",
    "pending":"ketahan tertahan diproses dipending diproses menunggu",
    "berhasil":"sukses berhasil success approved suksesnya berasil kelar dikonfirmasi",
    "batal":"dibatalkan cancel dibatalin dicancel gajadi urung kuurungkan batalin",
    "terbayar":"dibayar kebayar kubayarin terbayarkan terbeli kebeli lunasnya",
    "lunas":"melunasi lunasi melunasin lunasin lunas lunaslah lunasin dibayarsemua",
    "keluar":"keluar keluarin dikeluarkan habiskan terdebit terdebet didebit terpotong",
    "tadi":"td tdnya barusan tadi barusann tdii tdi",
    "malam":"malam malem",
    "nanti":"ntar nanti ntaran nnti ntr nti nanti",
    "sudah":"sudah udh dah udah uda ud udaa sdh selesaiin kelar",
    "sebelum":"sblm sebelum sebelom",
    "mau":"ingin pngn kepengen pengin pengen pgn berminat berniat tertarik pengenbeli pengennya kepengin mo mw bakal",
    "kalau":"kalo klo kl kalo kalopun jk jika bila",
    "bayar":"byr byar membayar ngebayar ngelunasin membayar byrnya bayarannya bayarnya bayarin",
    "pesan":"pesan pesen pesanin dipesan dipesen mesen pesen order ngorder",
    "beli":"beli belanja beliin belinya membeli bl belikan berbeli berbelanja",
    "tidak":"gausah gkusa gak ga gk enggak ngga engga nggak bukanlah gaak ndak tdk gakkk kagak kaga tak g ngk ngak",
    "simulasi":"hitung hitungkan estimasikan periksa evaluasikan simulasiin ngitung cobaestimasi itung",
    "kutipan":"contohnya novelnya dialognya ceritanya katalog contoh sekadar kutipan misalkan latihan cerita novel dialog draft demo iseng fiktif simulasicontoh",
    "lihat":"liat ngeliat perhatikan melirik nemu nemuin terlihat melihat lihatlihat",
    "tarik":"menarik mengambilcash ambiltunai tarik narik",
}.items():
    for token in (canonical+" "+variants).split():
        NORM[token] = canonical
TAGS.update({
    "makan":"consume","jajan":"consume","minum":"consume","naik":"ride",
    "pakai":"use","penghasilan":"income","pemberi":"buyer","menerima":"receive",
    "masuk":"in","berkurang":"out","gratis":"free","kembali":"return",
    "kasih":"give","gantiin":"give","kakak":"other","oranglain":"other",
    "mahal":"review","biaya":"cost","dari":"from","ke":"to","untuk":"for","buat":"for",
    "dengan":"with","dengan":"with","sama":"with","oleh":"by","itu":"dem",
    "kutipan":"quote","ku":"me","sekarang":"now","belakangan":"past",
    "baru":"recent","kemarin":"past","ragu":"unsure","kebeli":"done","nanti":"future",
})
STATE.update("from to for by quote income receive free return near buyer".split())
BUY_PAY.update("consume ride give out in".split())
MONEY = re.compile(
    r"(?<![\w])(?:rp\.?\s*\d+|\d+(?:[.,]\d+)?\s*(?:rb|ribu(?:an)?|rebu|k|jt|juta(?:an)?|rban|rupiah|perak|kilo)\b|"
    r"\d{1,3}(?:\.\d{3})+|\d{4,}|(?:satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|seratus|sepuluh|belas|puluh)\s+(?:ribu|juta)\b)", re.I)
# Trained feature channel, not a fixed list of names/prices. The same evidence
# policy is also evaluated as a selective abstention layer on development.
def evidence(text):
    tok = word_sequence(normalized(text))
    s = " ".join(w for w in tok if w not in ".,?:;!")
    def has(pattern):
        return re.search(r"\b(?:"+pattern+r")\b",s) is not None
    tagset = {TAGS.get(t) for t in tok}
    money=bool(MONEY.search(text))
    plan=has(r"mau|rencana|berencana|sebelum|mengincar|pertimbangkan|kalau|andai|misal|pendapatmu|menurutmu|simulasi|mending|gimana|kapan|worth|layak|tertarik|incar|ngincer|berniat|pingin|sanggup|cukup|berniat|beli sekarang atau|bisa beli|besok|bulan depan|akan|nanti|bakal|pikirin|mikir|membandingkan")
    past=has(r"kemarin|tadi|habis|baru|sudah|barusan|hari ini|pagi ini|siang ini|malam ini|sekarang|lalu|semalam|pas pulang")
    done=has(r"sudah|lunas|berhasil|terbayar|selesai|terverifikasi|terbeli|berkurang|keluar|sukses|tercatat|kepake|kebeli")
    expense_action=has(r"bayar|beli|pembelian|transaksi|transfer|checkout|ambil|kasih|serahkan|gantiin|terbayar|lunas|pembayaran|belanja|keluar|berkurang|jajan|tebus|nebus|pengeluaran|habis|pakai")
    paid=has(r"bayar|terbayar|lunas|transfer|berkurang|keluar|gantiin|kasih|debet|autodebet|cash|tunai|qris|pembayaran|top up|debit otomatis|setoran|debet otomatis|nota|struk|biaya awal")
    consumed=has(r"makan|jajan|minum|naik|potong rambut|cukur|nongkrong|ojek|gojek|ojol|parkir|ngisi|isi bensin|nonton|laundry|parkir|bensin|mampir|service|servis|ojek|cuci motor|cuci mobil|fotokopi|pulang pakai|pulang naik|sarapan|nyalon|camilan|beliin|taksi|angkot|ojol|taksi|tiket")
    expressed=has(r"aku (?:yang |sudah |tadi |baru |akhirnya |malah |sendiri |juga ){0,4}(?:lunas|bayar|transfer|beli|kasih|gantiin|tebus|keluar|pakai|pesan|checkout|ambil)|(?:lunas|bayar) pakai uang (?:aku|sendiri)|uang aku (?:sudah )?keluar|aku sendiri|aku yang (?:keluar|bayar|gantiin)|(?:sudah|tadi) aku (?:gantiin|transfer|kasih|terbayar)|(?:dari|pakai) (?:saldo|uang|rekening|dompet) (?:aku|sendiri)|dari kantong")
    # A second-party mention alone is not sufficient to abstain. Check whether
    # the user paid a beneficiary vs. another person paid on the user's behalf.
    other=has(r"teman|ayah|kakak|adik|ibu|sepupu|oranglain|tante|mereka|pembeli|pemberi|dia|orang lain|paman|orang tua|cowokku|cewekku|anaknya|orangtuaku|bosku|pembelinya")
    social=has(r"pinjam|minjem|minjam|dipinjamkan|dipinjemin|pinjem|cuma pakai|sekadar pakai")
    gift=has(r"menerima|gratis|dibayarin|hadiah|dibelikan|dibiayai|dibayar oleh|talangin sama|dikasih|ditraktir|ditalang|dibayari|ditanggung|dapat traktiran|traktiran|tanpa bayar|tanpa biaya|bebas biaya|bayarin aku|bayar buat aku")
    if has(r"gratis (?:ongkir|ongkirnya|kirim|ongkos kirim|pengiriman)|(?:ongkir|ongkirnya) gratis") and expressed and paid:
        gift=False
    inward=has(r"penghasilan|pemberi|dagang|jualan|terjual|mengirimiku|masuk (?:lagi )?(?:ke|dari)|(?:saldo|rekening|uang|dompet|dompetku) (?:tadi |akhirnya |sudah |baru |aku ){0,3}masuk|(?:transfer|kasih|bayar|terbayar|kirim|lunas) (?:\w+ ){0,4}(?:ke|buat|untuk|sama) (?:rekening |dompet |saldo )?aku|(?:toko|dia|pemberi) (?:sudah |baru |tadi ){0,3}transfer|dapat (?:transfer|kiriman|uang|bayaran)|ditransfer|(?:masuk|terima) (?:uang|transfer|bayaran)|cashback cair")
    undone=has(r"batal|refund|gagal|pending|kembali (?:semua|penuh|lagi|seluruhnya|ke|utuh)|(?:uang|saldo|pembayaran|uangnya|saldo aku) (?:tadi |malah |akhirnya |langsung |baru |sudah ){0,4}kembali|belum (?:berhasil|masuk|bayar|terbayar|beli|checkout|ditagih|jelas|lunas|terkonfirmasi|dikonfirmasi|keluar)|tidak (?:jadi|beli|bayar|pernah|keluar|terbayar|ambil|berhasil)|bukan aku yang|(?:salah|keliru) (?:pencet|klik|catat)|jangan (?:dulu )?(?:catat|masukkan|masuk|simpan)|belum (?:aku )?(?:jadi |bisa )?(?:beli|bayar)|tidak jadi|tidak aku (?:beli|bayar)")
    recovery=has(r"(?:akhirnya|malah|tetapi|sekarang|eh|lalu|ternyata|jadinya|nyatanya|setelahnya|namun) (?:\w+ ){0,6}(?:lunas|berhasil|sudah (?:aku )?(?:bayar|beli)|aku (?:bayar|gantiin|lunas|beli)|bayar (?:pakai |tunai|kartu)|tebus)") and not has(r"(?:refund|kembali|gagal|belum bayar|batal)(?: \w+){0,4}$")
    quote=has(r"kutipan|tertulis di|kata .* ke aku|di grup|templat|template|tugas|soal latihan|di menu|cuma tanya|cuma info|sekedar|sekadar|tag price|harga katalog|bukan transaksi|baru lihat|tanpa transaksi|baru lihat|screenshot|papan menu|cuma lihat|cuma cek|info aja")
    doubt=has(r"belum tahu|lupa (?:apakah|sudah)|atau belum|tidak yakin|tidak inget|ragu|masih dicek|masih diverifikasi|belum pasti|entah|belum tentu|tidak ingat|belum bisa dipastikan|tidak jelas|belum jelas")
    both=has(r"(?:sudah|tadi|kemarin) (?:\w+ ){0,6}(?:bayar|beli|checkout|transfer|lunas|terbayar) (?:\w+ ){0,14}(?:dan|besok|sekarang|nanti|juga|sekaligus|terus|lagi|lalu) (?:\w+ ){0,5}(?:mau|rencana|pertimbangkan|cek) (?:\w+ ){0,4}(?:beli|bayar|pesan|ambil|checkout|cicil)") and len(MONEY.findall(text))>=2
    # Avoid overriding clear self reimbursement with mention of a prior payer.
    recipient=has(r"(?:buat|untuk|ke) (?:teman|ibu|ayah|adik|kakak|oranglain|tante|sepupu|mereka|dia)|(?:beli|gantiin) (?:teman|ibu|ayah|adik|kakak|oranglain)") and expressed
    later_self=has(r"(?:tetapi|akhirnya|malah|jadi|sekarang|ternyata|aku juga) (?:\w+ ){0,3}aku (?:\w+ ){0,2}(?:bayar|beli|gantiin|lunas)|aku (?:sudah |tadi |yang |baru ){0,3}(?:gantiin|kasih)|aku yang (?:bayar|transfer|lunas|gantiin)|bukan (?:kakak|teman|dia) aku")
    other_payer=(other and not (recipient or later_self) and (not expressed or has(r"(?:kakak|adik|ibu|ayah|tante|sepupu|teman|oranglain|dia) (?:aku |yang |tadi |telah |sudah |baru |ikut ){0,5}(?:bayar|beli|lunas|terbayar|transfer|pesan|makan|minum|ambil|checkout|jajan)|terbayar (?:oleh |sama )?(?:teman|oranglain|ibu|adik|kakak|dia)")))
    inferred=bool(consumed and money and (past or has(r"biaya|mahal|habis|kena|terasa|seporsi|aja")) and not paid)
    if has(r"(?:pengiriman|barang|pesanan|paket) (?:belum|pending)|pending (?:barang|dikirim|diantar|pengiriman|pengantaran)|tinggal pending") and (paid and done):
        undone=False
    if has(r"(?:cuma|hanya) (?:daftar|brosur|harga)|pinjam|minjam|meminjam|dipinjamkan|minjem|dipinjemin"):
        quote=True
    if has(r"bagianku|bagian aku|share aku|porsi aku|porsiku|aku (?:traktir|gantiin)") and not gift:
        other_payer=False
    if has(r"(?:tidak jadi|gagal|batal|pending) (?:\w+ ){0,6}(?:akhirnya|malah|jadi|ternyata|kemudian|tetapi|berhasil|lunas) (?:\w+ ){0,4}(?:lunas|berhasil|sudah bayar|bayar|terbayar|berkurang)") and not has(r"(?:refund|kembali|gagal|belum bayar|batal)(?: \w+){0,3}$"):
        recovery=True
    risky=bool((gift or inward or other_payer or quote or doubt or undone or social) and not recovery)
    missing=bool(consumed and not money and not paid and not has(r"beli|checkout|bayar|kuambil"))
    if consumed and not has(r"makan|jajan|naik|ngopi") and has(r"botol minum|tempat minum|meja makan|uang makan|peralatan makan"):
        consumed=False
        missing=False
        inferred=False
    return dict(money=money,plan=plan,past=past,done=done,action=expense_action,paid=paid,consumed=consumed,
                expressed=expressed,other=other,gift=gift,inward=inward,undone=undone,recovery=recovery,
                quote=quote,doubt=doubt,both=both,recipient=recipient,later_self=later_self,other_payer=other_payer,
                inferred=inferred,risky=risky,missing=missing)

def context_features(f):
    cues=Counter("flag:"+key for key,value in f.items() if value)
    on=sorted(k for k,v in f.items() if v)
    cues.update("and:"+a+"+"+b for i,a in enumerate(on) for b in on[i+1:])
    return cues

def blocks(text):
    return (*base_blocks(text),context_features(evidence(text)))

def gated(base_label, f, policy):
    if policy == "model":
        return base_label
    if f["both"] or (base_label=="purchase" and f["doubt"]):
        return "clarify"
    if base_label == "expense" and (f["risky"] or f["missing"]):
        return "clarify"
    if policy == "strict" and base_label == "expense" and not (f["inferred"] or f["paid"] or (f["action"] and (f["past"] or f["done"]))):
        return "clarify"
    return base_label

def raw_scores(text, model):
    scores = list(model["intercept"])
    for counts,block in zip(blocks(text),model["blocks"]):
        if not block: continue
        rows=block["vocab"]
        matched=[((1+log(cnt))*v[0],v) for key,cnt in counts.items() if (v:=rows.get(key)) is not None]
        norm=sqrt(sum(x*x for x,_ in matched))
        if not norm: continue
        for x,v in matched:
            for j in range(3):
                scores[j]+=x*v[j+1]/norm
    return scores
def probabilities(text, model):
    s=raw_scores(text, model)
    m=max(s)
    exp_s=[exp(x-m) for x in s]
    z=sum(exp_s)
    return [x/z for x in exp_s]
def decide(p, threshold):
    j=max(range(3),key=p.__getitem__)
    label=LABELS[j]
    return label if label!="clarify" and p[j]>=threshold[label] else "clarify"
@lru_cache(maxsize=1)
def load(path=MODEL_PATH):
    with Path(path).open(encoding="utf-8") as file:
        m=json.load(file)
    if m.get("schema")!="antive-v3-1" or tuple(m.get("labels",[]))!=LABELS: raise ValueError("bad schema")
    if len(m["blocks"])!=4 or m["policy"] not in ("model","selective","strict") or not any(m["blocks"]) or len(m["intercept"])!=3: raise ValueError("bad dimensions")
    if any(not isfinite(x) for x in m['intercept']): raise ValueError("bad intercept")
    for block in m["blocks"]:
        if block is None: continue
        if not block["vocab"] or any(len(v)!=4 or any(not isfinite(x) for x in v) or v[0]<=0 for v in block["vocab"].values()): raise ValueError("bad block")
    if any(not 0<=m["thresholds"][a]<=1 for a in ("expense","purchase")): raise ValueError("bad thresholds")
    return m

def analyze(text, *, model_path=MODEL_PATH):
    """Offer a route, never a transaction authorization."""
    def result(intent, reason):
        return {"intent": intent, "reason": reason, "inferred":reason=="inferred_spend",
                "requires_confirmation":True}
    if not isinstance(text,str) or not text.strip() or len(text)>MAX_CHARS:
        return result("clarify","needs_context")
    try:
        m = load() if model_path==MODEL_PATH else load(model_path)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return result("clarify","unavailable")
    f=evidence(text)
    base=decide(probabilities(text,m),m["thresholds"])
    action=gated(base,f,m["policy"])
    if action=="clarify": return result(action,"blocked" if base!="clarify" else "needs_context")
    return result(action,"inferred_spend" if action=="expense" and f["inferred"] else "model")

def predict_intent(text, *, model_path=MODEL_PATH):
    return analyze(text, model_path=model_path)["intent"]
