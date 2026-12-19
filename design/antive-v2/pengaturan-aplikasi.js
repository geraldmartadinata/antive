(() => {
  const { api, state, settings, saveSettings, applySettings, icon, toast, closeSheet } = Antive;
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
        ${toggle("notifyPaused", "hourglass_top", "Waktu tunda selesai", "Saat rencana beli siap diputuskan")}
        ${toggle("notifyBills", "receipt_long", "Tagihan dan setoran", "Sehari sebelum jatuh tempo")}
        ${toggle("notifyIncome", "payments", "Periode baru", "Saat pemasukan masuk dan ruang belanja direset")}
        ${toggle("notifyWeekly", "insights", "Ringkasan mingguan", "Uang yang tertahan dan pola belanjamu")}
        <div class="setting stacked" id="time-row"><span class="leading">${icon("schedule")}</span>
          <span class="grow"><span class="title" id="l-time">Jam pengingat</span><span class="sub">Kecuali pengingat waktu tunda, yang datang tepat waktu</span></span>
          <select class="input" id="reminderTime" aria-labelledby="l-time">
            ${["07:00", "12:00", "19:00", "21:00"].map((time) => `<option ${settings.reminderTime === time ? "selected" : ""}>${time}</option>`).join("")}
          </select></div>
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-check">
      <div class="section-head"><h2 class="h-section" id="h-check">Cek belanja</h2></div>
      <div class="card flush">
        ${segment("defaultWait", "timer", "Lama tunda bawaan", 'Pilihan yang disorot saat kamu memilih Tunda dulu. "Pemasukan" berarti sampai pemasukan berikutnya.', [["1", "1 hari"], ["3", "3 hari"], ["payday", "Pemasukan"]])}
        ${toggle("showQuestion", "psychology_alt", "Pertanyaan refleksi", "Satu pertanyaan bersumber di halaman hasil")}
        ${toggle("showIncomeDays", "calendar_today", "Harga dalam hari pemasukan", 'Contoh: "Setara 17 hari pemasukan"')}
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-view">
      <div class="section-head"><h2 class="h-section" id="h-view">Tampilan</h2></div>
      <div class="card flush">
        ${segment("textSize", "format_size", "Ukuran teks", "Berlaku di semua halaman", [["normal", "Normal"], ["large", "Besar"]])}
        ${toggle("hideAmounts", "visibility_off", "Sembunyikan nominal di Beranda", "Ketuk angkanya untuk melihat. Berguna di tempat umum")}
        <div class="setting stacked"><span class="leading">${icon("translate")}</span>
          <span class="grow"><span class="title" id="l-lang">Bahasa</span><span class="sub">Bahasa Inggris segera hadir</span></span>
          <select class="input" aria-labelledby="l-lang"><option selected>Bahasa Indonesia</option><option disabled>English (segera)</option></select></div>
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-security">
      <div class="section-head"><h2 class="h-section" id="h-security">Keamanan</h2></div>
      <div class="card flush">
        ${toggle("appLock", "lock", "Kunci aplikasi", "Minta PIN atau sidik jari setiap membuka Antive")}
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-data">
      <div class="section-head"><h2 class="h-section" id="h-data">Data dan privasi</h2></div>
      <div class="card flush">
        ${link("shield_person", "Data yang disimpan Antive", "Angka anggaran, cek belanja, keputusan, dan pengeluaran profil ini")}
        ${link("download", "Unduh data saya", "Keputusan dan pengeluaran (CSV)", 'href="#" id="export"')}
        ${link("restart_alt", "Ulangi dari awal", "Pilih profil contoh lagi di perangkat ini", 'href="#" id="restart"')}
        <button class="setting danger" type="button" data-sheet="delete-sheet"><span class="leading">${icon("delete_forever")}</span>
          <span class="grow"><span class="title">Hapus semua data</span><span class="sub">Permanen, tidak bisa dibatalkan</span></span></button>
      </div>
    </section>

    <section class="col-6" aria-labelledby="h-about">
      <div class="section-head"><h2 class="h-section" id="h-about">Tentang</h2></div>
      <div class="card flush">
        ${link("help", "Bantuan dan FAQ", "Cara Antive menghitung ruang belanja")}
        ${link("menu_book", "Sumber referensi", "OJK dan penelitian yang dipakai untuk pertanyaan refleksi")}
        ${link("policy", "Kebijakan privasi", "")}
        <div class="setting"><span class="leading">${icon("info")}</span>
          <span class="grow"><span class="title">Versi</span><span class="sub">Antive demo · profil fiktif</span></span></div>
      </div>
      <p class="hint" style="text-align:center;margin-top:1rem">Antive membantu berpikir sebelum belanja, bukan nasihat keuangan.</p>
    </section>`;

  const timeRow = document.getElementById("time-row");
  const syncReminders = () => timeRow.setAttribute("aria-disabled", String(!(settings.notifyBills || settings.notifyIncome || settings.notifyWeekly)));

  page.addEventListener("change", (event) => {
    const input = event.target.closest("[data-key]");
    if (input) {
      settings[input.dataset.key] = input.checked;
      saveSettings(); applySettings(); syncReminders();
      if (input.dataset.key === "appLock" && input.checked) toast("Di aplikasi asli, kamu akan diminta membuat PIN.");
    }
    if (event.target.id === "reminderTime") {
      settings.reminderTime = event.target.value; saveSettings();
      toast(`Pengingat jam ${settings.reminderTime}.`);
    }
  });
  page.addEventListener("click", async (event) => {
    const option = event.target.closest("[data-seg]");
    if (option) {
      settings[option.dataset.seg] = option.dataset.value;
      saveSettings(); applySettings();
      option.parentElement.querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", String(button === option)));
      return;
    }
    if (event.target.closest("#export")) {
      event.preventDefault();
      try {
        const [checks, expenses] = await Promise.all([api.checks(), api.expenses()]);
        const rows = [["jenis", "tanggal", "nama", "jumlah", "status"],
          ...checks.map((check) => ["cek", check.decision?.on || check.created_on, check.item, check.price ?? "", check.decision?.action || "belum"]),
          ...expenses.map((expense) => ["pengeluaran", expense.on, expense.item, expense.amount, expense.bucket])];
        const csv = rows.map((row) => row.map((value) => `"${String(value).replace(/"/g, '""')}"`).join(",")).join("\n");
        const anchor = Object.assign(document.createElement("a"), {
          href: URL.createObjectURL(new Blob([csv], { type: "text/csv" })), download: "antive-data.csv",
        });
        anchor.click();
        toast("Data diunduh sebagai antive-data.csv.");
      } catch (error) { toast(error.message); }
      return;
    }
    if (event.target.closest("#restart")) {
      event.preventDefault();
      try { localStorage.removeItem("antive-v2-live"); localStorage.removeItem("antive-v2-settings"); } catch { /* storage blocked */ }
      location.href = "onboarding.html";
    }
  });
  document.getElementById("confirm-delete").onclick = async (event) => {
    event.currentTarget.disabled = true;
    try {
      await api.reset();
      closeSheet();
      toast("Semua data profil ini dihapus.");
      setTimeout(() => { location.href = "beranda.html"; }, 900);
    } catch (error) {
      event.currentTarget.disabled = false;
      toast(error.message);
    }
  };
  syncReminders();
})();
