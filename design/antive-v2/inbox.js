(() => {
  "use strict";
  const datePattern = /^\d{4}-\d{2}-\d{2}$/;
  const isDate = value => typeof value === "string" && datePattern.test(value)
    && Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value;
  const shift = (value, days) => new Date(Date.parse(value) + days * 86400000).toISOString().slice(0, 10);
  const eligibleDate = (date, initial) => isDate(date) && isDate(initial) && date >= initial && date <= shift(initial, 60);
  function collect(profile, checks, preferences, on) {
    const budget = profile?.budget;
    if (!eligibleDate(on, budget?.today)) return [];
    const rows = new Map();
    const put = row => rows.set(row.id, row);
    const prefix = profile.id + ":";
    if (preferences.notifyPaused) {
      for (const check of checks) {
        const d = check.decision;
        if (d?.action !== "wait" || d.reminder !== true || !isDate(d.until) || d.until > on) continue;
        put({ id:prefix + "pause:" + check.id + ":" + d.until, key:"notifyPaused", name:check.item, date:d.until, checkId:check.id });
      }
    }
    if (preferences.notifyBills) {
      for (const bill of budget.due_before_income || []) {
        if (!isDate(bill.due) || shift(on, 1) !== bill.due) continue;
        put({ id:prefix + "bill:" + bill.id + ":" + bill.due, key:"notifyBills", name:bill.name, date:bill.due, amount:bill.amount });
      }
    }
    if (preferences.notifyIncome && budget.next_income?.on === on) {
      put({ id:prefix + "income:" + on, key:"notifyIncome", name:budget.next_income.name, date:on, amount:budget.next_income.amount });
    }
    if (preferences.notifyWeekly && new Date(on).getUTCDay() === 1) {
      const start = shift(on, -7), end = shift(on, -1);
      const skipped = new Map();
      for (const check of checks) {
        const d = check.decision;
        if (d?.action === "skip" && isDate(d.on) && d.on >= start && d.on <= end) skipped.set(check.id, check);
      }
      const kept = [...skipped.values()].reduce((sum, row) => sum + (Number.isSafeInteger(row.price) && row.price > 0 ? row.price : 0), 0);
      put({ id:prefix + "week:" + on, key:"notifyWeekly", date:on, start, end, count:skipped.size, amount:kept });
    }
    return [...rows.values()].sort((a,b) => a.date.localeCompare(b.date) || a.id.localeCompare(b.id));
  }

  function wire(host, api, preferences, translate, format) {
    const date = host.querySelector("#inbox-date");
    const status = host.querySelector("#inbox-status");
    const list = host.querySelector("#inbox-items");
    const reset = host.querySelector("#inbox-reset");
    const { day, rupiah, escape, resultLink } = format;
    const t = translate;
    let profile, checks;
    function draw() {
      if (!profile) return;
      list.replaceChildren();
      const on = date.value;
      if (!eligibleDate(on, profile.budget.today)) {
        status.textContent = t("Pilih tanggal dalam rentang yang tersedia.", "Choose a date within the available range.");
        return;
      }
      const rows = collect(profile, checks, preferences, on);
      status.textContent = rows.length
        ? t(`${rows.length} pengingat pada ${day(on)}.`, `${rows.length} ${rows.length === 1 ? "reminder" : "reminders"} for ${day(on)}.`)
        : on === profile.budget.today
          ? t("Tidak ada pengingat aktif hari ini.", "No active reminders today.")
          : t(`Tidak ada pengingat aktif pada ${day(on)}.`, `No active reminders for ${day(on)}.`);
      for (const row of rows) {
        let title, detail, url, link;
        if (row.key === "notifyPaused") {
          title = t("Waktu tunda selesai", "Waiting period is over");
          detail = `${row.name} · ${day(row.date)}`;
          url = resultLink(row.checkId); link = t("Cek ulang", "Review purchase");
        } else if (row.key === "notifyBills") {
          title = t("Tagihan dan setoran", "Bills and savings deposits");
          detail = t(`${row.name} · ${rupiah(row.amount)} · Jatuh tempo ${day(row.date)}`, `${row.name} · ${rupiah(row.amount)} · Due ${day(row.date)}`);
          url = "pengaturan.html#tagihan"; link = t("Lihat tagihan", "View bills");
        } else if (row.key === "notifyIncome") {
          title = t("Periode baru", "New budget period");
          detail = t(`Jadwal contoh: ${row.name} ${rupiah(row.amount)} pada ${day(row.date)}.`, `Sample schedule: ${row.name} ${rupiah(row.amount)} on ${day(row.date)}.`);
        } else {
          title = t("Ringkasan mingguan", "Weekly summary");
          detail = t(`${day(row.start)} – ${day(row.end)}: ${row.count} rencana dibatalkan, ${rupiah(row.amount)} tidak jadi dibelanjakan.`, `${day(row.start)} – ${day(row.end)}: ${row.count} plans cancelled, ${rupiah(row.amount)} not spent.`);
          url = "riwayat.html"; link = t("Lihat riwayat", "View history");
        }
        const li = document.createElement("li");
        li.dataset.inboxId = row.id;
        li.innerHTML = `<strong>${escape(title)}</strong><p>${escape(detail)}</p>${url ? `<a class="journal-link" href="${escape(url)}">${escape(link)}</a>` : ""}`;
        list.append(li);
      }
    }
    date.addEventListener("change", draw);
    reset.addEventListener("click", () => { date.value = profile.budget.today; draw(); date.focus(); });
    Promise.all([api.profile(), api.checks()]).then(([p, rows]) => {
      profile = p; checks = rows;
      date.min = p.budget.today; date.max = shift(p.budget.today, 60); date.value = date.min;
      date.disabled = false; reset.disabled = false;
      draw();
    }).catch(() => {
      status.textContent = t("Pengingat tidak bisa dibuka. Muat ulang untuk mencoba lagi.", "Reminders could not load. Reload to try again.");
    });
    return draw;
  }
  window.AntiveInbox = Object.freeze({ collect, wire });
})();
