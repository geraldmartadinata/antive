(() => {
  const { api, state, settings, saveSettings, applySettings, icon, toast, sheet, closeSheet, notify, askNotifications, lock, keypad } = Antive;
  const page = document.getElementById("page");

  const toggle = (key, symbol, title, sub) => `
    <label class="setting"><span class="leading">${icon(symbol)}</span>
      <span class="grow"><span class="title">${title}</span><span class="sub">${sub}</span></span>
      <input type="checkbox" class="switch" data-key="${key}" ${settings[key] ? "checked" : ""} aria-label="${title}"></label>`;
  const segment = (key, symbol, title, sub, choices) => `
    <div class="setting stacked"><span class="leading">${icon(symbol)}</span>
      <span class="grow"><span class="title" id="l-${key}">${title}</span><span class="sub">${sub}</span></span>
      <div class="segmented" role="group" aria-labelledby="l-${key}">
        ${choices.map(([value, label]) => `<button type="button" data-seg="${key}" data-value="${value}" aria-pressed="${settings[key] === value}">${label}</button>`).join("")}
      </div></div>`;
  const link = (symbol, title, sub, attrs = 'href="#"') => `
    <a class="setting" ${attrs}><span class="leading">${icon(symbol)}</span>
      <span class="grow"><span class="title">${title}</span>${sub ? `<span class="sub">${sub}</span>` : ""}</span>${icon("chevron_right", "muted")}</a>`;

  page.innerHTML = `
    <section class="col-6" aria-labelledby="h-notif">
      <div class="section-head"><h2 class="h-section" id="h-notif">Notifikasi</h2></div>
      <div class="card flush">
        ${toggle("notifyPaused", "hourglass_top", "Jeda selesai", "Tanya “Masih mau?” saat jeda keinginan selesai")}
        ${toggle("notifyBills", "receipt_long", "Tagihan dan setoran", "Sehari sebelum jatuh tempo")}
        ${toggle("notifyIncome", "payments", "Periode baru", "Saat pemasukan masuk dan ruang belanja direset")}
        ${toggle("notifyWeekly", "insights", "Ringkasan mingguan", "Setiap Senin: uang yang tertahan")}
        <div class="setting" id="permission-row"><span class="leading">${icon("notifications")}</span>
          <span class="grow"><span class="title">Izin notifikasi</span><span class="sub" id="permission-text"></span></span>
          <button class="btn secondary" type="button" id="permission-action" style="min-height:40px"></button></div>
      </div>
      <p class="hint" style="margin:.5rem .25rem 0">Pengingat dicek setiap kali Antive dibuka dan dikirim sekali saja.</p>
    </section>

    <section class="col-6" aria-labelledby="h-check">
      <div class="section-head"><h2 class="h-section" id="h-check">Cek belanja</h2></div>
      <div class="card flush">
        ${segment("defaultWait", "timer", "Lama tunda bawaan", 'Pilihan yang disorot saat kamu memilih Tunda dulu. "Pemasukan" berarti sampai pemasukan berikutnya.', [["1", "1 hari"], ["3", "3 hari"], ["payday", "Pemasukan"]])}
        ${toggle("showIncomeDays", "calendar_today", "Harga dalam hari pemasukan", 'Contoh: "Setara 17 hari pemasukan"')}
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-view">
      <div class="section-head"><h2 class="h-section" id="h-view">Tampilan</h2></div>
      <div class="card flush">
        ${segment("textSize", "format_size", "Ukuran teks", "Berlaku di semua halaman", [["normal", "Normal"], ["large", "Besar"]])}
        ${toggle("hideAmounts", "visibility_off", "Sembunyikan nominal di Beranda", "Ketuk angkanya untuk melihat. Berguna di tempat umum")}
        ${segment("theme", "dark_mode", "Tema", "Ikuti tema perangkat bila dipilih", [["light", "Terang"], ["dark", "Gelap"], ["system", "Ikuti perangkat"]])}
        ${segment("language", "translate", "Bahasa", "Berlaku di semua halaman", [["id", "Indonesia"], ["en", "English"]])}
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-security">
      <div class="section-head"><h2 class="h-section" id="h-security">Keamanan</h2></div>
      <div class="card flush">
        ${toggle("appLock", "lock", "Kunci aplikasi", "Minta PIN 4 angka saat membuka Antive dan setelah 5 menit di latar belakang")}
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-data">
      <div class="section-head"><h2 class="h-section" id="h-data">Data dan privasi</h2></div>
      <div class="card flush">
        ${link("shield_person", "Data yang disimpan Antive", "Apa yang disimpan, di mana, dan cara menghapusnya", 'href="privasi.html"')}
        ${link("download", "Unduh data saya", "Keputusan dan pengeluaran (CSV)", 'href="#" id="export"')}
        ${link("restart_alt", "Ulangi dari awal", "Pilih profil contoh lagi di perangkat ini", 'href="#" id="restart"')}
        <button class="setting danger" type="button" data-sheet="delete-sheet"><span class="leading">${icon("delete_forever")}</span>
          <span class="grow"><span class="title">Hapus semua data</span><span class="sub">Permanen, tidak bisa dibatalkan</span></span></button>
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-about">
      <div class="section-head"><h2 class="h-section" id="h-about">Tentang</h2></div>
      <div class="card flush">
        ${link("help", "Bantuan dan FAQ", "Cara Antive menghitung ruang belanja", 'href="bantuan.html"')}
        ${link("menu_book", "Sumber referensi", "OJK, Bank Indonesia, dan penelitian di balik pertanyaan refleksi", 'href="sumber.html"')}
        ${link("policy", "Kebijakan privasi", "", 'href="privasi.html"')}
        <div class="setting"><span class="leading">${icon("info")}</span>
          <span class="grow"><span class="title">Versi</span><span class="sub">Antive demo · profil fiktif</span></span></div>
      </div>
      <p class="hint" style="text-align:center;margin-top:1rem">Antive membantu berpikir sebelum belanja, bukan nasihat keuangan.</p>
    </section>`;

  let refreshInbox = () => {};
  const modeReady = Antive.profileMode();
  modeReady.then(mode => {
    if (mode !== "browser_demo") return;
    const t = (id,en) => Antive.locale === "en-US" ? en : id;
    const reminders = page.querySelector("#h-notif").closest("section");
    const group = reminders.querySelector(".card");
    group.innerHTML = `
      ${toggle("notifyPaused", "hourglass_top", "Waktu tunda selesai", t("Untuk rencana yang kamu tandai saat menunda", "For plans you marked when choosing to wait"))}
      ${toggle("notifyBills", "receipt_long", "Tagihan dan setoran", t("Sehari sebelum jadwal contoh jatuh tempo", "One day before a sample bill or deposit is due"))}
      ${toggle("notifyIncome", "payments", "Periode baru", t("Pada tanggal pemasukan yang dijadwalkan", "On the scheduled income date"))}
      ${toggle("notifyWeekly", "insights", "Ringkasan mingguan", t("Setiap Senin, rangkuman keputusan pekan sebelumnya", "Every Monday, a summary of last week's decisions"))}
      <section class="inbox" id="kotak-pengingat" aria-labelledby="inbox-title">
        <h3 class="h-section" id="inbox-title">${t("Kotak pengingat", "Reminder inbox")}</h3>
        <div class="inbox-date">
          <label for="inbox-date">${t("Lihat pengingat pada tanggal simulasi", "Preview reminders on a sample date")}
            <input class="input" id="inbox-date" type="date" aria-describedby="inbox-hint" disabled>
          </label>
          <button class="btn secondary" type="button" id="inbox-reset" disabled>${t("Kembali ke tanggal demo", "Reset to demo date")}</button>
        </div>
        <p class="hint" id="inbox-hint">${t("Tanggal ini hanya untuk melihat pengingat. Saldo dan anggaran tidak berubah.", "This date only previews reminders. It does not change your balance or budget.")}</p>
        <p class="hint" id="inbox-status" role="status">${t("Memuat pengingat…", "Loading reminders…")}</p>
        <ul class="inbox-items" id="inbox-items"></ul>
      </section>`;
    reminders.querySelector(":scope > .hint").textContent = t("Pengingat hanya tampil di Antive, tanpa notifikasi perangkat.", "Reminders only appear in Antive. No device notifications are sent.");
    refreshInbox = window.AntiveInbox.wire(group.querySelector("#kotak-pengingat"), api, settings, t, Antive);
    if (location.hash === "#kotak-pengingat") group.querySelector("#kotak-pengingat").scrollIntoView();
    page.querySelector("#export .title").textContent = t("Unduh CSV riwayat", "Download history CSV");
    page.querySelector("#export .sub").textContent = t("Keputusan belanja dan pengeluaran yang kamu catat di profil aktif. Tidak termasuk saldo, tagihan, atau transaksi contoh.", "Purchase decisions and expenses you recorded for the active profile. Balances, bills, and sample transactions are not included.");
    const online = Antive.cloudLinked();
    const control = page.querySelector('[data-sheet="delete-sheet"]');
    control.querySelector(".title").textContent = online ? t("Hapus data dari akun dan browser ini", "Delete data from my account and this browser")
      : t("Hapus data Antive dari browser ini", "Delete Antive data from this browser");
    control.querySelector(".sub").textContent = t("Termasuk anggaran kustom dan jurnal kedua profil, nama panggilan, PIN, dan preferensi.", "Includes both profiles’ custom budgets and journals, nicknames, PIN and preferences.");
    document.getElementById("delete-title").textContent = online ? t("Hapus data online dan lokal kedua profil?", "Delete both profiles’ online and local data?")
      : t("Hapus data lokal kedua profil?", "Delete both profiles’ local data?");
    document.querySelector("#delete-sheet p").textContent = t("Anggaran kustom, jurnal, nama panggilan, PIN dan preferensi Antive di browser ini akan dihapus. Unduh jurnal yang ingin disimpan terlebih dahulu. Angka contoh tidak ikut berubah.", "This removes both custom budgets and journals, nicknames, PIN and settings from this browser. Download any records you want to keep first. Sample balances stay unchanged.");
    if (online) document.querySelector("#delete-sheet p").textContent = t("Anggaran kustom, jurnal, dan nama panggilan dihapus dari akunmu dan browser ini, dan akan hilang juga di perangkat lain yang memakai akun ini. Keinginan Bareng tidak ikut dihapus. PIN dan preferensi di browser ini ikut dihapus. Unduh jurnal yang ingin disimpan terlebih dahulu.", "This removes your custom budgets, journals and nicknames from your account and this browser. They will also disappear from other devices signed in to this account. Shared wishes are not deleted. This browser's PIN and settings are removed too. Download any records you want to keep first.");
  }).catch(() => {});

  const permissionText = document.getElementById("permission-text");
  const permissionAction = document.getElementById("permission-action");
  function syncReminders() {
    if (!permissionAction.isConnected) return;
    const supported = "Notification" in window && window.isSecureContext;
    const status = supported ? Notification.permission : "unsupported";
    permissionText.textContent = {
      granted: "Diizinkan. Kirim notifikasi uji untuk melihatnya.",
      denied: "Diblokir di browser. Buka pengaturan situs di browser untuk mengizinkan.",
      default: "Belum diizinkan. Tanpa izin, pengingat hanya muncul di Beranda.",
      unsupported: "Butuh localhost atau HTTPS. Di alamat ini, pengingat hanya muncul di Beranda.",
    }[status];
    permissionAction.hidden = status === "denied" || status === "unsupported";
    permissionAction.textContent = status === "granted" ? "Kirim uji" : "Izinkan";
  }
  permissionAction.onclick = async () => {
    if ("Notification" in window && Notification.permission === "granted") {
      const sent = await notify("Antive", "Notifikasi berfungsi. Pengingat akan muncul seperti ini.", "antive-test");
      toast(sent ? "Notifikasi uji dikirim." : "Notifikasi tidak bisa ditampilkan di browser ini.");
    } else {
      await askNotifications();
    }
    syncReminders();
  };

  // PIN setup and removal
  const pinSheet = document.getElementById("pin-sheet");
  const pinTitle = document.getElementById("pin-title");
  const pinHint = document.getElementById("pin-hint");
  const pinDots = pinSheet.querySelectorAll(".pin-dots span");
  let pinMode = "set", firstPin = "", pinEntry = "";
  const drawDots = () => pinDots.forEach((dot, index) => dot.classList.toggle("on", index < pinEntry.length));
  function openPin(mode) {
    pinMode = mode; firstPin = ""; pinEntry = ""; drawDots();
    pinTitle.textContent = mode === "set" ? "Buat PIN 4 angka" : "Masukkan PIN saat ini";
    pinHint.textContent = mode === "set" ? "PIN ini diminta setiap kali Antive dibuka." : "Untuk mematikan kunci aplikasi.";
    sheet("pin-sheet");
  }
  async function pinComplete() {
    if (pinMode === "set" && !firstPin) {
      firstPin = pinEntry; pinEntry = ""; drawDots();
      pinTitle.textContent = "Ulangi PIN"; pinHint.textContent = "Ketik PIN yang sama sekali lagi.";
      return;
    }
    if (pinMode === "set") {
      if (pinEntry !== firstPin) { firstPin = ""; pinEntry = ""; drawDots(); pinTitle.textContent = "Buat PIN 4 angka"; pinHint.textContent = "PIN tidak sama. Mulai lagi."; return; }
      await lock.set(pinEntry);
      settings.appLock = true; saveSettings();
      closeSheet(); toast("Kunci aplikasi aktif.");
    } else {
      if (!await lock.verify(pinEntry)) { pinEntry = ""; drawDots(); pinHint.textContent = "PIN salah. Coba lagi."; return; }
      lock.clear(); settings.appLock = false; saveSettings();
      closeSheet(); toast("Kunci aplikasi dimatikan.");
    }
    page.querySelector('[data-key="appLock"]').checked = settings.appLock;
  }
  pinSheet.querySelector(".pin-pad").append(keypad(
    (digit) => { if (pinEntry.length < 4) { pinEntry += digit; drawDots(); if (pinEntry.length === 4) pinComplete(); } },
    () => { pinEntry = pinEntry.slice(0, -1); drawDots(); }));
  pinSheet.addEventListener("keydown", (event) => {
    if (/^[0-9]$/.test(event.key) && pinEntry.length < 4) { pinEntry += event.key; drawDots(); if (pinEntry.length === 4) pinComplete(); }
    if (event.key === "Backspace") { pinEntry = pinEntry.slice(0, -1); drawDots(); }
  });

  page.addEventListener("change", (event) => {
    const input = event.target.closest(".switch[data-key]");
    if (!input) return;
    const key = input.dataset.key;
    if (key === "appLock") {
      input.checked = settings.appLock; // changes only after the PIN step succeeds
      openPin(settings.appLock ? "remove" : "set");
      return;
    }
    const previous = settings[key];
    settings[key] = input.checked;
    if (!saveSettings()) {
      settings[key] = previous;
      input.checked = Boolean(previous);
      toast("Pilihan tidak tersimpan. Izinkan penyimpanan situs lalu coba lagi.");
      return;
    }
    applySettings();
    if (key.startsWith("notify")) refreshInbox();
    if (key.startsWith("notify") && input.checked && "Notification" in window && Notification.permission === "default") {
      modeReady.then(mode => { if (mode !== "browser_demo") return askNotifications().then(syncReminders); }).catch(() => {});
    }
  });
  page.addEventListener("click", async (event) => {
    const option = event.target.closest("[data-seg]");
    if (option) {
      const changedLanguage = option.dataset.seg === "language" && settings.language !== option.dataset.value;
      settings[option.dataset.seg] = option.dataset.value;
      saveSettings(); applySettings();
      if (changedLanguage) { location.reload(); return; }
      option.parentElement.querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", String(button === option)));
      return;
    }
    if (event.target.closest("#export")) {
      event.preventDefault();
      try {
        const local = await Antive.profileMode() === "browser_demo";
        const [checks, expenses] = await Promise.all([api.checks(), api.expenses()]);
        const rows = [["jenis", "tanggal", "nama", "jumlah", "status"],
          ...checks.map((check) => ["cek", check.decision?.on || check.created_on, check.item, check.price ?? "", check.decision?.action || "belum"]),
          ...expenses.filter(expense => !local || expense.local).map((expense) => ["pengeluaran", expense.on, expense.item, expense.amount, expense.bucket])];
        const cell = value => {
          const s = String(value), safe = /^[\s]*[=+@-]/.test(s) ? "'" + s : s;
          return '"' + safe.replace(/"/g, '""') + '"';
        };
        const csv = rows.map(row => row.map(cell).join(",")).join("\r\n");
        const anchor = Object.assign(document.createElement("a"), {
          href: URL.createObjectURL(new Blob([csv], { type: "text/csv" })), download: "antive-data.csv",
        });
        anchor.click();
        setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
        toast("Data diunduh sebagai antive-data.csv.");
      } catch (error) { toast(error.message); }
      return;
    }
    if (event.target.closest("#restart")) {
      event.preventDefault();
      try { Antive.restartOnboarding(); location.replace("onboarding.html"); }
      catch (error) { toast(error.message); }
    }
  });
  document.getElementById("confirm-delete").onclick = async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    try {
      const local = await Antive.profileMode() === "browser_demo";
      await api.reset();
      if (local) { location.replace("onboarding.html"); return; }
      closeSheet();
      toast("Semua data profil ini dihapus.");
      setTimeout(() => { location.href = "beranda.html"; }, 900);
    } catch (error) {
      button.disabled = false;
      toast(error.message);
    }
  };
  syncReminders();
})();
