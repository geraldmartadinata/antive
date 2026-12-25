/* Antive preferences that must apply before the page draws: theme (light, dark, device) and language.
   English works as a translation layer: Indonesian text is swapped as each page renders, including text the
   page scripts add later. Numbers, rupiah amounts and dates are matched as placeholders ({0}, {1}...). */
(function () {
  "use strict";
  const KEY = "antive-v2-settings";
  const root = document.documentElement;
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch { return {}; } };
  const prefs = read();
  const media = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null;

  function applyTheme(settings) {
    const choice = (settings || read()).theme || "light";
    const dark = choice === "dark" || (choice === "system" && media && media.matches);
    root.dataset.theme = dark ? "dark" : "light";
    root.style.colorScheme = dark ? "dark" : "light";
    let meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = dark ? "#171d24" : "#f4ede4";
  }
  applyTheme(prefs);
  if (media) media.addEventListener("change", () => applyTheme());
  document.addEventListener("DOMContentLoaded", () => applyTheme());

  const lang = prefs.language === "en" ? "en" : "id";
  root.lang = lang;
  const api = { lang, locale: lang === "en" ? "en-US" : "id-ID", applyTheme, t: (text) => text };
  window.AntivePrefs = api;
  if (lang !== "en") return;

  const EXACT = {
"Lagi pengen beli sesuatu? Catat dulu di Antive. Setiap keinginan diberi jeda dan beberapa pertanyaan singkat, supaya kamu memutuskan dengan tenang, bukan karena dorongan sesaat.": "Feel like buying something? Log it in Antive first. Every want gets a pause and a few quick questions, so you decide calmly instead of on a passing urge.",
"Catat keinginanmu": "Log your want",
"seperti chat, misalnya \"sepatu flash sale 275rb\"": "like a chat, for example \"sepatu flash sale 275rb\"",
"Jawab refleksi singkat": "Answer a quick reflection",
"dorongan, rencana, dan perasaanmu": "the urge, your plan, and how you feel",
"Beri jeda, lalu putuskan": "Pause, then decide",
"masih mau? beli, atau lepaskan": "still want it? buy it, or let it go",
"Kenapa setiap keinginan ditunda dulu?": "Why is every want paused first?",
"Dorongan membeli sering muncul karena promo, bosan, stres, atau buru-buru, dan biasanya mereda setelah beberapa hari. Antive memberi jeda (bawaan 3 hari) dan beberapa pertanyaan singkat, lalu menanyakan \"Masih mau?\" saat jedanya selesai. Kalau sudah tidak mau, keinginan itu dilepas dan uangnya tercatat sebagai tidak jadi dibelanjakan.": "The urge to buy often comes from a promo, boredom, stress or rush, and usually fades within a few days. Antive adds a pause (3 days by default) and a few quick questions, then asks \"Still want it?\" when the pause ends. If you no longer want it, the want is let go and the money is counted as not spent.",
"Kapan aku boleh beli tanpa menunggu?": "When can I buy without waiting?",
"Pilih \"Tetap beli sekarang\" lalu pilih alasan yang menunjukkan kebutuhan nyata, misalnya mengganti barang yang rusak atau kebutuhan kuliah dan kerja yang mendesak, dan jelaskan singkat. Alasan seperti promo yang mau habis atau sekadar ingin tidak membuka pembelian; Antive menyarankan menunggu dulu. Setelah jeda selesai, kamu bisa membeli tanpa alasan.": "Choose \"Buy now anyway\", then pick a reason that shows a real need, such as replacing something broken or an urgent need for school or work, and explain it briefly. Reasons like a promo ending or just wanting it don't unlock the purchase; Antive suggests waiting first. After the pause ends, you can buy without a reason.",
"Pertanyaan refleksi membantu mengenali tanda keinginan sesaat: kebutuhan atau keinginan, tekanan promo, apakah tetap mau dengan harga normal, barang serupa yang sudah dimiliki, dan perasaanmu saat itu. Jawabannya hanya untukmu dan tidak menilai benar atau salah. Pertanyaan bersumber di bawahnya punya rujukan di halaman Sumber referensi.": "The reflection questions help you spot signs of a passing want: need or want, promo pressure, whether you'd still buy at the normal price, similar things you already own, and how you feel right now. The answers are just for you and aren't graded right or wrong. The sourced question below them has references on the References page.",
"Jeda selesai": "Pause over",
"Tanya “Masih mau?” saat jeda keinginan selesai": "Ask “Still want it?” when a pause ends",
"Alasan": "Reason",
"Dilepas": "Let go",
"setelah jeda": "after a pause",
"Jedanya sudah selesai. Buka Antive untuk memutuskan dengan tenang.": "The pause is over. Open Antive to decide calmly.",
"Antive menunda setiap keinginan dulu. Beli sekarang hanya untuk kebutuhan nyata.": "Antive pauses every want first. Buying now is only for real needs.",
"Kenapa perlu beli sekarang?": "Why do you need to buy it now?",
"Ceritakan singkat kebutuhannya": "Briefly describe the need",
"Lanjut pilih cara bayar": "Continue to payment",
"Tunda saja": "Just wait",
"Tetap beli sekarang": "Buy now anyway",
"Di demo ini, pilihan profil dan nama panggilan hanya tersimpan di browser ini. Anggaran memakai angka contoh dan tidak bisa diubah.": "In this demo, your profile choice and nickname stay in this browser. The sample budgets cannot be changed.",
"Demo ini hanya untuk mencoba perhitungan. Perubahan keuangan tidak disimpan.": "This demo lets you try the calculations. Changes to financial data are not saved.",
"Browser tidak bisa menyimpan profil. Izinkan penyimpanan situs lalu coba lagi.": "Your browser could not save this profile. Allow site storage and try again.",
"Mode profil tidak tersedia. Coba lagi.": "Profile mode is unavailable. Try again.",
"Antive": "Antive",
"Beranda": "Home",
"Cek": "Check",
"Ditunda": "Paused",
"Riwayat": "History",
"Profil": "Profile",
"Akun": "Account",
"Keinginan Bareng": "Shared wishes",
"Keinginan Bareng · Antive": "Shared wishes · Antive",
"Akun · Antive": "Account · Antive",
"Beranda · Antive": "Home · Antive",
"Cek sebelum beli · Antive": "Check before buying · Antive",
"Ditunda · Antive": "Paused · Antive",
"Riwayat · Antive": "History · Antive",
"Profil · Antive": "Profile · Antive",
"Hasil cek · Antive": "Check result · Antive",
"Bantuan · Antive": "Help · Antive",
"Sumber referensi · Antive": "References · Antive",
"Privasi dan data · Antive": "Privacy and data · Antive",
"Pengaturan aplikasi · Antive": "App settings · Antive",
"Pengaturan keuangan · Antive": "Money settings · Antive",
"Selamat datang · Antive": "Welcome · Antive",
"Menu utama": "Main menu",
"Menu utama (desktop)": "Main menu (desktop)",
"Ruang utama": "Main space",
"RUANG UTAMA": "MAIN SPACE",
"Profil dan pengaturan": "Profile and settings",
"Keuangan dan pengaturan": "Money and settings",
"Kembali": "Back",
"Tutup dan kembali ke Beranda": "Close and go back to Home",
"Kembali ke Beranda": "Back to Home",
"Mau beli sesuatu?": "Want to buy something?",
"Lihat dampaknya ke tagihan dan tabunganmu dulu.": "See how it affects your bills and savings first.",
"Cek belanja": "Check a purchase",
"Ruang belanja hari ini": "Spending room today",
"Aman dibelanjakan": "Safe to spend",
"Kenapa segini?": "Why this amount?",
"Batas belanja periode ini": "Spending limit this period",
"Terpakai": "Used",
"Sisa": "Left",
"Sisa batas belanja": "Spending limit left",
"Saldo setelah tagihan dan setoran": "Balance after bills and deposits",
"Dibutuhkan segera": "Due soon",
"Tagihan dan setoran": "Bills and deposits",
"Kemajuan tujuan tabungan": "Savings goal progress",
"Terkumpul": "Saved",
"Kurang": "Still needed",
"Masih menunggu": "Still waiting",
"Lihat daftar": "See list",
"Belum ada tagihan atau setoran sebelum pemasukan berikutnya.": "No bills or deposits before your next income.",
"Tambahkan tujuan tabungan di Pengaturan.": "Add a savings goal in Settings.",
"Harga belum diisi": "Price not filled in",
"Antive memakai angka yang lebih kecil, yaitu saldo setelah kewajiban, supaya tagihan dan setoran tetap terbayar.": "Antive uses the smaller number, your balance after obligations, so bills and deposits still get paid.",
"Dana tercatat sudah mencapai target. Mau naikkan targetnya?": "Your saved amount has reached the target. Raise the target?",
"Pemasukan berikutnya": "Next income",
"Masuk berikutnya": "Next income",
"Anggaran belum terhubung.": "Budget not connected.",
"Cek sebelum beli": "Check before buying",
"Apa yang mau kamu beli?": "What do you want to buy?",
"Ceritakan barang yang ingin kamu beli. Antive menunjukkan dampaknya ke tagihan dan tabunganmu, sebelum uangnya keluar.": "Describe what you want to buy. Antive shows how it affects your bills and savings before any money leaves.",
"Tulis seperti chat": "Write it like a chat",
"Tulis seperti chat biasa. Sebutkan harga, dan cicilan kalau ada.": "Write it like a normal chat. Mention the price, and installments if any.",
"Contoh: mau beli sepatu flash sale 275rb": "Example: mau beli sepatu flash sale 275rb",
"Coba contoh": "Try an example",
"Isi manual": "Fill in manually",
"Membaca rencana belanja…": "Reading your purchase plan…",
"Periksa hasil bacaan Antive. Angka di sini yang dipakai untuk menghitung dampaknya.": "Check what Antive read. These numbers are used to work out the impact.",
"Terbaca": "Read",
"Barang": "Item",
"Harga tunai": "Cash price",
"Bayar dengan cara apa?": "How will you pay?",
"Tunai saja": "Cash only",
"Ada cicilan": "Installments",
"Per bulan": "Per month",
"Berapa bulan": "How many months",
"Bayar pertama": "First payment",
"Biaya awal / DP": "Upfront cost / down payment",
"Keinginan": "Want",
"Kebutuhan pokok": "Essential",
"Jenis": "Type",
"Untuk apa": "What for",
"Ada promo atau batas waktu": "There's a promo or deadline",
"Flash sale, diskon terbatas, ikut-ikutan": "Flash sale, limited discount, peer pressure",
"Pengganti barang rusak, kebutuhan kerja": "Replacing something broken, needed for work",
"Keinginan mengurangi batas belanja. Kebutuhan pokok hanya mengurangi saldo.": "Wants reduce your spending limit. Essentials only reduce your balance.",
"Lihat dampaknya": "See the impact",
"Lanjutkan cek": "Continue check",
"Ubah tulisan": "Edit text",
"Pastikan": "Confirm",
"Harga belum terbaca. Isi dulu, ya.": "The price wasn't read. Please fill it in.",
"Periksa harga setelah potongan.": "Check the price after discounts.",
"Model belum tersedia. Periksa isian secara manual.": "The model isn't available yet. Check the fields manually.",
"Coba tulis barang dan harga tanpa data pribadi. Anda juga bisa isi manual.": "Try writing the item and price without personal data. You can also fill it in manually.",
"Pembacaan otomatis belum tersedia. Coba lagi atau pilih Isi manual.": "Automatic reading isn't available. Try again or choose Fill in manually.",
"Teks ini tampaknya pengeluaran yang sudah dibayar. Catat pengeluaran tersebut dari Riwayat, atau ubah isian untuk cek rencana baru.": "This looks like something already paid for. Log it from History, or change the text to check a new plan.",
"Periksa tanggal pertama setelah hari ini.": "Check that the first date is after today.",
"Periksa tanggal pertama setelah hari ini, biaya awal (isi 0 bila tidak ada).": "Check that the first date is after today, and the upfront cost (enter 0 if none).",
"cicilan per bulan": "monthly installment",
"jumlah bulan (1–60)": "number of months (1–60)",
"jumlah bulan": "number of months",
"tanggal bayar pertama": "first payment date",
"harga tunai": "cash price",
"Tinggalkan cek ini?": "Leave this check?",
"Tulisan dan angka yang sudah kamu isi akan hilang.": "The text and numbers you entered will be lost.",
"Buang dan keluar": "Discard and leave",
"Tetap di sini": "Stay here",
"Langkah": "Step",
"Langkah 2 dari 2": "Step 2 of 2",
"Hasil": "Result",
"Hasil cek": "Check result",
"Dampak ke anggaran": "Impact on your budget",
"Cara bayar yang ditawarkan": "Payment options",
"Lihat tiga cara bayar": "See three ways to pay",
"Bayar sekarang": "Pay now",
"Bayar saat pemasukan masuk": "Pay when income arrives",
"Bayar dengan cicilan": "Pay in installments",
"Muat": "Fits",
"Belum muat": "Doesn't fit yet",
"Muat di anggaranmu": "Fits your budget",
"Muat dengan tagihan dan setoran terjadwal": "Fits with scheduled bills and deposits",
"Perlu rincian": "Needs details",
"Lengkapi rincian dulu untuk melihat dampaknya": "Complete the details first to see the impact",
"Lebih murah": "Cheaper",
"Harga dalam hari pemasukan": "Price in days of income",
"Coba tanya dirimu": "Ask yourself",
"Sumber:": "Source:",
"Sumber belum tersedia.": "Source not available yet.",
"Memuat panduan…": "Loading guidance…",
"Panduan belum tersedia. Perbandingan anggaran tetap bisa digunakan.": "Guidance isn't available yet. The budget comparison still works.",
"Tanpa tekanan promo atau pendapat orang lain, apa barang ini masih kamu pilih? Bandingkan dengan opsi yang lebih murah dan cek kebutuhan yang bisa tergeser. Kamu juga bisa menunda.": "Without promo pressure or other people's opinions, would you still choose this? Compare it with cheaper options and check which needs it might push out. You can also wait.",
"Kamu yang memutuskan": "You decide",
"beli, tunda, atau batal": "buy, wait, or cancel",
"Catat pembelian": "Log the purchase",
"Tunda dulu": "Wait first",
"Nggak jadi beli": "Don't buy it",
"Pilihanmu dicatat, dan saldo serta tagihan diperbarui.": "Your choice is saved, and your balance and bills are updated.",
"Tunda berapa lama?": "How long to wait?",
"Tiga hari": "Three days",
"sampai gaji masuk": "until payday",
"Mau diingatkan saat waktunya habis?": "Want a reminder when the time is up?",
"Antive mengirim satu pengingat saat rencana ini siap diputuskan. Bisa dimatikan di Pengaturan aplikasi.": "Antive sends one reminder when this plan is ready to decide. You can turn it off in App settings.",
"Ya, ingatkan aku": "Yes, remind me",
"Nanti saja": "Not now",
"Pengingat tetap muncul di Beranda saat waktunya habis.": "The reminder still shows on Home when the time is up.",
"Keputusan dibatalkan.": "Decision undone.",
"Urungkan": "Undo",
"Belum dikonfirmasi": "Not confirmed yet",
"Batal dibeli": "Cancelled",
"Dibeli dengan cicilan": "Bought in installments",
"Mulai dari Cek Belanja": "Start from Check a purchase",
"Konfirmasi barang dan harga untuk melihat dampaknya pada anggaran profil ini.": "Confirm the item and price to see the impact on this profile's budget.",
"Buka rencana ini lagi untuk menghitung ulang dengan anggaran terbaru.": "Open this plan again to recalculate with your latest budget.",
"Cek ulang": "Check again",
"Sebelum checkout": "Before checkout",
"Sebelum gaji masuk": "Before payday",
"Melebihi ruang belanja": "Over your spending room",
"Belanja yang ditunda": "Paused purchases",
"Rencana beli": "Purchase plan",
"Rencana beli yang sedang kamu beri jeda. Cek ulang menghitung dengan anggaran terbaru.": "Purchase plans you're taking a break from. Check again recalculates with your latest budget.",
"Belum ada yang ditunda": "Nothing paused yet",
"Saat cek belanja, pilih \"Tunda dulu\" untuk memberi jeda.": "When checking a purchase, choose \"Wait first\" to take a break.",
"Rencana muncul di sini setelah kamu memilih Tunda dulu.": "Plans appear here after you choose Wait first.",
"Waktu tunda selesai": "Waiting time is over",
"Belum diputuskan": "Not decided yet",
"Tidak jadi dibelanjakan": "Not spent",
"TIDAK JADI DIBELANJAKAN": "NOT SPENT",
"TER": "HELD",
"TAHAN": "BACK",
"Keputusan belanja": "Purchase decisions",
"Saring keputusan": "Filter decisions",
"Semua": "All",
"Batal": "Cancelled",
"Dibeli": "Bought",
"Pengeluaran tercatat": "Logged expenses",
"Catat pengeluaran": "Log an expense",
"Belum ada keputusan belanja.": "No purchase decisions yet.",
"Belum ada pengeluaran.": "No expenses yet.",
"Tidak ada keputusan dengan status ini.": "No decisions with this status.",
"Isi nama barang dan nominal yang benar.": "Enter a valid item name and amount.",
"Jumlah": "Amount",
"Jumlah (Rp)": "Amount (Rp)",
"Nama": "Name",
"Simpan": "Save",
"Makan siang": "Lunch",
"Profil contoh": "Sample profile",
"Pekerja muda": "Young worker",
"Mahasiswa": "Student",
"Beralih ke Mahasiswa": "Switch to Student",
"Beralih ke Pekerja muda": "Switch to Young worker",
"Ubah nama": "Rename",
"Nama panggilan": "Nickname",
"Nama panggilan (opsional)": "Nickname (optional)",
"Nama panggilanmu": "Your nickname",
"Nama disimpan.": "Name saved.",
"Keuangan": "Money",
"Pengaturan keuangan": "Money settings",
"Aplikasi": "App",
"Pengaturan aplikasi": "App settings",
"Belum diatur": "Not set",
"Angka anggaran yang kamu isi: saldo, pemasukan, tagihan, setoran, batas belanja, dan tujuan tabungan.": "The budget numbers you enter: balance, income, bills, deposits, spending limit and savings goal.",
"Pengaturan aplikasi seperti notifikasi dan ukuran teks.": "App settings such as notifications and text size.",
"Notifikasi, tampilan, keamanan, data": "Notifications, display, security, data",
"Profil yang sedang dipakai dan pilihan tampilan.": "The profile in use and display options.",
"Ulangi dari awal": "Start over",
"Pilih profil contoh lagi di perangkat ini": "Choose a sample profile again on this device",
"Profil di perangkat ini akan dilepas. Data di server tetap ada.": "This device will be unlinked from the profile. The data stays on the server.",
"Antive demo · profil fiktif": "Antive demo · fictional profile",
"Kedua profil punya anggaran dan riwayat sendiri": "Each profile has its own budget and history",
"Antive membantu berpikir sebelum belanja, bukan nasihat keuangan.": "Antive helps you think before you buy. It isn't financial advice.",
"Tentang": "About",
"Versi": "Version",
"Bantuan": "Help",
"Bantuan dan FAQ": "Help and FAQ",
"Sumber referensi": "References",
"Kebijakan privasi": "Privacy policy",
"Privasi dan data": "Privacy and data",
"OJK, Bank Indonesia, dan penelitian di balik pertanyaan refleksi": "OJK, Bank Indonesia, and the research behind the reflection questions",
"Apa yang disimpan, di mana, dan cara menghapusnya": "What's stored, where, and how to delete it",
"Jawaban singkat untuk pertanyaan yang paling sering muncul.": "Short answers to the most common questions.",
"Saldo": "Balance",
"Saldo yang bisa dipakai (Rp)": "Usable balance (Rp)",
"Pemasukan": "Income",
"Gaji": "Salary",
"Gaji bulanan": "Monthly salary",
"Uang saku": "Allowance",
"Uang saku mingguan": "Weekly allowance",
"Bulanan": "Monthly",
"Mingguan": "Weekly",
"Sekali": "Once",
"Periode": "Period",
"Jatuh tempo": "Due",
"Tagihan": "Bill",
"Setoran": "Deposit",
"Tagihan atau setoran": "Bill or deposit",
"Tambah tagihan atau setoran": "Add a bill or deposit",
"Hapus baris": "Remove row",
"Batas belanja": "Spending limit",
"Batas belanja fleksibel (Rp)": "Flexible spending limit (Rp)",
"Batas ini lebih besar dari pemasukanmu, jadi ruang belanja akan dibatasi oleh saldo.": "This limit is bigger than your income, so your spending room will be capped by your balance.",
"Tujuan tabungan": "Savings goal",
"Nama tujuan": "Goal name",
"Target (Rp)": "Target (Rp)",
"Dana tercatat (Rp)": "Saved so far (Rp)",
"Dana darurat": "Emergency fund",
"Uang kos": "Rent",
"Setoran dana darurat": "Emergency fund deposit",
"Iuran praktikum": "Lab fee",
"Belanja fleksibel tercatat": "Logged flexible spending",
"Disisihkan dari saldo": "Set aside from balance",
"Sepatu lari": "Running shoes",
"Sepatu flash sale": "Flash sale shoes",
"Laptop kuliah": "Laptop for uni",
"Simpan perubahan": "Save changes",
"Simpan dan kembali": "Save and go back",
"Simpan perubahan?": "Save changes?",
"Buang perubahan": "Discard changes",
"Tidak ada perubahan": "No changes",
"Kamu mengubah beberapa angka. Kalau tidak disimpan, ruang belanja tetap memakai angka lama.": "You changed some numbers. If you don't save, your spending room keeps using the old numbers.",
"Angka ini dipakai untuk menghitung ulang ruang belanja dan rencana yang tersimpan.": "These numbers are used to recalculate your spending room and saved plans.",
"Angka sudah sesuai dengan yang tersimpan.": "The numbers already match what's saved.",
"Isi nama pemasukan dan setiap tagihan.": "Enter a name for the income and every bill.",
"Isi nama tujuan dan target tabungan yang lebih dari nol.": "Enter a goal name and a savings target above zero.",
"Pengaturan tersimpan.": "Settings saved.",
"Simpan perubahan pengaturan sebelum memajukan tanggal.": "Save your settings changes before moving the date forward.",
"Tanggal demo diperbarui.": "Demo date updated.",
"Tanggal demo": "Demo date",
"Majukan tanggal": "Move date forward",
"Majukan tanggal demo": "Move the demo date forward",
"Majukan ke": "Move to",
"Hitung pemasukan dan tagihan berikutnya": "Count the next income and bills",
"Jadwal": "Schedule",
"Ubah": "Edit",
"Atur": "Manage",
"Hapus": "Delete",
"Notifikasi": "Notifications",
"Izin notifikasi": "Notification permission",
"Izinkan": "Allow",
"Kirim uji": "Send test",
"Saat rencana beli siap diputuskan": "When a purchase plan is ready to decide",
"Sehari sebelum jatuh tempo": "A day before a due date",
"Saat pemasukan masuk dan ruang belanja direset": "When income arrives and spending room resets",
"Ringkasan mingguan": "Weekly summary",
"Setiap Senin: uang yang tertahan": "Every Monday: money you held back",
"Pengingat dicek setiap kali Antive dibuka dan dikirim sekali saja.": "Reminders are checked each time Antive opens and sent only once.",
"Diizinkan. Kirim notifikasi uji untuk melihatnya.": "Allowed. Send a test notification to see it.",
"Notifikasi uji dikirim.": "Test notification sent.",
"Diblokir di browser. Buka pengaturan situs di browser untuk mengizinkan.": "Blocked in the browser. Open the browser's site settings to allow it.",
"Belum diizinkan. Tanpa izin, pengingat hanya muncul di Beranda.": "Not allowed yet. Without permission, reminders only show on Home.",
"Butuh localhost atau HTTPS. Di alamat ini, pengingat hanya muncul di Beranda.": "Needs localhost or HTTPS. At this address, reminders only show on Home.",
"Notifikasi berfungsi. Pengingat akan muncul seperti ini.": "Notifications work. Reminders will look like this.",
"Notifikasi tidak bisa ditampilkan di browser ini.": "Notifications can't be shown in this browser.",
"Pengingat tidak muncul.": "Reminders won't appear.",
"Cek belanja ": "Check a purchase ",
"Lama tunda bawaan": "Default waiting time",
"Pilihan yang disorot saat kamu memilih Tunda dulu. \"Pemasukan\" berarti sampai pemasukan berikutnya.": "The option highlighted when you choose Wait first. \"Income\" means until your next income.",
"Pertanyaan refleksi": "Reflection question",
"Satu pertanyaan bersumber di halaman hasil": "One sourced question on the result page",
"Contoh: \"Setara 17 hari pemasukan\"": "Example: \"Equal to 17 days of income\"",
"Tampilan": "Display",
"Ukuran teks": "Text size",
"Berlaku di semua halaman": "Applies to every page",
"Normal": "Normal",
"Besar": "Large",
"Sembunyikan nominal di Beranda": "Hide amounts on Home",
"Ketuk angkanya untuk melihat. Berguna di tempat umum": "Tap a number to see it. Useful in public",
"Bahasa": "Language",
"Tema": "Theme",
"Terang": "Light",
"Gelap": "Dark",
"Ikuti perangkat": "Device",
"Ikuti tema perangkat bila dipilih": "Device follows your phone or computer setting",
"Keamanan": "Security",
"Kunci aplikasi": "App lock",
"Minta PIN 4 angka saat membuka Antive dan setelah 5 menit di latar belakang": "Ask for a 4-digit PIN when opening Antive and after 5 minutes in the background",
"Buat PIN 4 angka": "Create a 4-digit PIN",
"PIN ini diminta setiap kali Antive dibuka.": "This PIN is asked for every time Antive opens.",
"Ulangi PIN": "Repeat PIN",
"Ketik PIN yang sama sekali lagi.": "Type the same PIN once more.",
"PIN tidak sama. Mulai lagi.": "The PINs don't match. Start again.",
"Masukkan PIN": "Enter PIN",
"Masukkan PIN saat ini": "Enter current PIN",
"Untuk mematikan kunci aplikasi.": "To turn off the app lock.",
"PIN salah. Coba lagi.": "Wrong PIN. Try again.",
"Lupa PIN?": "Forgot PIN?",
"Ketuk lagi untuk menghapus kunci dan keluar": "Tap again to remove the lock and sign out",
"Kunci aplikasi aktif.": "App lock on.",
"Kunci aplikasi dimatikan.": "App lock off.",
"Data": "Data",
"Unduh data saya": "Download my data",
"Keputusan dan pengeluaran (CSV)": "Decisions and expenses (CSV)",
"Data diunduh sebagai antive-data.csv.": "Data downloaded as antive-data.csv.",
"Hapus semua data": "Delete all data",
"Permanen, tidak bisa dibatalkan": "Permanent, can't be undone",
"Hapus semua data profil ini?": "Delete all data for this profile?",
"Cek belanja, keputusan, pengeluaran, dan perubahan angka dihapus, lalu profil kembali ke angka contoh. Tindakan ini tidak bisa dibatalkan.": "Purchase checks, decisions, expenses and number changes are deleted, and the profile goes back to the sample numbers. This can't be undone.",
"Ya, hapus semua data": "Yes, delete all data",
"Semua data profil ini dihapus.": "All data for this profile was deleted.",
"Menghapus data": "Deleting data",
"Izinkan notifikasi di Pengaturan aplikasi. Pengingat dicek setiap kali Antive dibuka. Notifikasi browser hanya bisa di localhost atau HTTPS; di alamat lain, pengingat tetap tampil di Beranda.": "Allow notifications in App settings. Reminders are checked each time Antive opens. Browser notifications only work on localhost or HTTPS; at other addresses, reminders still show on Home.",
"Pikir dua kali": "Think twice",
"sebelum bayar.": "before you pay.",
"sebelum bayar / tarik napas": "before you pay / take a breath",
"PIKIR": "THINK",
"DULU": "FIRST",
"AMAN": "SAFE",
"tulis": "write",
"jeda": "pause",
"putuskan": "decide",
"Tulis": "Write",
"Mulai": "Start",
"Lanjut": "Next",
"Masuk ke Beranda": "Go to Home",
"Mulai dari profil contoh": "Start from a sample profile",
"Pilih yang paling mirip denganmu. Semua angka bisa diubah kapan saja di": "Pick the one most like you. Every number can be changed any time in",
"Angka contoh ini fiktif. Antive tidak meminta data bank atau kata sandi.": "These sample numbers are fictional. Antive never asks for bank data or passwords.",
"Menyiapkan profil…": "Setting up your profile…",
"Menyiapkan ulang profil…": "Setting up your profile again…",
"Memuat data…": "Loading data…",
"Coba lagi": "Try again",
"Antive gagal memuat data. Coba lagi.": "Antive couldn't load the data. Try again.",
"Koneksi ke server terputus. Coba lagi.": "Lost the connection to the server. Try again.",
"Periksa nominal, tanggal, dan isian wajib.": "Check the amounts, dates and required fields.",
"Data sudah berubah. Periksa kembali sebelum melanjutkan.": "The data has changed. Check it again before continuing.",
"Data ini sudah tidak tersedia. Buka ulang halaman atau pilih profil contoh.": "This data is no longer available. Reload the page or choose a sample profile.",
"Data ini sudah tidak ada. Mungkin sudah dihapus atau profilnya direset.": "This data no longer exists. It may have been deleted, or the profile was reset.",
"Server dimulai ulang tanpa data lama, jadi profil contoh dibuat lagi.": "The server restarted without the old data, so the sample profile was created again.",
"Browser tidak bisa menyimpan isian untuk halaman Hasil.": "The browser couldn't save your entry for the Result page.",
"Belum ditentukan": "Not set yet",
"Pilih profil contoh": "Choose a sample profile",
"Periode baru": "New period",
"Periode baru dimulai": "A new period has started",
"Ringkasan minggu ini": "This week's summary",
"Ruang belanjamu sekarang": "Your spending room now",
"Jeda sudah selesai. Cek ulang dengan anggaran terbaru.": "The break is over. Check again with your latest budget.",
"hari ini": "today",
"besok": "tomorrow",
"Besok": "Tomorrow",
"Hari ini": "Today",
"Rp": "Rp",
"Pembacaan contoh memakai Bahasa Indonesia.": "The example reader uses Indonesian.",
"Pembaca teks baru mengerti Bahasa Indonesia. Kamu juga bisa isi manual.": "The text reader only understands Indonesian for now. You can also fill it in manually.",
"Apa bedanya tiga cara bayar di hasil cek?": "What's the difference between the three ways to pay?",
"\"Bayar sekarang\" memakai ruang belanja hari ini. \"Bayar saat pemasukan masuk\" menunggu periode berikutnya. \"Cicilan\" membagi pembayaran sesuai rincian yang kamu isi. Setiap kartu menulis satu kalimat terpenting di atas, misalnya tagihan yang jadi kurang, lalu rinciannya di bawah.": "\"Pay now\" uses today's spending room. \"Pay when income arrives\" waits for the next period. \"Installments\" splits the payment using the details you entered. Each card puts the most important sentence at the top, such as a bill that would fall short, with the details below.",
"Aku salah ketuk. Bisa dibatalkan?": "I tapped the wrong thing. Can I undo it?",
"Bisa. Setelah memilih beli, tunda, atau batal, ketuk \"Urungkan\" dalam 6 detik. Setelah itu keputusan tersimpan.": "Yes. After choosing buy, wait or cancel, tap \"Undo\" within 6 seconds. After that the decision is saved.",
"Apa yang terjadi kalau aku memilih \"Tunda dulu\"?": "What happens if I choose \"Wait first\"?",
"Rencana masuk ke tab Ditunda sampai tanggal yang kamu pilih. Saat waktunya habis, Antive mengingatkan dan menghitung ulang dengan anggaran terbaru, karena saldo dan tagihanmu mungkin sudah berubah.": "The plan goes to the Paused tab until the date you chose. When the time is up, Antive reminds you and recalculates with your latest budget, because your balance and bills may have changed.",
"Dari mana angka \"Aman dibelanjakan\"?": "Where does the \"Safe to spend\" number come from?",
"Antive mengambil angka yang lebih kecil dari dua hal: sisa batas belanja periode ini, dan saldo setelah tagihan serta setoran yang jatuh tempo sebelum pemasukan berikutnya. Dengan begitu, tagihan tetap terbayar walaupun kamu belanja sampai batasnya. Ketuk \"Kenapa segini?\" di Beranda untuk melihat kedua angkanya.": "Antive takes the smaller of two numbers: what's left of this period's spending limit, and your balance after the bills and deposits due before your next income. That way your bills still get paid even if you spend up to the limit. Tap \"Why this amount?\" on Home to see both numbers.",
"Kenapa ada pertanyaan refleksi?": "Why is there a reflection question?",
"Pertanyaan itu mengajak berhenti sejenak sebelum membayar, misalnya memikirkan pengeluaran lain yang tergeser. Setiap pertanyaan punya sumber; daftarnya ada di halaman Sumber referensi. Pertanyaan bisa dimatikan di Pengaturan aplikasi.": "The question invites you to pause before paying, for example to think about other spending it would push out. Every question has a source, listed on the References page. You can turn the questions off in App settings.",
"Apakah Antive memberi nasihat keuangan?": "Does Antive give financial advice?",
"Tidak. Antive membantu melihat dampak pembelian pada anggaran yang kamu isi sendiri, lalu keputusan tetap di tanganmu.": "No. Antive helps you see a purchase's impact on the budget you entered yourself, and the decision stays yours.",
"Cara Antive menghitung ruang belanja": "How Antive works out your spending room",
"Buka Pengaturan aplikasi lalu pilih \"Unduh data saya\" untuk menyimpan salinan, atau \"Hapus semua data\" untuk mengembalikan profil ke angka contoh. \"Ulangi dari awal\" melepas profil dari perangkat ini.": "Open App settings and choose \"Download my data\" to keep a copy, or \"Delete all data\" to put the profile back to the sample numbers. \"Start over\" unlinks the profile from this device.",
"Pertanyaan refleksi di halaman hasil diambil dari sumber berikut. Setiap sumber dipakai sebagai dasar pertanyaan, bukan bukti bahwa Antive efektif.": "The reflection questions on the result page come from the sources below. Each source is the basis for a question, not proof that Antive works.",
"Daftar ini sama dengan sumber di antive/ai/rag/evidence.json.": "This list matches the sources in antive/ai/rag/evidence.json.",
"Journal of Consumer Research 36(4). Mengingat pilihan lain yang tergeser dapat memengaruhi keputusan membeli.": "Journal of Consumer Research 36(4). Remembering the other options a purchase pushes out can change the decision to buy.",
"Behavioural Public Policy. Refleksi dan jeda diuji dalam simulasi belanja dengan tekanan promosi; hasilnya bergantung pada bentuk tekanannya.": "Behavioural Public Policy. Reflection and pauses were tested in shopping simulations with promotional pressure; results depend on the kind of pressure.",
"CHI 2019. Sebagian peserta menyebut refleksi, batas belanja, dan penundaan sebagai cara mengendalikan pembelian spontan.": "CHI 2019. Some participants named reflection, spending limits and delays as ways to control impulse buying.",
"Bandingkan harga tunai dengan uang muka, seluruh angsuran, dan biaya wajib yang belum termasuk. Periksa bunga, tenor, jadwal pembayaran dan denda di kontrak. Jika rinciannya belum lengkap, total biaya belum bisa dipastikan.": "Compare the cash price with the down payment, all installments, and any required fees not yet included. Check the interest, term, payment schedule and penalties in the contract. If the details are incomplete, the total cost can't be confirmed.",
"Memeriksa besaran cicilan, aturan keterlambatan, serta hak dan kewajiban sebelum memakai paylater.": "Checking the installment size, late-payment rules, and your rights and obligations before using paylater.",
"Rincian yang perlu dibaca sebelum mengambil pembiayaan, termasuk kendaraan.": "Details to read before taking financing, including for vehicles.",
"Dasar pembagian anggaran, kebutuhan pokok, dan tabungan.": "The basics of splitting a budget between essentials and savings.",
"Konteks risiko pinjaman daring.": "Context on the risks of online loans.",
"Standar pembayaran kode QR di Indonesia.": "Indonesia's QR code payment standard.",
"OJK, Edukasi Konsumen Triwulan IV 2023": "OJK, Consumer Education Q4 2023",
"OJK, Edukasi Konsumen, Triwulan IV 2023": "OJK, Consumer Education, Q4 2023",
"OJK, Pedoman Ringkasan Informasi Produk dan Layanan (2019)": "OJK, Guidelines for Product and Service Information Summaries (2019)",
"OJK, Pengaturan dan Pengawasan Fintech P2P Lending (2024)": "OJK, Regulation and Supervision of P2P Lending Fintech (2024)",
"OJK, Perencanaan Keuangan Keluarga": "OJK, Family Financial Planning",
"Frederick dkk. (2009), Opportunity Cost Neglect": "Frederick et al. (2009), Opportunity Cost Neglect",
"Sin dkk., Dark patterns in online shopping": "Sin et al., Dark patterns in online shopping",
"Antive versi ini adalah demo dengan profil contoh. Berikut data yang disimpan dan cara menghapusnya.": "This version of Antive is a demo with sample profiles. Here's what data is stored and how to delete it.",
"Data yang disimpan Antive": "Data Antive stores",
"Yang disimpan di server Antive": "Stored on the Antive server",
"Yang disimpan di perangkat ini": "Stored on this device",
"Foto nota": "Receipt photos",
"Setelah kamu setuju untuk mengunggah foto, Antive membacanya di memori server. Jurnal menyimpan rincian pembelian yang kamu konfirmasi.": "After you agree to upload a photo, Antive reads it in server memory. Your journal stores the purchase details you confirm.",
"Yang tidak pernah diminta": "Never asked for",
"Cek belanja: nama barang, harga, rincian cicilan, dan keputusanmu.": "Purchase checks: item name, price, installment details and your decision.",
"Pengeluaran yang kamu catat, serta nama panggilan jika diisi.": "Expenses you log, and your nickname if you gave one.",
"Kunci aplikasi disimpan sebagai hash PIN, bukan PIN-nya.": "The app lock stores a hash of the PIN, not the PIN itself.",
"Antive tidak meminta akses rekening bank, e-wallet, email, kata sandi, atau nomor kartu. Semua angka diisi sendiri.": "Antive never asks for access to bank accounts, e-wallets, email, passwords or card numbers. You enter every number yourself.",
"Bank Indonesia, QRIS": "Bank Indonesia, QRIS",
"Data dan privasi": "Data and privacy",
"dan tagihan yang terdampak": "and the bills affected",
"biaya awal": "upfront cost",
"Dibeli tunai": "Bought with cash",
"gaji": "salary",
"gaji bulanan": "monthly salary",
"uang saku": "allowance",
"uang saku mingguan": "weekly allowance"
};
  const CONTEXT = {"Batal": [["[data-close-sheet], .btn", "Cancel"]]};
  const TEMPLATES = {
"{0} hari": "{0|day|days}",
"{0} hari lagi": "{0|day|days} left",
"lewat {0} hari": "{0|day|days} overdue",
"Ditunda {0} hari": "Paused {0|day|days}",
"{0} rencana siap diputuskan": "{0|plan|plans} ready to decide",
"{0} siap dicek ulang": "{0} ready to check again",
"{0} terjadwal": "{0} scheduled",
"{0} batas belanja terpakai": "{0} of spending limit used",
"{0} tercapai": "{0} reached",
"Biaya awal {0}": "Upfront {0}",
"Total {0}": "Total {0}",
"Dari {0} rencana yang kamu batalkan setelah dicek.": "From {0|plan|plans} you cancelled after checking.",
"Hari ini {0}. Majukan tanggal untuk menghitung pemasukan, tagihan, dan rencana yang sudah siap dicek ulang.": "Today is {0}. Move the date forward to count income, bills, and plans ready to check again.",
"Lebih {0} dari ruang belanja": "{0} over your spending room",
"Lebih mahal {0} dari harga tunai": "{0} more than the cash price",
"Melebihi ruang belanja hingga {0} per pembayaran": "Over your spending room by up to {0} per payment",
"Muat di anggaran, tapi total lebih mahal {0}": "Fits your budget, but costs {0} more in total",
"Tagihan jadi kurang {0}": "A bill would be short by {0}",
"Setoran tabungan kurang {0}": "Savings deposit short by {0}",
"Target {0}": "Target {0}",
"{0}/bulan": "{0}/month",
"{0}/minggu": "{0}/week",
"{0} tidak jadi keluar": "{0} not spent",
"{0} × {1} bulan, mulai {2}": "{0} × {1|month|months}, starting {2}",
"Setara {0} hari pemasukan": "Equal to {0|day|days} of income",
"Muat di anggaran": "Fits your budget",
"Belum muat di anggaran": "Doesn't fit your budget yet",
"Saat pemasukan masuk": "When income arrives",
"{0} tidak jadi dibelanjakan dari {1} rencana.": "{0} not spent across {1|plan|plans}.",
"Kurang {0}": "Still needed {0}",
"Terkumpul {0}": "Saved {0}",
"Sisa {0}": "Left {0}",
"Terpakai {0}": "Used {0}"
};
  const PATTERNS = [["^Halo, (.+)\\.$", "Hi, $1."], ["^(.+) \\((.+)\\) kurang (.+)$", "$1 ($2) short by $3"], ["^(.+) jatuh tempo besok\\.$", "$1 is due tomorrow."], ["^Beralih ke (.+)$", "Switch to $1"], ["^Mau beli (.+)$", "Want to buy $1"], ["^Lengkapi (.+)\\.$", "Fill in the $1."], ["^Periksa (.+)\\.$", "Check the $1."], ["^sampai (.+) masuk$", "until $1 arrives"], ["^Jeda sampai (.+)$", "Paused until $1"], ["^Masih mau (.+)\\?$", "Still want $1?"]].map(([source, target]) => [new RegExp(source), target]);
  const months = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|Mei|Agu|Agt|Okt|Des";
  const TOKEN = new RegExp("\\d{1,2} (?:" + months + ")(?: \\d{4})?|Rp ?\\d[\\d.,]*|\\d[\\d.,]*%?", "g");
  const idMonths = { Mei: "May", Agu: "Aug", Agt: "Aug", Okt: "Oct", Des: "Dec" };

  function fill(template, values) {
    return template.replace(/\{(\d+)(?:\|([^|}]*)\|([^}]*))?\}/g, (_, index, one, many) => {
      const value = values[index] ?? "";
      if (one === undefined) return value;
      const number = Number(String(value).replace(/[^\d.]/g, ""));
      return value + " " + (number === 1 ? one : many);
    });
  }
  function translate(text) {
    if (!text) return text;
    if (text.startsWith("· ")) return "· " + translate(text.slice(2));
    if (text.endsWith(" ·")) return translate(text.slice(0, -2)) + " ·";
    if (Object.prototype.hasOwnProperty.call(EXACT, text)) return EXACT[text];
    const values = [];
    const key = text.replace(TOKEN, (match) => { values.push(match.replace(/\b(Mei|Agu|Agt|Okt|Des)\b/, (m) => idMonths[m])); return "{" + (values.length - 1) + "}"; });
    if (values.length && Object.prototype.hasOwnProperty.call(TEMPLATES, key)) return fill(TEMPLATES[key], values);
    if (!values.length && Object.prototype.hasOwnProperty.call(TEMPLATES, text)) return TEMPLATES[text];
    if (text.includes(" · ")) {
      const parts = text.split(" · ");
      const done = parts.map(translate);
      if (done.some((part, index) => part !== parts[index])) return done.join(" · ");
    }
    for (const [pattern, target] of PATTERNS) {
      const match = text.match(pattern);
      if (match) return target.replace(/\$(\d)/g, (_, index) => {
        const part = match[index];
        const done = translate(part);
        return done === part && part.includes(", ") ? part.split(", ").map(translate).join(", ") : done;
      });
    }
    if (values.length) {
      const swapped = text.replace(/\b(Mei|Agu|Agt|Okt|Des)\b/g, (m) => idMonths[m]);
      if (swapped !== text) return swapped;
    }
    return text;
  }
  function convert(raw) {
    const core = raw.replace(/\s+/g, " ").trim();
    if (!core || !/[A-Za-z]/.test(core)) return raw;
    const done = translate(core);
    if (done === core) return raw;
    const lead = raw.match(/^\s*/)[0] ? " " : "";
    const tail = raw.match(/\s*$/)[0] ? " " : "";
    return lead + done + tail;
  }
  api.t = (text) => convert(String(text ?? ""));

  const written = new WeakMap();
  const SKIP = ".icon, script, style, noscript, code, textarea, [data-no-i18n]";
  const ATTRS = ["placeholder", "aria-label", "title", "alt"];
  function textNode(node) {
    const parent = node.parentElement;
    if (!parent || parent.closest(SKIP)) return;
    if (written.get(node) === node.data) return;
    const core = node.data.trim();
    const rule = CONTEXT[core] && CONTEXT[core].find(([selector]) => parent.closest(selector));
    const next = rule ? node.data.replace(core, rule[1]) : convert(node.data);
    if (next !== node.data) node.data = next;
    written.set(node, node.data);
  }
  function element(node) {
    if (node.closest(SKIP)) return;
    for (const name of ATTRS) {
      const value = node.getAttribute(name);
      if (value) { const next = convert(value); if (next !== value) node.setAttribute(name, next); }
    }
  }
  function visit(node) {
    if (node.nodeType === 3) return textNode(node);
    if (node.nodeType !== 1 || node.matches(SKIP)) return;
    element(node);
    for (const child of node.childNodes) visit(child);
  }
  new MutationObserver((records) => {
    for (const record of records) {
      if (record.type === "characterData") textNode(record.target);
      else if (record.type === "attributes") { if (record.target.nodeType === 1) element(record.target); }
      else record.addedNodes.forEach(visit);
    }
  }).observe(document, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  document.addEventListener("DOMContentLoaded", () => visit(document.documentElement));
})();
