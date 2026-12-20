(() => {
  const { api, state, draft, resultLink, rupiah, day, daysBetween, escape, icon, toast, loading, showError, sheet, closeSheet, settings, saveSettings } = Antive;
  const UNDO_MS = 6000;
  let pending = null;
  const page = document.getElementById("page");
  const actions = document.querySelector(".action-bar");
  const waitOptions = document.getElementById("wait-options");
  const buyOptions = document.getElementById("buy-options");
  const parameters = new URLSearchParams(location.search);
  const draftEntry = draft();
  let checkId = parameters.get("check");
  let result;
  let saving = false;
  let revision = 0;

  const labels = {
    cash_now: "Bayar sekarang",
    next_income: "Bayar saat pemasukan masuk",
    installment: "Bayar dengan cicilan",
  };
  const fields = {
    price: "harga tunai", payment: "cicilan per bulan", months: "jumlah bulan",
    first_due: "tanggal bayar pertama", upfront: "biaya awal",
  };
  const decisions = {
    buy_cash: "Dibeli tunai", buy_installment: "Dibeli dengan cicilan", wait: "Ditunda", skip: "Batal dibeli",
  };

  const money = (value) => value === null ? "Belum dikonfirmasi" : rupiah(value);
  const notReady = (option) => option.status !== "ready";
  const canRecordPurchase = () => result.comparison.options.some((option) =>
    option.kind !== "next_income" && !notReady(option));

  function contributions(option) {
    if (notReady(option)) {
      return [[ "amber", "Lengkapi " + option.missing.map((name) => fields[name] || name).join(", ") + "." ]];
    }
    const points = [];
    if (option.purchase_gap) {
      points.push(["rose", `Melebihi ruang belanja hingga ${rupiah(option.purchase_gap)} per pembayaran`]);
    }
    for (const gap of [...option.bill_gaps, ...option.goal_gaps]) {
      points.push(["rose", `${gap.name} (${day(gap.due)}) kurang ${rupiah(gap.short)}`]);
    }
    if (option.fits) points.push(["sage", "Muat dengan tagihan dan setoran terjadwal"]);
    if (option.terms) {
      const { payment, months, first_due, upfront } = option.terms;
      points.push(["muted", `${rupiah(payment)} × ${months} bulan, mulai ${day(first_due)}`]);
      points.push(["muted", `Biaya awal ${rupiah(upfront)} · Total ${rupiah(option.total)}`]);
      if (option.extra_cost > 0) points.push(["amber", `Lebih mahal ${rupiah(option.extra_cost)} dari harga tunai`]);
      if (option.extra_cost < 0) points.push(["sage", `Lebih murah ${rupiah(-option.extra_cost)} dari harga tunai`]);
    }
    return points;
  }

  // One plain sentence on top of each option: the thing that matters most.
  function verdict(option) {
    if (notReady(option)) return "Lengkapi rincian dulu untuk melihat dampaknya";
    if (option.fits) return option.kind === "installment" && option.extra_cost > 0
      ? `Muat di anggaran, tapi total lebih mahal ${rupiah(option.extra_cost)}` : "Muat di anggaranmu";
    const bills = option.bill_gaps.reduce((sum, gap) => sum + gap.short, 0);
    if (bills) return `Tagihan jadi kurang ${rupiah(bills)}`;
    if (option.purchase_gap) return `Lebih ${rupiah(option.purchase_gap)} dari ruang belanja`;
    const goals = option.goal_gaps.reduce((sum, gap) => sum + gap.short, 0);
    return `Setoran tabungan kurang ${rupiah(goals)}`;
  }

  function optionCard(option) {
    const stateLabel = notReady(option) ? "Perlu rincian" : option.fits ? "Muat" : "Belum muat";
    const tone = notReady(option) ? "amber" : option.fits ? "sage" : "rose";
    const signs = { rose: "error", amber: "info", sage: "check_circle", muted: "receipt_long" };
    return `<article class="option ${option.fits ? "best" : ""}">
      <div class="between"><div><h3 class="h-section">${labels[option.kind]}</h3>
      ${option.pay_on ? `<span class="small muted">${day(option.pay_on)}</span>` : ""}</div>
      <span class="badge ${tone}">${stateLabel}</span></div>
      <p class="verdict ${tone}">${icon(notReady(option) ? "edit_note" : option.fits ? "check_circle" : "error", "filled")}<span>${escape(verdict(option))}</span></p>
      <ul>${contributions(option).map(([style, text]) => `<li>${icon(signs[style], style)}<span>${escape(text)}</span></li>`).join("")}</ul>
    </article>`;
  }

  function draw() {
    const { item, price, comparison, decision } = result;
    const final = decision && decision.action !== "wait";
    page.removeAttribute("aria-busy");
    page.innerHTML = `
      <div class="steps" aria-label="Langkah">
        <span class="step done"><b>${icon("check")}</b>Tulis</span><span class="line"></span>
        <span class="step done"><b>${icon("check")}</b>Pastikan</span><span class="line"></span>
        <span class="step current" aria-current="step"><b>3</b>Hasil</span>
      </div>
      <section class="card decision-hero stack">
        <p class="eyebrow">Rencana beli</p>
        <div class="between result-heading"><h2 class="h-section">${escape(item)}</h2>
          <span class="amount">${money(price)}</span></div>
        ${settings.showIncomeDays && comparison.price_in_income_days ? `<div class="hstack"><span class="badge">${icon("schedule")} Setara ${comparison.price_in_income_days.toLocaleString(Antive.locale)} hari pemasukan</span></div>` : ""}
        <div class="well between"><span>Ruang belanja hari ini</span><span class="amount">${rupiah(comparison.room)}</span></div>
        ${decision ? `<p class="small" style="margin:0">${decisions[decision.action]} · ${day(decision.until || decision.on)}</p>` : ""}
        ${final ? '<a class="btn secondary" href="riwayat.html">Lihat riwayat</a>' : ""}
      </section>
      ${final ? "" : `<div class="panel-grid">
        <section aria-labelledby="options-title">
          <div class="section-head"><h2 id="options-title" class="h-section">Dampak ke anggaran</h2></div>
          <div class="stack">${comparison.options.map(optionCard).join("")}</div>
        </section>
        ${settings.showQuestion ? `<section class="card guidance-card" aria-labelledby="ask-title">
          <p class="eyebrow" id="ask-title">Coba tanya dirimu</p>
          <div id="guidance-text" aria-live="polite" aria-busy="true"><p class="sr-only">Memuat panduan…</p>
            <div class="skeleton" style="height:18px;margin:.75rem 0 .5rem"></div><div class="skeleton" style="height:18px;width:85%;margin-bottom:.5rem"></div>
            <div class="skeleton" style="height:18px;width:60%;margin-bottom:1rem"></div><div class="skeleton" style="height:12px;width:55%"></div></div>
        </section>` : ""}
      </div>`}`;
    actions.hidden = Boolean(final);
    if (final) return;

    const date = comparison.today;
    const income = comparison.options.find((option) => option.kind === "next_income");
    const payDay = income?.pay_on ? daysBetween(date, income.pay_on) : 0;
    const waits = [[1, "Besok"], [3, "Tiga hari"]];
    if (payDay > 0 && payDay <= 30) {
      const existing = waits.find((option) => option[0] === payDay);
      if (existing) existing[1] += " · saat pemasukan masuk";
      else waits.push([payDay, "Saat pemasukan masuk · " + day(income.pay_on)]);
    }
    const preferred = settings.defaultWait === "payday" ? (payDay > 0 && payDay <= 30 ? payDay : 3) : Number(settings.defaultWait);
    waitOptions.innerHTML = waits.map(([days, label]) =>
      `<button type="button" class="choice${days === preferred ? " preferred" : ""}" data-days="${days}">${icon("hourglass_top")}${escape(label)}</button>`).join("");
    buyOptions.innerHTML = comparison.options.filter((option) => option.kind !== "next_income" && !notReady(option))
      .map((option) => `
        <button type="button" class="choice" data-buy="${option.kind === "installment" ? "buy_installment" : "buy_cash"}">
          ${icon(option.kind === "installment" ? "calendar_month" : "payments")}
          <span><strong>${labels[option.kind]}</strong><br><span class="small">${rupiah(option.total)} · ${option.fits ? "Muat di anggaran" : "Belum muat di anggaran"}</span></span>
        </button>`).join("");
    actions.querySelector('[data-sheet="buy-sheet"]').disabled = !canRecordPurchase();
    if (settings.showQuestion) drawGuidance(result.signals, ++revision);
  }

  async function drawGuidance(signals, requestedRevision) {
    const node = document.getElementById("guidance-text");
    if (!node) return;
    try {
      const guide = await api.guidance(signals);
      if (requestedRevision !== revision || !node.isConnected) return;
      const url = new URL(guide.source.url);
      if (url.protocol !== "https:") throw new Error("Sumber belum tersedia.");
      node.setAttribute("aria-busy", "false");
      node.innerHTML = `<p class="question">${escape(guide.text)}</p><p class="source">${icon("menu_book", "muted")}
        <span>Sumber: <a href="${escape(url.href)}" target="_blank" rel="noopener">${escape(guide.source.title)}</a></span></p>`;
    } catch {
      if (node.isConnected) { node.setAttribute("aria-busy", "false"); node.textContent = "Panduan belum tersedia. Perbandingan anggaran tetap bisa digunakan."; }
    }
  }

  async function load() {
    actions.hidden = true;
    if (!state.profile) return;
    const selectedProfile = new URLSearchParams(location.search).get("profile");
    if ((checkId && selectedProfile !== state.profile) || (!checkId && !draftEntry)) {
      page.innerHTML = '<div class="card stack"><h2 class="h-section">Mulai dari Cek Belanja</h2><p>Konfirmasi barang dan harga untuk melihat dampaknya pada anggaran profil ini.</p><a class="btn primary" href="cek.html">Cek belanja</a></div>';
      return;
    }
    loading(page);
    try {
      result = checkId ? await api.check(checkId) : await api.evaluate(draftEntry.purchase);
      draw();
    } catch (error) {
      showError(page, error, load);
    }
  }

  function setSaving(value) {
    saving = value;
    const controls = [...document.querySelectorAll(".action-bar button, .sheet button")];
    for (const control of controls) control.disabled = value;
    if (!value && result) actions.querySelector('[data-sheet="buy-sheet"]').disabled = !canRecordPurchase();
  }

  function undoMessage(decision) {
    if (decision.action === "wait") return `Ditunda ${decision.days} hari`;
    if (decision.action === "skip") return `${money(result.price)} tidak jadi keluar`;
    return "Dicatat sebagai dibeli";
  }

  /* Decisions are held for a few seconds so a mis-tap can be undone, then saved. */
  async function decide(decision, next) {
    if (saving || !result) return;
    closeSheet();
    setSaving(true);
    try {
      if (!checkId) {
        const saved = await api.saveCheck(draftEntry.purchase, draftEntry.requestId);
        checkId = saved.id;
        history.replaceState(null, "", resultLink(checkId));
      }
    } catch (error) {
      setSaving(false);
      toast(error.message);
      return;
    }
    const timer = setTimeout(() => commit(), UNDO_MS);
    pending = { decision, next, timer };
    toast(undoMessage(decision), { label: "Urungkan", duration: UNDO_MS, run: () => {
      clearTimeout(timer);
      pending = null;
      setSaving(false);
      toast("Keputusan dibatalkan.");
    } });
  }

  async function commit() {
    if (!pending) return;
    const { decision, next } = pending;
    pending = null;
    document.querySelectorAll(".toast").forEach((node) => node.remove());
    try {
      await api.decide(checkId, decision);
      location.href = next;
    } catch (error) {
      try {
        const saved = await api.check(checkId);
        const recording = saved.decision;
        const expectedUntil = decision.action === "wait"
          ? new Date(Date.parse(result.comparison.today) + decision.days * 86400000).toISOString().slice(0, 10) : null;
        if (recording?.action === decision.action && (!expectedUntil || recording.until === expectedUntil)) {
          location.href = next;
          return;
        }
        if (recording && recording.action !== "wait") {
          result = saved;
          draw();
        }
      } catch { /* The saved check ID stays in the URL for retry after reconnecting. */ }
      setSaving(false);
      toast(error.message);
    }
  }

  // Leaving during the undo window still saves the decision.
  window.addEventListener("pagehide", () => {
    if (!pending || !checkId) return;
    clearTimeout(pending.timer);
    fetch("/profiles/" + encodeURIComponent(state.profile) + "/checks/" + encodeURIComponent(checkId) + "/decision", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(pending.decision), keepalive: true,
    });
    pending = null;
  });

  // Ask about reminders once, right after the first "Tunda dulu" (permission priming).
  let waitDays = null;
  document.getElementById("notify-yes").onclick = async () => {
    const permission = await Antive.askNotifications();
    Object.assign(settings, { notifyAsked: true, notifyPaused: permission === "granted" }); saveSettings();
    if (permission !== "granted") toast("Pengingat tetap muncul di Beranda saat waktunya habis.");
    decide({ action: "wait", days: waitDays }, "ditunda.html");
  };
  document.getElementById("notify-no").onclick = () => {
    Object.assign(settings, { notifyAsked: true, notifyPaused: false }); saveSettings();
    decide({ action: "wait", days: waitDays }, "ditunda.html");
  };

  waitOptions.addEventListener("click", (event) => {
    const choice = event.target.closest("[data-days]");
    if (!choice) return;
    waitDays = Number(choice.dataset.days);
    if (!settings.notifyAsked) sheet("notify-sheet");
    else decide({ action: "wait", days: waitDays }, "ditunda.html");
  });
  buyOptions.addEventListener("click", (event) => {
    const choice = event.target.closest("[data-buy]");
    if (choice) decide({ action: choice.dataset.buy }, "riwayat.html");
  });
  document.getElementById("skip").onclick = () => decide({ action: "skip" }, "riwayat.html");
  window.addEventListener("pageshow", (event) => { if (event.persisted) load(); });
  load();
})();
