from pathlib import Path
import csv
from random import Random

from antive.intent import LABELS, normalized_text

SEED = 20261206
ITEMS = (
    ("nasi padang", "28rb"), ("charger", "Rp149.000"), ("HP bekas", "1,5jt"),
    ("helm", "185 ribu"), ("sepatu", "349k"), ("obat flu", "38.000"),
    ("buku kuliah", "96rb"), ("paket data", "Rp52.000"), ("jaket", "210 ribu"),
    ("tiket kereta", "115k"), ("headset", "198rb"), ("mouse", "Rp89.000"),
    ("tas kerja", "320 ribu"), ("kopi", "Rp24.000"), ("kursi", "575k"),
    ("monitor", "1,1 juta"), ("baterai", "74rb"), ("baju", "Rp130.000"),
    ("kacamata", "690 ribu"), ("rice cooker", "389k"), ("kabel USB", "45rb"),
    ("botol minum", "Rp79.000"), ("top up listrik", "100.000"), ("karcis parkir", "5rb"),
    ("power bank", "234k"), ("vitamin", "Rp57.000"), ("rak buku", "152 ribu"),
    ("kursus online", "425rb"), ("meja lipat", "275k"), ("stiker", "Rp9.000"),
)

TRAIN = {
    "purchase": (
        "mau beli {item} {price}", "pengen ambil {item} harga {price}",
        "cek dulu kalau beli {item} {price}", "aku lagi mikir beli {item} {price}",
        "rencana beli {item} besok, {price}", "boleh cek {item} {price} buat pas gajian?",
        "bakal beli {item} {price} kalau cukup", "kepikiran checkout {item} {price}",
        "kalau ambil {item} {price} sekarang masih cukup nggak?", "sanggup ga beli {item} {price}",
        "gw mau masukin {item} {price} ke rencana", "besok baru mau bayar {item} {price}",
        "simulasikan pembelian {item} {price}", "bisa bandingin bayar {item} {price} hari ini atau besok?",
        "{item} lagi promo {price}, mending tunggu sampai gajian?", "bikinin simulasi cicilan buat {item} {price}",
        "belum checkout nih, cek {item} {price}", "hitung kalau nanti jadi beli {item} {price}",
        "aku perlu ganti {item} seharga {price}, bisa dibeli sekarang?", "apa budget ku muat untuk {item} {price}?",
    ),
    "expense": (
        "tadi beli {item} {price}", "kemarin bayar {item} {price}", "barusan keluar {price} buat {item}",
        "sudah bayar {item} {price}", "udah checkout {item} {price}", "catat {item} yang kubeli {price}",
        "tolong masukin pengeluaran {item} {price}", "pengeluaran hari ini {item} {price}",
        "beli {item} {price}, simpan ke riwayat", "saldoku kepotong {price} untuk {item}",
        "lunas {item} {price} siang ini", "uang yang kepakai buat {item} {price}",
        "keluar {price} buat {item} pagi ini", "ada transaksi {item} {price}, sudah dibayar",
        "struk {item} {price}, catetin ya", "abis bayar {item} {price}",
        "{item} {price} transaksinya sukses, tambahkan ke catatan", "{price} buat {item} yang udah aku ambil",
        "simpan sebagai belanja hari ini {item} {price}", "transfer untuk {item} {price} sudah masuk",
    ),
    "clarify": (
        "{item} senilai {price}", "{price} {item}", "{item} sekitar {price}", "berapa {item} {price}?",
        "harga {item} {price}", "{item}, catatan harga {price}", "{item} kira-kira {price} sih",
        "{item} / {price}", "beli {item} {price}", "{item} {price}, gimana?",
        "{item} {price} dan {other} {other_price}", "tadi beli {item} {price} tapi mau beli {other} {other_price}",
        "mau cek {item} {price}, kemarin beli {other} {other_price}", "bantu aku soal {item} {price}",
        "ada {item} {price} info aja", "nulis {item} sama {price} dulu", "riwayat harga {item} {price}",
        "{item} {price}, ini masuk mana?", "rincian {item} seharga {price} sama {other}",
        "udah atau mau beli {item} {price}",
    ),
}

VALIDATION = {
    "purchase": (
        "kalau gue jadi pesan {item} hari ini, {price} masih aman?", "bantu bandingin {item} {price} sebelum kupesan",
        "usul belanja berikutnya {item} {price}, cek ruangnya dong", "besok kepingin checkout {item} {price}",
        "lagi mempertimbangkan {item} {price} buat bulan depan", "sebelum bayar {item} {price} aku cek dulu",
        "budget masih cukup buat ngambil {item} {price}?", "masukin rencana pengeluaran mendatang {item} {price}",
        "belum transfer yang {item} {price}, tolong cek muat ga", "klo smpe gajian beli {item} {price} gmn",
        "rencana pesan {item} {price}, cocokkan dengan saldo", "mikirin {item} {price}, nanti belinya kalau cukup",
    ),
    "expense": (
        "habis checkout {item}, total tagihan {price}", "{item} dibayar lewat QR, {price}",
        "uang tunai kepake {price} buat {item}", "masukkin {item} {price} ke log belanja",
        "tolong rekam dana keluar {price} untuk {item}", "{item} {price}, sudah diambil pulang",
        "gue ngeluarin {price} buat {item} semalem", "pas sarapan aku bayar {price} untuk {item}",
        "bukti pembayaran {item}: {price}, udh beres", "sekadar catat: tadi ada {item} {price}",
        "setoran ke toko buat {item} {price} berhasil", "nota {item} {price} buat dicatat",
    ),
    "clarify": (
        "gambar {item} dan harga {price}", "{item} di toko dekat kos, {price}", "info {item} ({price})",
        "{price} atau {other_price} untuk {item}?", "apakah {item} ini bagus, {price}?",
        "cari tahu {item} {price} sama {other} {other_price}", "harga pasar {item}: {price}",
        "sudah punya {item} tapi pengin beli {other} {other_price}", "kalau ini saja {item} {price}",
        "foto nota {item} yang harganya {price}, mau cek {other}", "list {item} {price} {other} {other_price}",
        "{item} nominal {price}, belum pilih mau diapain",
    ),
}

TEST = {
    "purchase": (
        "lagi mikir ambil {item} {price}", "{item} {price} masuk daftar beli minggu depan, hitung dong",
        "tolong lihat aku mampu ambil {item} {price} sebelum tanggal gajian", "jadi kalau pesan {item} {price} gimana budgetnya?",
        "cek buat besok ya {item} {price}, aku belum bayar", "coba hitung opsi tunggu untuk {item} {price}",
        "ngincer {item} {price}; ada uangnya nggak kalau jadi?", "aku kepikiran order {item} {price} pas terima uang saku",
        "anggap aku bakal keluar {price} buat beli {item} pekan depan", "plannya {item} {price}, aman buat pos fleksibel?",
        "gw lg nyusun rencana bt {item} {price}", "simulasi dulu buat {item} {price} sebelum checkout",
        "boleh gak besok checkout {item} {price}?", "belum jadi ambil {item} {price}, dana belanjaku cukup?",
        "{item} harga {price}, sebaiknya bayar sekarang atau tunggu pemasukan?", "aku butuh segera beli {item} {price}, cek budget",
        "berminat ganti {item} {price}, coba periksa anggaranku", "mungkin minggu ini ambil {item} {price}, cek dampak ke tabungan",
    ),
    "expense": (
        "hari ini habis {price} untuk {item}", "buat riwayat ya, {item} {price} dibayar tunai",
        "transaksi {item} senilai {price} berhasil", "saldo berkurang {price} buat bayar {item}",
        "lunasin {item} tadi {price}", "total bayar di kasir {price} untuk {item}, masukin log dong",
        "yang {item} {price} itu udh kebayar", "gw semalam ngeluarin {price} buat {item}",
        "nambah catatan belanja: {price} {item}", "{item} udah kebeli nih {price}, simpen",
        "berapa sisa uang setelah aku mengeluarkan {price} untuk {item}?", "terpotong {price} untuk {item} tadi sore",
        "rekam pembayaran {item}, kemaren habis {price}", "{item} lunas lewat transfer sebesar {price}",
        "catetin duit keluar {price} buat {item}", "baru aja tap QR buat {item} {price}",
        "catatan pengeluaran aktual {item} {price}", "barangnya {item}, nota lunas {price}",
    ),
    "clarify": (
        "{item} {price}", "{item} : {price}, {other} : {other_price}", "nilai {item} kurang lebih {price}",
        "harga yang terlihat untuk {item} yaitu {price}", "{item} di etalase {price}", "{price} per {item}",
        "judul: {item}, nominal: {price}", "apa perbedaan {item} {price} dan {other} {other_price}?",
        "mau cek {item} {price} tapi barusan bayar {other} {other_price}",
        "sudah kubayar {item} {price}; aku juga rencana pesan {other} {other_price}",
        "{item} {price}, bisa bantu?", "ada yang posting harga {item} {price}", "caption {item} harga {price}",
        "{item} {price} itu harga sebelumnya", "{item} antara {price} dan {other_price}, info dari teman",
        "kalau {item} {price}, maksudnya gimana", "cek daftar ini {item} {price} {other} {other_price}",
        "tentang {item} {price}, belum ada tindakan",
    ),
}

SPLITS = (("train", 500, TRAIN), ("validation", 100, VALIDATION), ("test", 150, TEST))


def make_examples() -> list[dict]:
    random = Random(SEED)
    examples, used = [], set()
    for split, size, templates in SPLITS:
        for label_index, label in enumerate(LABELS):
            quota = size // len(LABELS) + (label_index < size % len(LABELS))
            products = list(ITEMS)
            random.shuffle(products)
            count = 0
            for item_index, (item, price) in enumerate(products):
                other, other_price = products[(item_index + 7) % len(products)]
                for family, pattern in enumerate(templates[label], start=1):
                    text = pattern.format(item=item, price=price, other=other, other_price=other_price)
                    clean = normalized_text(text)
                    if clean in used:
                        continue
                    used.add(clean)
                    examples.append({"id": f"{split}-{label}-{count + 1:03}", "split": split,
                                     "scenario": f"{split}-{label}-{family:02}", "label": label,
                                     "origin": "authored pattern with fictional item and price", "text": text})
                    count += 1
                    if count == quota:
                        break
                if count == quota:
                    break
            if count != quota:
                raise ValueError(f"Insufficient unique examples for {split}/{label}")
    return examples


def write_examples(path: Path) -> None:
    rows = make_examples()
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
