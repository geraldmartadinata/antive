(() => {
  const { api, state, draft, resultLink, rupiah, day: formatDate, daysBetween, escape, icon, toast, showError, sheet, closeSheet, settings, saveSettings } = Antive;
  const UNDO_MS = 6000;
  const englishUI = Antive.locale === "en-US";
  const reflectionText = (id, en) => englishUI ? en : id;
  const day = (value) => value ? formatDate(value) : reflectionText("Belum ditentukan", "Not specified");
  const number = (value) => value.toLocaleString(Antive.locale);
  const count = (value, id, one, many) => `${number(value)} ${reflectionText(id, value === 1 ? one : many)}`;
  function localizedError(error) {
    if (englishUI && error.message === "Riwayat lokal tidak dapat dibaca.") return "History saved in this browser could not be read.";
    return window.AntivePrefs?.t(error.message) || error.message;
  }

  // Translate the exact editorial response. The engine remains the only authority on which prompt and source apply.
  const englishReflections = new Map([
    ["Cek nominal angsuran, jumlah pembayaran, jatuh tempo pertama, dan total biaya awal sebelum membandingkan. Biaya yang belum disebut bukan berarti nol.",
      "Before comparing, check each instalment amount, the number of payments, the first due date and the total upfront cost. A fee that hasn't been stated isn't zero."],
    ["Kalau kebutuhannya mendesak, ada pilihan yang tetap memenuhi kebutuhan ini dan menyisakan dana untuk pengeluaran wajib?",
      "If this is urgent, is there an option that meets your need and still leaves enough for essential expenses?"],
    ["Setelah uang muka, angsuran, dan biaya wajib dijumlahkan, berapa selisihnya dari harga tunai? Cek apakah biaya admin sudah termasuk agar tidak dihitung dua kali.",
      "Once you add the down payment, instalments and required fees, how much more or less is that than the cash price? Check whether the admin fee is already included so you don't count it twice."],
    ["Kalau bayar tunai sekarang, apakah pos untuk tagihan yang akan jatuh tempo masih cukup?",
      "If you pay in cash now, will you still have enough for upcoming bills?"],
    ["Kalau promonya lewat, apakah pembelian ini masih jadi prioritas dibanding tagihan berikutnya?",
      "If the offer ends, would you still put this purchase ahead of your next bill?"],
    ["Kalau bayar tunai sekarang, apakah setoran ke tujuan tabungan masih bisa berjalan? Bandingkan dengan membeli nanti atau memilih yang lebih murah.",
      "If you pay in cash now, can you still put money toward your savings goal? Compare that with buying later or choosing a cheaper option."],
    ["Kalau dibayar tunai hari ini, apa yang perlu dikurangi? Adakah pilihan yang tetap memenuhi kebutuhan dengan biaya lebih rendah?",
      "If you pay in cash today, what would you need to cut back on? Is there a lower-cost option that still meets your need?"],
    ["Kalau promonya hilang atau teman tidak ikut membeli, apa barang ini masih kamu pilih?",
      "Would you still choose this item if the offer ended or your friends weren't buying it?"],
    ["Kapan barang ini akan dipakai, dan fungsi apa yang belum terpenuhi sekarang? Kalau masih ragu, simpan dulu rencananya dan tinjau lagi saat siap.",
      "When will you use this item, and what need would it meet that isn't met now? If you're still unsure, save the plan and revisit it when you're ready."],
  ]);

  const englishReference = new Map([
    ["installment_terms", ["OJK, Consumer Education: Using PayLater Wisely (p. 15)", "Using PayLater Wisely, p. 15 (PDF p. 17)"]],
    ["budgeting", ["OJK, Family Financial Planning, Section 3: Budgeting", "Section 3: What is a budget? and Benefits of budgeting, pp. 30–35 (PDF pp. 18–20)"]],
    ["pressure", ["Sin et al., Dark patterns in online shopping (Behavioural Public Policy)", "Behavioural Public Policy 9(1), pp. 61–87, abstract and introduction; published online 2022"]],
    ["reflection", ["Moser, Schoenebeck & Resnick, Impulse Buying: Design Practices and Consumer Needs (CHI 2019)", "CHI 2019, Participant Strategies for Self-control: Successful Strategies"]],
  ]);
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
  let loadingResult = false;
  const waitForm = document.getElementById("wait-date-form");
  const waitDate = document.getElementById("wait-date");
  const waitDateGroup = document.getElementById("wait-date-group");
  const waitStatus = document.getElementById("wait-status");
  const notifySheet = document.getElementById("notify-sheet");
  // These controls are shared by both result runtimes.
  waitDateGroup.querySelector("label").textContent = reflectionText("Tanggal cek ulang", "Review date");
  document.getElementById("wait-save").textContent = reflectionText("Simpan penundaan", "Save pause");
  let localWaitChoice = null;
  let waitingReminder = null;
  let reminderBusy = false;
  const plusDays = (base, n) => new Date(Date.parse(base) + n * 86400000).toISOString().slice(0, 10);
  let mode = null;
  const localMode = () => mode === "browser_demo" && Antive.runtime()?.capabilities?.local_journal === true;
  const canSave = () => mode === "writable" || localMode();

  /* ---------- Refocus on impulse buying: mood, pause by default, valid reason to buy early ---------- */
  const { impulse } = Antive;
  const tr = reflectionText;
  const moodKey = () => "antive-v2-mood:" + state.profile + ":" + (checkId || draftEntry?.requestId || "");
  let mood = null;
  let pendingReason = null;
  let socraticNow = null;
  let impulseNow = null;
  const impulseBand = percent => percent <= 30 ? "light" : percent <= 60 ? "reflect" : "pause";
  // One impulse signal from whichever reflection the Cek page used: the agreement questions or Regret Lab.
  function impulseFrom(socratic, regret) {
    if (socratic) return { band: socratic.band, planned: socratic.context?.planned };
    if (!regret) return null;
    const percent = window.AntiveRegretLab?.impulseIndex?.(regret.dto);
    const plan = regret.dto?.answers?.planning;
    const planned = { prior_plan: 5, changed_plan: 2, new_today: 0 }[plan];
    if (percent == null && planned === undefined) return null;
    return { band: percent == null ? undefined : impulseBand(percent), planned };
  }
  const MOODS = [
    ["calm", tr("Tenang", "Calm"), "sentiment_calm"], ["happy", tr("Senang", "Excited"), "sentiment_very_satisfied"],
    ["bored", tr("Bosan", "Bored"), "sentiment_neutral"], ["stressed", tr("Stres atau sedih", "Stressed or sad"), "sentiment_dissatisfied"],
    ["tired", tr("Capek", "Tired"), "bedtime"], ["rushed", tr("Buru-buru", "Rushed"), "bolt"],
  ];
  function loadMood() {
    try { mood = sessionStorage.getItem(moodKey()); } catch { mood = null; }
    if (!impulse.moods.includes(mood)) mood = result?.decision?.reflection?.mood || null;
  }
  // What is saved with a decision: the Cek reflection's band and "planned" score, plus the mood.
  function currentReflection() {
    const r = { mood };
    if (impulseNow) { r.band = impulseNow.band; r.planned = impulseNow.planned; }
    return impulse.clean(r);
  }
  function moodCard() {
    const note = mood && mood !== "calm"
      ? tr("Perasaan seperti bosan, stres, senang berlebihan, atau buru-buru sering mendorong belanja spontan. Bukan salah, cukup disadari.",
        "Feelings like boredom, stress, excitement or rush often drive spontaneous buying. It's not wrong, just worth noticing.")
      : mood === "calm" ? tr("Bagus. Keputusan yang tenang biasanya lebih awet.", "Good. Calm decisions tend to hold up.") : "";
    return `<section class="card stack mood-card" aria-labelledby="mood-title" id="mood-card">
      <p class="eyebrow" id="mood-title" style="margin:0">${tr("Cek perasaan", "Mood check")}</p>
      <h2 class="h-section" style="margin:0">${tr("Lagi merasa apa sekarang?", "How are you feeling right now?")}</h2>
      <div class="chips" role="group" aria-labelledby="mood-title">${MOODS.map(([value, text, symbol]) =>
        `<button type="button" class="chip" data-mood="${value}" aria-pressed="${mood === value}">${icon(symbol)} ${escape(text)}</button>`).join("")}</div>
      <p class="small muted mood-note" id="mood-note">${escape(note)}</p>
    </section>`;
  }
  function stillWantCard() {
    const band = result.decision?.reflection?.band || impulseNow?.band;
    const level = band === "pause" ? tr("tinggi", "high") : band === "reflect" ? tr("sedang", "moderate") : band === "light" ? tr("rendah", "low") : null;
    return `<section class="card stack still-card" aria-labelledby="still-title">
      <p class="eyebrow" style="margin:0">${tr("Jeda selesai", "Pause over")} · ${day(result.decision.until)}</p>
      <h2 class="h-section" id="still-title" style="margin:0;font-size:22px">${tr("Masih mau barang ini?", "Do you still want this?")}</h2>
      <p class="muted" style="margin:0">${level
        ? tr(`Saat kamu menunda, sinyal impulsifnya ${level}. Bagaimana rasanya sekarang?`, `When you paused, the impulse signal was ${level}. How does it feel now?`)
        : tr("Kamu sudah menunggu. Putuskan dengan tenang.", "You've waited. Decide calmly.")}</p>
      <div class="actions">
        <button type="button" class="btn primary" id="still-yes">${tr("Masih mau, beli", "Still want it, buy")}</button>
        <button type="button" class="btn secondary" id="still-no">${tr("Sudah nggak mau", "Don't want it anymore")}</button>
        <button type="button" class="btn ghost" id="still-wait">${tr("Tunda lagi", "Wait longer")}</button>
      </div>
    </section>`;
  }
  page.addEventListener("click", (event) => {
    const button = event.target.closest("[data-mood]");
    if (!button) return;
    mood = button.dataset.mood;
    try { sessionStorage.setItem(moodKey(), mood); } catch { /* storage unavailable */ }
    for (const chip of page.querySelectorAll("[data-mood]")) chip.setAttribute("aria-pressed", String(chip === button));
    const note = document.getElementById("mood-note");
    if (note) note.textContent = mood !== "calm"
      ? tr("Perasaan seperti bosan, stres, senang berlebihan, atau buru-buru sering mendorong belanja spontan. Bukan salah, cukup disadari.",
        "Feelings like boredom, stress, excitement or rush often drive spontaneous buying. It's not wrong, just worth noticing.")
      : tr("Bagus. Keputusan yang tenang biasanya lebih awet.", "Good. Calm decisions tend to hold up.");
  });

  const labels = {
    cash_now: reflectionText("Bayar sekarang", "Pay now"),
    next_income: reflectionText("Bayar saat pemasukan masuk", "Pay when income arrives"),
    installment: reflectionText("Bayar dengan cicilan", "Pay in instalments"),
  };
  const fields = {
    price: reflectionText("harga tunai", "cash price"),
    payment: reflectionText("cicilan per bulan", "monthly payment"),
    months: reflectionText("jumlah bulan", "number of months"),
    first_due: reflectionText("tanggal bayar pertama", "first payment date"),
    upfront: reflectionText("biaya awal", "upfront cost"),
  };
  const decisions = {
    buy_cash: reflectionText("Dibeli tunai", "Bought in cash"),
    buy_installment: reflectionText("Dibeli dengan cicilan", "Bought in instalments"),
    wait: reflectionText("Ditunda", "Paused"),
    skip: reflectionText("Batal dibeli", "Decided not to buy"),
  };

  const money = (value) => value === null ? reflectionText("Belum dikonfirmasi", "Not confirmed") : rupiah(value);
  const notReady = (option) => option.status !== "ready";
  const canRecordPurchase = () => result.comparison.options.some((option) =>
    option.kind !== "next_income" && !notReady(option));

  function contributions(option) {
    if (notReady(option)) {
      const missing = option.missing.map((name) => fields[name]).filter(Boolean);
      return [["amber", missing.length
        ? reflectionText("Lengkapi: ", "Still needed: ") + missing.join(", ") + "."
        : reflectionText("Periksa rincian pembayaran.", "Check the payment details.")]];
    }
    const points = [];
    if (option.purchase_gap) {
      points.push(["rose", reflectionText(`Melebihi ruang belanja hingga ${rupiah(option.purchase_gap)} per pembayaran`,
        `Up to ${rupiah(option.purchase_gap)} over your spending room per payment`)]);
    }
    for (const gap of [...option.bill_gaps, ...option.goal_gaps]) {
      points.push(["rose", reflectionText(`${gap.name} (${day(gap.due)}) kurang ${rupiah(gap.short)}`,
        `${gap.name} (due ${day(gap.due)}): ${rupiah(gap.short)} short`)]);
    }
    if (option.checked_until) points.push(["muted", reflectionText("Tagihan dan setoran diperhitungkan sampai ", "Includes bills and savings deposits through ") + day(option.checked_until)]);
    if (option.terms) {
      const { payment, months, first_due, upfront } = option.terms;
      const details = !checkId ? draftEntry?.displayDetails : null;
      const base = details?.basePayment, monthlyFee = details?.monthlyFee;
      const hasSeparateFee = Number.isSafeInteger(base) && base > 0 &&
        Number.isSafeInteger(monthlyFee) && monthlyFee > 0 &&
        base + monthlyFee === payment && payment * months + upfront === option.total;
      if (hasSeparateFee) {
        const breakdown = `${rupiah(base)} + ${rupiah(monthlyFee)}`;
        points.push(["muted", reflectionText(
          `${breakdown} per bulan (cicilan + biaya terpisah), selama ${count(months, "bulan", "month", "months")} mulai ${day(first_due)}`,
          `${breakdown} monthly (instalment + separate fee), for ${count(months, "bulan", "month", "months")} from ${day(first_due)}`)]);
      } else {
        points.push(["muted", reflectionText(`${rupiah(payment)} × ${count(months, "bulan", "month", "months")}, mulai ${day(first_due)}`,
          `${rupiah(payment)} × ${count(months, "bulan", "month", "months")}, starting ${day(first_due)}`)]);
      }
      points.push(["muted", reflectionText(`Biaya awal ${rupiah(upfront)} · Total ${rupiah(option.total)}`,
        `Upfront cost ${rupiah(upfront)} · Total ${rupiah(option.total)}`)]);
      points.push(["muted", hasSeparateFee
        ? reflectionText("Total sudah termasuk biaya bulanan terpisah yang dikonfirmasi. Biaya lain tidak ditambahkan otomatis.",
          "The total includes the separate monthly fee you entered. Other costs aren't added automatically.")
        : reflectionText("Total hanya mencakup cicilan dan biaya awal yang kamu isi. Bunga, biaya layanan dan langganan bulanan tidak ditambahkan otomatis. Pastikan nilainya sudah sesuai penawaran.",
          "The total covers the instalments and upfront cost you entered. Interest, service fees and monthly subscriptions aren't added automatically. Check the amounts against the offer.")]);
      if (option.extra_cost > 0) points.push(["amber", reflectionText(`Lebih mahal ${rupiah(option.extra_cost)} dari harga tunai`,
        `${rupiah(option.extra_cost)} more than the cash price`)]);
      if (option.extra_cost < 0) points.push(["sage", reflectionText(`Lebih murah ${rupiah(-option.extra_cost)} dari harga tunai`,
        `${rupiah(-option.extra_cost)} less than the cash price`)]);
    }
    return points;
  }

  // One plain sentence on top of each option: the thing that matters most.
  function verdict(option) {
    if (notReady(option)) return reflectionText("Lengkapi rincian dulu untuk melihat dampaknya", "Complete the payment details to see the impact");
    if (option.fits && impulseNow && impulseNow.band !== "light") return reflectionText("Muat di anggaran, tapi sinyal impulsifnya belum rendah. Muat bukan berarti harus dibeli.",
      "Fits your budget, but the impulse signal isn't low. Fitting doesn't mean you have to buy it.");
    if (option.fits) return option.kind === "installment" && option.extra_cost > 0
      ? reflectionText(`Muat di anggaran, tapi total lebih mahal ${rupiah(option.extra_cost)}`,
        `Fits your budget, but costs ${rupiah(option.extra_cost)} more than paying cash`)
      : reflectionText("Muat di anggaranmu", "Fits your budget");
    const bills = option.bill_gaps.reduce((sum, gap) => sum + gap.short, 0);
    if (bills) return reflectionText(`Tagihan jadi kurang ${rupiah(bills)}`, `${rupiah(bills)} short for bills`);
    if (option.purchase_gap) return reflectionText(`Lebih ${rupiah(option.purchase_gap)} dari ruang belanja`, `${rupiah(option.purchase_gap)} over your spending room`);
    const goals = option.goal_gaps.reduce((sum, gap) => sum + gap.short, 0);
    return reflectionText(`Setoran tabungan kurang ${rupiah(goals)}`, `${rupiah(goals)} short for savings deposits`);
  }

  function optionLabel(option, paymentMethod) {
    if (option.kind === "installment") {
      paymentMethod = option.method ?? paymentMethod;
      if (paymentMethod === "paylater") return reflectionText("Bayar dengan PayLater", "Pay with PayLater");
      if (paymentMethod === "credit") return reflectionText("Bayar dengan kredit", "Pay with credit");
    }
    return labels[option.kind];
  }

  function waitLimit(today) {
    const end = new Date(today + "T00:00:00Z"), month = end.getUTCMonth();
    end.setUTCFullYear(end.getUTCFullYear() + 5);
    if (end.getUTCMonth() !== month) end.setUTCDate(0);
    return end.toISOString().slice(0, 10);
  }

  function optionCard(option, paymentMethod) {
    const softened = option.fits && impulseNow && impulseNow.band !== "light";
    const tone = notReady(option) ? "amber" : option.fits ? (softened ? "amber" : "sage") : "rose";
    const signs = { rose: "error", amber: "info", sage: "check_circle", muted: "receipt_long" };
    return `<article class="option ${option.fits ? "best" : ""}">
      <div class="between"><div><h3 class="h-section">${optionLabel(option, paymentMethod)}</h3>
      ${option.pay_on ? `<span class="small muted">${day(option.pay_on)}</span>` : ""}</div>
      </div>
      <p class="verdict ${tone}">${icon(notReady(option) ? "edit_note" : option.fits ? (softened ? "info" : "check_circle") : "error", "filled")}<span>${escape(verdict(option))}</span></p>
      <ul>${contributions(option).map(([style, text]) => `<li>${icon(signs[style], style)}<span data-no-i18n>${escape(text)}</span></li>`).join("")}</ul>
    </article>`;
  }

  function firstShortfall(option) {
    const gaps = [
      ...(option.payments || []).map(p => ({on:p.on, amount:p.gap, kind:"payment"})),
      ...(option.bill_gaps || []).map(p => ({on:p.due, amount:p.short, kind:"bill"})),
      ...(option.goal_gaps || []).map(p => ({on:p.due, amount:p.short, kind:"goal"})),
    ].filter(p => Number.isSafeInteger(p.amount) && p.amount > 0 &&
      typeof p.on === "string" && /^\d{4}-\d{2}-\d{2}$/.test(p.on));
    return gaps.sort((a,b) => a.on.localeCompare(b.on))[0];
  }

  function immediateCashGap(comparison) {
    const cash = comparison.options.find(o => o.kind === "cash_now" && !notReady(o));
    const gap = cash?.payments?.[0]?.gap;
    return Number.isSafeInteger(gap) && gap > 0 ? gap : null;
  }

  // This reads actual projected gaps, never the reflection, the receipt
  // suggestions, or a gap from an unchosen financing offer.
  function budgetWarning(comparison, selected, installment) {
    const t = reflectionText;
    const cashGap = immediateCashGap(comparison);
    const finance = installment && selected?.kind === "installment" && !notReady(selected)
      ? firstShortfall(selected) : null;
    if (!cashGap && !finance) return "";
    const impact = finance?.kind === "bill" ? t("kekurangan untuk tagihan", "bill shortfall")
      : finance?.kind === "goal" ? t("kekurangan untuk setoran tabungan", "savings deposit shortfall")
      : t("kekurangan ruang belanja", "spending room shortfall");
    return `<aside class="card stack result-budget-warning" data-budget-warning aria-labelledby="budget-warning-title" data-no-i18n>
      <h2 class="h-section" id="budget-warning-title">${t("Ada kekurangan di anggaran", "The budget shows a shortfall")}</h2>
      <ul>
        ${cashGap ? `<li data-cash-gap><strong>${t("Jika bayar tunai sekarang", "If paying in cash now")}:</strong>
          ${t("ruang belanja kurang", "spending room is short by")} <span class="amount">${rupiah(cashGap)}</span>.</li>` : ""}
        ${finance ? `<li data-financing-gap><strong>${t("Jika bayar dengan cicilan", "If paying in instalments")}:</strong> ${impact}
          <span class="amount">${rupiah(finance.amount)}</span> ${t("pada", "on")} ${day(finance.on)}.</li>` : ""}
      </ul>
      <p class="hint">${t("Ini hasil dari angka dan jadwal pembayaran, bukan dari jawaban refleksi. Tiap cara bayar dihitung sendiri.",
        "These figures come from the amounts and payment dates, not your reflection answers. Each payment option is calculated separately.")}</p>
    </aside>`;
  }

  function leadSummary(option, installment) {
    const t = reflectionText;
    const p = option?.payments?.[0];
    if (!option || notReady(option) || !p ||
        !Number.isSafeInteger(p.room) || !Number.isSafeInteger(p.amount)) {
      return `<div class="remainder"><p>${t("Dampak belum dihitung. Lengkapi rincian pembayaran.", "Impact not calculated. Complete the payment details.")}</p></div>`;
    }
    const gap = installment ? firstShortfall(option) : null;
    if (gap) {
      const title = gap.kind === "bill" ? t("Kekurangan pertama untuk tagihan", "First bill shortfall")
        : gap.kind === "goal" ? t("Kekurangan pertama untuk setoran", "First savings deposit shortfall")
        : t("Kekurangan ruang belanja pertama", "First spending room shortfall");
      return `<div class="remainder ledger-short">
        <p>${title}</p><strong class="h-display amount">${rupiah(gap.amount)}</strong>
        <p class="small muted ledger-simulation">${day(gap.on)} · ${t("Berdasarkan anggaran contoh.", "Based on the sample budget.")}</p>
        <dl class="ledger-calculation"><div><dt>${t("Pembayaran pertama", "First payment")} · ${day(p.on)}</dt><dd class="amount">${rupiah(p.amount)}</dd></div>
          <div><dt>${t("Ruang sebelum bayar", "Room before payment")}</dt><dd class="amount">${rupiah(p.room)}</dd></div></dl>
      </div>`;
    }
    if (installment && option.fits !== true) {
      return `<div class="remainder"><p>${t("Periksa dampak sepanjang tenor di bawah.", "Review the impact over the full term below.")}</p></div>`;
    }
    const rest = p.room - p.amount;
    const used = p.room > 0 ? Math.max(0, Math.min(100, 100*p.amount/p.room)) : 0;
    return `<div class="remainder${rest < 0 ? " ledger-short" : ""}">
      <p>${rest < 0 ? t("Kekurangan ruang belanja","Spending room shortfall") : t("Sisa ruang belanja","Spending room left")} ${installment ? t("setelah pembayaran pertama","after the first payment") : t("setelah pembayaran","after payment")}</p>
      <strong class="h-display amount">${rupiah(Math.abs(rest))}</strong>
      ${p.room > 0 ? `<div class="ledger-track" aria-hidden="true" style="--used:${used}%"><span></span></div>` : ""}
      <dl class="ledger-calculation"><div><dt>${t("Ruang sebelum bayar", "Room before payment")}</dt><dd class="amount">${rupiah(p.room)}</dd></div>
        <div><dt>${t("Nominal bayar", "Payment amount")}</dt><dd class="amount">${rupiah(p.amount)}</dd></div></dl>
      <p class="small muted ledger-simulation">${day(p.on)} · ${t("Bukan saldo rekening.", "Not an account balance.")}</p>
    </div>`;
  }

  function readySocratic(context) {
    const scorer = window.AntiveSocratic;
    const output = scorer?.analyze(context);
    if (output?.status !== "ready") return null;
    return {context, low:output.min, high:output.max, band:output.band, maximum:scorer.maximum};
  }

  function draftSocratic() {
    return readySocratic(draftEntry?.displayDetails?.socratic_context)?.context || null;
  }

  // A rating of 1 on a protective statement has risk strength 4; the
  // neutral/mixed ratings and null optional answers are never shown as risks.
  function strongestLikertReasons(context) {
    const t = reflectionText;
    const items = [
      ["planned", true, 2, t("Pembelian ini belum kamu rencanakan sebelumnya.", "You hadn’t planned this purchase beforehand.")],
      ["urge", false, 3, t("Dorongan untuk beli sekarang terasa kuat.", "The urge to buy right now feels strong.")],
      ["pressure", false, 1, t("Promo atau tren membuatmu ingin membeli lebih cepat.", "A promotion or trend is making you want to buy sooner.")],
      ["compared", true, 1, t("Kamu belum banyak membandingkan pilihan lain.", "You haven’t done much to compare other options.")],
      ["considerTomorrow", true, 1, t("Menurut jawabanmu, kecil kemungkinan kamu masih mempertimbangkannya besok jika penawarannya sama.", "You said you would be unlikely to still consider it tomorrow even if the offer stayed the same.")],
    ];
    return items.flatMap(([key, inverse, weight, text]) => {
      if (context.version===4 && key!=="urge" && key!=="pressure") return [];
      const value = context[key];
      if (!Number.isInteger(value) || value < 0 || value > 5) return [];
      const signal = inverse ? 5 - value : value;
      return signal >= 4 ? [{text, score:signal * weight}] : [];
    }).sort((a,b) => b.score - a.score).map(row => row.text);
  }

  function protectiveLikertContext(context) {
    const t = reflectionText;
    return [
      [context.planned >= 4, t("Pembelian sudah direncanakan sebelumnya.", "You had planned the purchase beforehand.")],
      [context.urge !== null && context.urge <= 1, t("Dorongan membeli sekarang tidak terasa kuat.", "The urge to buy right now wasn’t strong.")],
      [context.pressure !== null && context.pressure <= 1, t("Promo atau tren tidak banyak mempercepat keputusanmu.", "A promotion or trend wasn’t pushing you to buy much sooner.")],
      [context.compared >= 4, t("Kamu sudah membandingkan pilihan lain.", "You had compared other options.")],
      [context.considerTomorrow >= 4, t("Kamu masih akan mempertimbangkannya besok jika penawarannya sama.", "You would still consider it tomorrow if the offer stayed the same.")],
    ].flatMap(([confirmed, text]) => confirmed ? [text] : []);
  }

  // The index summarizes only answers collected on this card. It is not a
  // calibrated probability, diagnosis, model score or permission to buy.
  function socraticCard(answer) {
    const {context, low, high, band, maximum} = answer;
    const t = reflectionText;
    const title = band === "pause" ? t("Beri dirimu waktu sebelum memutuskan", "Give yourself time before deciding")
      : band === "reflect" ? t("Coba cek apa yang mendorongmu", "Check what’s driving the purchase")
      : t("Cek kebutuhan dan anggaranmu", "Check your needs and budget");
    const prompt = band === "pause"
      ? t("Kalau keputusan ini bisa menunggu, apakah besok barang ini masih akan jadi prioritas?",
        "If this can wait, would the item still be a priority tomorrow?")
      : band === "reflect"
        ? t("Apa yang akan berubah kalau kamu tidak membeli hari ini?", "What would change if you didn’t buy it today?")
        : t("Kapan barang ini akan dipakai, dan kebutuhan apa yang dipenuhi?", "When will you use it, and what need would it meet?");
    const reasons = strongestLikertReasons(context);
    const protective = protectiveLikertContext(context);
    const lower = Math.round(low * 100 / maximum), upper = Math.round(high * 100 / maximum);
    const number = lower === upper ? `${lower}%` : `${lower}–${upper}%`;
    const level = band === "pause" ? t("Tinggi", "High") : band === "reflect" ? t("Sedang", "Moderate") : t("Rendah", "Low");
    return `<section class="card stack impulse-decision" data-impulse-reflection aria-labelledby="impulse-title" data-no-i18n>
      <p class="eyebrow">${t("Refleksi sebelum membeli", "Purchase reflection")}</p>
      <h2 class="h-section" id="impulse-title" tabindex="-1">${title}</h2>
      <div class="signal-index">
        <p class="signal-index-values"><span>${t("Indeks sinyal impulsif", "Impulse signal index")}: <span data-impulse-band>${level}</span></span><strong>${number}</strong></p>
        <div class="signal-index-track" aria-hidden="true" style="--signal-min:${lower}%;--signal-max:${upper}%">
          <span></span><span></span>
        </div>
        <p class="small muted">${high !== low
          ? t("Ditampilkan sebagai rentang karena beberapa pertanyaan lanjutan tidak diperlukan untuk menentukan kategori ini.",
            "Shown as a range because some follow-up questions weren’t needed to determine this category.")
          : t("Dihitung dari jawaban yang kamu pilih.", "Calculated from the answers you gave.")}
          ${t("Ini indeks refleksi, bukan peluang kamu akan membeli.", "It’s a reflection index, not the probability that you’ll buy.")}
          ${t("Skor rendah bukan tanda anggaran cukup atau saran untuk membeli.", "A low score doesn’t mean the purchase fits your budget or that you should buy.")}
</p>
      </div>
      ${true ? `<p class="question">${prompt}</p>` : ""}
      ${reasons.length ? `<div data-impulse-reasons>
        <p><strong>${t("Sinyal kuat dari jawabanmu", "Strong signals from your answers")}</strong></p>
        <ul>${reasons.map(reason => `<li>${escape(reason)}</li>`).join("")}</ul>
      </div>` : `<p class="hint">${t("Tidak ada sinyal kuat pada jawaban yang kamu isi.", "None of the answers you gave indicated a strong signal.")}</p>`}
      ${protective.length ? `<details class="result-details" data-impulse-protective>
        <summary>${t("Konteks lain dari jawabanmu", "Other context from your answers")}</summary>
        <ul>${protective.map(reason => `<li>${escape(reason)}</li>`).join("")}</ul>
      </details>` : ""}
      ${true ? `<a class="journal-link" href="sumber.html#cari-panduan">${t("Cari panduan dan rujukan", "Find guidance and references")}</a>` : ""}
    </section>`;
  }

  function checkedFollowup(value, assessment) {
    if (!assessment?.context) return null;
    return window.AntiveContextFollowups?.clean(value) || null;
  }

  function draftFollowup() {
    const details = draftEntry?.displayDetails;
    return checkedFollowup(details?.context_followup, readySocratic(details?.socratic_context));
  }

  function currentContextFollowup(followup, comparison, selected, installment, historical) {
    if (!followup?.budget) return followup;
    // A saved answer describes the original check. Never show it as advice
    // for a cash gap that no longer exists or an unrelated financing path.
    const budget = followup.budget;
    const applicable = budget.kind === "cash_gap" ? immediateCashGap(comparison) !== null
      : budget.kind === "financing_detail" && installment && selected?.kind === "installment" &&
        (selected.status === "incomplete" || (selected.status === "ready" && (!historical || firstShortfall(selected))));
    if (applicable) return followup;
    return followup.purchase ? {...followup,budget:null} : null;
  }

  function contextFollowupCard(followup, assessment, historical = false) {
    if (!followup) return "";
    const t = reflectionText;
    const context = assessment.context;
    const budget = followup.budget;
    const purchase = followup.purchase;
    const budgetNote = budget?.kind === "cash_gap" ? (budget.answer ?
      [t("Cek kembali rencana menutup kekurangan", "Check your plan for the shortfall"),
        t("Kamu sudah punya rencana. Cek nominal dan sumber dananya tanpa mengambil jatah tagihan atau kebutuhan pokok. Sumber dana yang belum tercatat tidak masuk hitungan anggaran.",
          "You have a plan. Check the amount and where the money would come from without using funds for bills or essentials. Funds not recorded in the budget aren’t included in the calculation.")] :
      [t("Temukan cara menutup selisihnya dulu", "Work out how to cover the shortfall first"),
        t("Kamu belum punya rencana menutup selisih. Bandingkan pilihan yang lebih murah atau cek lagi anggaranmu sebelum memutuskan.",
          "You don’t have a plan to cover the difference yet. Compare a lower-cost option or recheck your budget before deciding.")]) :
      budget?.kind === "financing_detail" ? (budget.answer ?
        [t("Cocokkan penawaran dengan hitungan", "Check the offer against the calculation"),
          t("Kamu sudah mengecek penawaran. Pastikan total pembayaran dan tanggal di sini sama dengan penawaran; jawabanmu tidak mengisi rincian yang masih kosong.",
            "You’ve reviewed the offer. Make sure the total and dates here match it; this answer doesn’t fill in any missing terms.")] :
        [t("Periksa tagihan sebelum lanjut", "Check what you’d owe before continuing"),
          t("Cek total pembayaran, biaya awal, dan tanggal jatuh tempo. Bandingkan nominal tiap tanggal dengan dana setelah kebutuhan pokok.",
            "Check the total, upfront cost, and due dates. Compare what’s due each time with what’s left after essentials.")]) : null;
    const drivenByPromo = purchase?.kind === "no_promo" && !purchase.answer;
    const replacementCanWait = purchase?.kind === "replacement" && purchase.answer && context.urge >= 4;
    const noFirstUse = purchase?.kind === "near_term_use" && !purchase.answer;
    const review = drivenByPromo || replacementCanWait || noFirstUse;
    const purchaseNote = purchase?.kind === "no_promo" ? (purchase.answer ?
      [t("Barang ini masih dipertimbangkan tanpa promo", "You’d still consider it without the promotion"),
        t("Bandingkan harga normal dan pilihan yang setara. Itu bisa membantu memisahkan manfaat barang dari penawarannya.",
          "Compare the usual price and equivalent options. That helps separate the item’s value from the deal.")] :
      [t("Promo atau tren tampaknya ikut menentukan", "The promotion or trend seems to matter"),
        t("Tanpa penawaran itu, kamu tidak akan mempertimbangkannya. Coba pakai harga normal sebagai pembanding atau lihat lagi setelah promonya lewat.",
          "You wouldn’t consider it without the offer. Try comparing at the usual price or revisit it after the promotion ends.")]) :
      purchase?.kind === "replacement" ? (purchase.answer ?
        [t("Bandingkan opsi pengganti dulu", "Compare replacement options first"),
          replacementCanWait ? t("Dorongan beli terasa kuat, tapi perangkat sekarang masih memenuhi kebutuhan utama. Coba beri jeda dan bandingkan manfaat upgrade yang benar-benar kamu butuhkan.",
            "The urge is strong, but your current device still meets your main needs. Consider a pause and compare which upgrade benefits you actually need.") :
            t("Perangkat sekarang masih memenuhi kebutuhan utama. Bandingkan manfaat baru dengan biaya menggantinya.",
              "Your current device still meets your main needs. Compare the added benefits with the cost of replacing it.")] :
        [t("Cari opsi yang memenuhi kebutuhan utama", "Compare options that meet your main needs"),
          t("Kalau belum punya perangkat yang sesuai, bandingkan opsi yang menutup kebutuhan itu, termasuk perbaikan jika memungkinkan.",
            "If you don’t have a device that meets the need, compare options that do, including repair if practical.")]) :
      purchase?.kind === "near_term_use" ? (purchase.answer ?
        [t("Kamu sudah tahu kapan barang akan dipakai", "You know when you’ll first use it"),
          t("Bandingkan pilihan yang bisa memenuhi kebutuhan itu pada waktu yang sama.",
            "Compare options that could meet that need at the same time.")] :
        [t("Tentukan pemakaian pertama sebelum membeli", "Work out when you’d first use it"),
          t("Kalau belum jelas kapan atau untuk apa barang dipakai, simpan rencananya dan tinjau saat kebutuhannya lebih jelas.",
            "If you’re not sure when or how you’ll use it, save the plan and revisit it when the need is clearer.")]) : null;
    const row = (which, label, guidance, shouldReview) => guidance ? `<div class="context-followup-row" data-context-${which}>
      <p class="hint">${label}${shouldReview ? ` · <span data-followup-recheck>${t("Layak ditinjau lagi", "Worth a second look")}</span>` : ""}</p>
      <h3>${guidance[0]}</h3><p>${guidance[1]}</p>
    </div>` : "";
    return `<section class="card stack context-followup-summary" data-context-followup aria-labelledby="context-followup-title" data-no-i18n>
      <h2 class="h-section" id="context-followup-title">${t("Pertimbangan dari jawaban lanjutan", "What your follow-up answers suggest")}</h2>
      ${row("budget", t("Rencana pembayaran", "Payment plan"), budgetNote, false)}
      ${row("purchase", t("Alasan pembelian", "Reason for buying"), purchaseNote, review)}
      ${historical && purchaseNote ? `<p class="hint" data-original-reflection>${t(
        "Alasan pembelian ini berasal dari jawaban saat cek awal.",
        "This reason for buying comes from your original check.")}</p>` : ""}
      <p class="hint">${t("Jawaban ini tidak menambah poin impulsif atau mengubah hitungan anggaran.",
        "These answers don’t add impulse points or change the budget calculation.")}</p>
    </section>`;
  }

  const regretCategories = Object.freeze({
    phone:["Ponsel", "Phone"], shoe:["Sepatu", "Shoes"], tumbler:["Tumbler", "Tumbler"],
    generic:["Pembelian umum", "General purchase"],
  });
  const regretPurposes = Object.freeze({
    replacement:["Pengganti barang rusak atau hilang", "Replacing something broken or lost"],
    device_condition:["Kondisi perangkat sekarang", "Condition of your current device"],
    productivity:["Manfaat untuk tugas penting", "Usefulness for important tasks"],
    planning:["Kapan pembelian direncanakan", "When the purchase was planned"],
    first_use:["Rencana pemakaian pertama", "First planned use"],
    trend_survives:["Pilihan tanpa tren", "Choice without the trend"],
    existing_alternative:["Barang pengganti yang sudah dimiliki", "Existing alternatives you own"],
    identity:["Fungsi dan gaya", "Function and style"],
    need:["Kebutuhan yang ingin dipenuhi", "What need this meets"],
    urge:["Dorongan membeli", "Urge to buy"],
    promo_persists:["Pilihan tanpa promo", "Choice without the promotion"],
    deadline:["Batas waktu yang bisa dicek", "How definite the deadline is"],
    alternatives:["Pilihan lain yang sudah dibandingkan", "Alternatives compared"],
    funding:["Rencana menutup kekurangan", "Plan to cover a shortfall"],
    payment:["Kesiapan rincian pembayaran", "Readiness of payment details"],
  });
  const regretFactors = Object.freeze({
    planned:["Perencanaan", "Planning"], urge:["Dorongan membeli", "Urge to buy"],
    promoActive:["Pengaruh promo atau tren", "Promotion or trend influence"],
    deadlineContext:["Kejelasan batas waktu", "How definite the deadline is"],
    compared:["Perbandingan pilihan", "Comparison of alternatives"],
    need:["Kebutuhan yang dikonfirmasi", "Confirmed need"],
    headroom:["Ruang belanja (tidak dikirim ke model)", "Spending room (not sent to the model)"],
  });

  function regretTrace(value) {
    const lab = window.AntiveRegretLab;
    if (!lab?.clean || !lab?.trace) return null;
    try {
      const dto = lab.clean(value);
      if (!dto || !Object.hasOwn(regretCategories, dto.category)) return null;
      const steps = lab.trace(dto, englishUI ? "en" : "id");
      if (!Array.isArray(steps) || steps.length !== dto.trace.length ||
          steps.some(step => !step || !Object.hasOwn(regretPurposes, step.purpose) ||
            typeof step.reason !== "string" || !step.reason.trim() || step.reason.length > 500)) return null;
      return {dto, steps};
    } catch {
      // Research modules never block the core purchase check.
      return null;
    }
  }

  // These are suggestions tied to answers, not scores from the research model.
  function regretTakeaway(answers) {
    const t = reflectionText;
    if (["not_ready","check_again"].includes(answers.funding)) return t(
      "Sebelum mengandalkan dana lain, cek jumlah dan sumbernya tanpa mengambil jatah tagihan atau kebutuhan pokok.",
      "Before relying on other funds, check the amount and its source without drawing from bills or essentials.");
    if (["partly","not_yet"].includes(answers.payment)) return t(
      "Cocokkan total pembayaran, biaya tambahan, dan tanggal bayar pertama dengan penawaran sebelum memutuskan.",
      "Check the full cost, extra fees and first payment date against the offer before deciding.");
    if (window.AntiveRegretLab?.urgentNeed?.(answers)) return t(
      "Kamu memang butuh penggantinya sekarang. Bandingkan harga satu barang setara yang bisa didapat hari ini, supaya tidak membayar lebih dari yang perlu.",
      "You do need a replacement now. Compare the price of one similar item you can get today, so you don’t pay more than you need to.");
    if (answers.deadline === "uncertain") return t(
      "Cek tanggal dan syarat promo terlebih dulu. Klaim batas waktu belum tentu mengharuskan keputusan hari ini.",
      "Check the promotion’s terms and date first. A deadline claim doesn’t automatically mean you need to decide today.");
    if (answers.device_condition === "works" || answers.existing_alternative === "adequate") return t(
      "Bandingkan satu fungsi baru yang kamu butuhkan dengan barang yang sudah bisa dipakai sekarang.",
      "Compare one new function you need with what you can already use.");
    if (answers.trend_survives === "no_longer" || answers.promo_persists === "no_longer") return t(
      "Coba bandingkan harga normal dan barang setara tanpa tren atau promo sebelum memilih.",
      "Compare the usual price and an equivalent item without the trend or promotion before deciding.");
    if (answers.first_use === "scheduled" || answers.need === "planned_use") return t(
      "Cocokkan pilihan dengan pemakaian yang kamu rencanakan, lalu bandingkan satu opsi yang memenuhi fungsi yang sama.",
      "Check the item against your planned use, then compare one option that meets the same need.");
    if (answers.first_use === "none_yet") return t(
      "Sebutkan satu kegiatan yang bisa memakai barang ini. Kalau belum jelas, kamu bisa simpan rencananya dulu.",
      "Think of one activity you’d use this for. If none comes to mind, you can save the plan for later.");
    return t("Tentukan satu kebutuhan utama, lalu bandingkan harga dan kegunaan dengan satu pilihan setara.",
      "Name one main need, then compare the price and usefulness with one equivalent option.");
  }

  const impulsePartNames = Object.freeze({
    urge:["Seberapa ingin membeli", "How much you want it"],
    planning:["Rencana sebelumnya", "Earlier plans"],
    thought:["Kegunaan dan perbandingan", "Use and comparison"],
    pressure:["Tekanan promo atau tren", "Promo or trend pressure"],
  });

  function regretImpulseCard(trace) {
    if (!trace) return "";
    const t = reflectionText;
    const index = window.AntiveRegretLab.impulseIndex?.(trace.dto);
    const breakdown = window.AntiveRegretLab.impulseBreakdown?.(trace.dto, englishUI ? "en" : "id");
    const urgeOnly = trace.dto.version === 2;
    const band = index == null ? null : impulseBand(index);
    const level = breakdown?.urgent ? t("Kebutuhan mendesak", "Urgent need")
      : band === "pause" ? t("Tinggi", "High") : band === "reflect" ? t("Sedang", "Moderate") : t("Rendah", "Low");
    return `<section class="card stack impulse-decision" aria-labelledby="regret-impulse-title" data-no-i18n>
      <h2 class="h-section" id="regret-impulse-title">${t("Indeks sinyal impulsif", "Impulse signal index")}</h2>
      ${index == null ? `<p class="hint">${urgeOnly
        ? t("Indeks perlu jawaban tentang seberapa ingin kamu beli sekarang.", "The index needs your answer about how much you want to buy now.")
        : t("Indeks memerlukan jawaban tentang rencana dan dorongan membeli.", "The index needs answers about your plans and urge to buy.")}</p>` : `
        <div class="signal-index">
          <p class="signal-index-values"><span data-impulse-band>${level}</span><strong>${index}%</strong></p>
          <div class="signal-index-track" aria-hidden="true" style="--signal-min:${index}%"><span></span></div>
          ${breakdown ? `<dl class="signal-parts" data-impulse-parts>
            ${breakdown.parts.map(({key,excused,answers,points,maximum}) => `<div data-impulse-part="${key}">
              <dt>${t(...impulsePartNames[key])}<small>${answers.map(escape).join(" · ")}${excused ? t(" (tidak dihitung)", " (not counted)") : ""}</small></dt>
              <dd>${points}<small> / ${maximum}</small></dd></div>`).join("")}
          </dl>` : ""}
          <p class="small muted">${breakdown?.urgent
            ? t("Kamu butuh pengganti sekarang, jadi dorongan dan rencana tidak menambah indeks. Promo dan perbandingan tetap dihitung. Harga dan cara bayar dinilai terpisah di hitungan anggaran.",
              "You need a replacement now, so your urge and plans don’t add to the index. Promotions and comparison still count. Price and payment are checked separately in the budget result.")
            : breakdown
            ? t("Dihitung dari semua jawaban di atas. Dorongan dan rencana paling berpengaruh. Harga dan cara bayar dinilai terpisah di hitungan anggaran. Ini bukan prediksi.",
              "Calculated from all the answers above. Your urge and your plans count the most. Price and payment are checked separately in the budget result. It isn’t a prediction.")
            : urgeOnly ? t("Indeks ini merangkum seberapa ingin kamu beli sekarang. Ini bukan prediksi.", "This index reflects how much you want to buy now. It isn’t a prediction.")
            : t("Indeks ini merangkum kapan kamu mulai merencanakan pembelian dan seberapa ingin kamu beli sekarang.", "This index reflects when you first planned the purchase and how much you want to buy now.")}</p>
        </div>`}
    </section>`;
  }

  function regretTraceCard(trace) {
    if (!trace) return "";
    const t = reflectionText;
    const category = t(...regretCategories[trace.dto.category]);
    return `<section class="card stack regret-lab-result" data-regret-lab-result aria-labelledby="regret-result-title" data-no-i18n>
      <h2 class="h-section" id="regret-result-title">Regret Lab</h2>
      <p class="regret-trace-caption"><strong>${t("Kategori", "Category")}:</strong> ${category}</p>
      <p class="hint">${t("Pertanyaan mengikuti kategori barang dan jawaban yang sudah diisi. Hasilnya bukan prediksi apakah kamu akan menyesal.",
        "Questions adapt to the item category and the answers you gave. This does not predict whether you’ll regret your purchase.")}</p>
      <p data-regret-takeaway><strong>${t("Langkah yang bisa dicoba", "One step to try")}:</strong> ${regretTakeaway(trace.dto.answers)}</p>
      <details class="regret-math-trace" data-regret-math-trace>
        <summary>${t("Math Trace: kenapa pertanyaan ini dipilih?", "Math Trace: why these questions?")}</summary>
        <div class="stack">
          <p class="hint">${t("Pertanyaan yang relevan dengan kategori atau pembayaran diprioritaskan. Di antara pilihan yang tersedia, Antive membandingkan tambahan informasi yang diharapkan dari skenario fiktif.",
            "Category or payment questions come first when relevant. Among eligible questions, Antive compares expected information gain from fictional scenarios.")}</p>
          <ol data-regret-questions>
            ${trace.steps.map(({purpose,reason}) => `<li data-regret-question="${purpose}"><strong>${t(...regretPurposes[purpose])}</strong><p>${escape(reason)}</p></li>`).join("")}
          </ol>
          <div class="regret-model-trace stack" data-regret-model-trace aria-live="polite"></div>
        </div>
      </details>
    </section>`;
  }

  function regretModelTrace(dto) {
    const t = reflectionText;
    const unavailable = `<p class="hint" data-regret-model-unavailable>${t(
      "Jejak model eksperimen belum tersedia untuk jawaban ini. Perhitungan anggaran tetap bisa digunakan.",
      "An experimental model trace isn’t available for these answers. You can still use the budget calculation.")}</p>`;
    try {
      const features = window.AntiveRegretLab?.features?.(dto, null);
      const assessed = features && window.AntiveRegretModel?.assess?.(features);
      if (assessed?.status === "insufficient") return `<p class="hint" data-regret-model-unavailable>${t(
        "Belum cukup jawaban yang langsung dipakai model eksperimen. Kamu tetap bisa melihat alasan pertanyaannya dan memakai perhitungan anggaran.",
        "Too few of these answers map directly to the experimental model. The reasons for the questions and the budget calculation are still available.")}</p>`;
      if (assessed?.status !== "research" || !Number.isFinite(assessed.margin) ||
          !Number.isFinite(assessed.base) || !Array.isArray(assessed.contributions) ||
          !assessed.contributions.length || assessed.contributions.length > Object.keys(regretFactors).length) return unavailable;
      const seen = new Set();
      for (const row of assessed.contributions) {
        if (!row || !Object.hasOwn(regretFactors, row.feature) || seen.has(row.feature) || !Number.isFinite(row.value)) return unavailable;
        seen.add(row.feature);
      }
      const sum = assessed.contributions.reduce((total,row) => total+row.value,assessed.base);
      if (Math.abs(sum-assessed.margin)>1e-7*Math.max(1,Math.abs(assessed.margin))) return unavailable;
      const value = n => n.toLocaleString(Antive.locale,{maximumFractionDigits:3});
      return `<h3>${t("Faktor model eksperimen", "Experimental model factors")}</h3>
        <p class="hint">${t("Model dipelajari dari data fiktif. Kontribusi menambah atau mengurangi nilai internal model, bukan persentase, sebab-akibat, atau saran membeli.",
          "This model learned from fictional data. Contributions add to or subtract from an internal model value, not a probability, a cause, or purchase advice.")}</p>
        <dl class="regret-model-numbers">
          <div><dt>${t("Nilai dasar model", "Model baseline")}</dt><dd>${value(assessed.base)}</dd></div>
          ${assessed.contributions.map(({feature,value:weight}) => `<div data-regret-factor="${feature}"><dt>${t(...regretFactors[feature])}
            ${features[feature] == null ? ` <small>${t("tidak diisi", "not provided")}</small>` : ""}</dt><dd>${weight>0?"+":""}${value(weight)}</dd></div>`).join("")}
          <div class="regret-model-total"><dt>${t("Jumlah nilai internal", "Internal model value")}</dt><dd>${value(assessed.margin)}</dd></div>
        </dl>
        <p class="hint">${t("Nilai dibulatkan untuk ditampilkan. Model ini tidak mengubah hitungan anggaran.",
          "Values are rounded for display. This model does not change the budget calculation.")}</p>`;
    } catch {
      return unavailable;
    }
  }

  function activateRegretTrace(trace) {
    if (!trace) return;
    const panel = page.querySelector("[data-regret-math-trace]");
    const host = panel?.querySelector("[data-regret-model-trace]");
    if (!host) return;
    const render = () => {
      if (panel.open && !host.childElementCount) host.innerHTML = regretModelTrace(trace.dto);
    };
    panel.addEventListener("toggle", render);
    render();
  }

  function draw() {
    const { item, price, comparison, decision } = result;
    const final = decision && decision.action !== "wait";
    const installment = decision?.action === "buy_cash" ? false : Boolean(result.installment);
    const selected = comparison.options.find(o => o.kind === (installment ? "installment" : "cash_now"));
    const historical = Boolean(checkId);
    const details = historical ? result : draftEntry?.displayDetails;
    const paymentMethod = result.payment_method ?? details?.paymentMethod;
    const regret = !historical ? regretTrace(details?.regret_lab) : null;
    const reflection = regret ? null : readySocratic(details?.socratic_context);
    socraticNow = reflection;
    impulseNow = impulseFrom(reflection, regret);
    const waitedOut = impulse.waitedOut(decision, comparison.today);
    const context = historical && !localMode() ? null : checkedFollowup(details?.context_followup, reflection);
    const followup = currentContextFollowup(context, comparison, selected, installment, historical);
    if (checkId) {
      const back = document.querySelector("[data-back-link]");
      if (back) back.href = decision?.action === "wait" ? "ditunda.html" : "riwayat.html";
    }
    page.removeAttribute("aria-busy");
    page.innerHTML = `
      <ol class="check-progress ledger-result-progress" aria-label="${reflectionText("Langkah cek belanja", "Purchase check steps")}">
        <li data-done><span aria-hidden="true">1</span><span>${reflectionText("Tulis", "Write")}</span></li>
        <li data-done><span aria-hidden="true">2</span><span>${reflectionText("Pastikan", "Confirm")}</span></li>
        <li aria-current="step"><span aria-hidden="true">3</span><span>${reflectionText("Hasil", "Result")}</span></li>
      </ol>
      ${budgetWarning(comparison, selected, installment)}
      <section class="card decision-hero stack ledger-receipt" aria-label="${reflectionText("Rincian rencana beli", "Purchase plan details")}">
        <p class="ledger-receipt-label">${reflectionText("Rencana beli", "Purchase plan")}</p>
        <div class="between result-heading"><h2 class="h-section" data-no-i18n>${escape(item)}</h2>
          <span class="amount">${money(price)}</span></div>
        ${settings.showIncomeDays && comparison.price_in_income_days ? `<div class="hstack"><span class="badge">${icon("schedule")} ${reflectionText(`Setara ${count(comparison.price_in_income_days, "hari", "day", "days")} pemasukan`,
          `Equivalent to ${count(comparison.price_in_income_days, "hari", "day", "days")} of income`)}</span></div>` : ""}
        ${leadSummary(selected, installment)}
        ${!checkId && draftEntry ? `<a class="btn secondary" href="cek.html?edit=1">${reflectionText("Ubah angka atau cara bayar", "Edit amounts or payment method")}</a>` : ""}
        ${mode === "browser_demo" ? `<p class="hint">${localMode()
          ? (result.calculation_mode === "browser_local"
            ? Antive.cloudLinked() ? reflectionText("Perhitungan memakai anggaranmu. Keputusan disimpan di akunmu.", "This result uses your budget. Your decision is saved in your account.")
            : reflectionText("Perhitungan dan keputusan memakai anggaran yang tersimpan di browser ini.", "This result uses the budget saved in this browser. Your decision stays here too.")
            : Antive.cloudLinked() ? reflectionText("Perhitungan berjalan di server Antive. Keputusan disimpan di akunmu; saldo dan tagihan contoh tidak berubah.",
              "Antive’s server calculates the result. Decisions are saved in your account; sample balances and bills do not change.")
            : reflectionText("Perhitungan berjalan di server Antive. Keputusan tersimpan di browser ini; saldo dan tagihan contoh tidak berubah.",
              "Antive’s server calculates the result. Decisions stay in this browser; sample balances and bills do not change."))
          : reflectionText("Demo ini hanya untuk perhitungan. Keputusan tidak disimpan.", "This demo is for calculations only. Decisions are not saved.")}</p>` : ""}
        ${decision ? `<p class="small" style="margin:0">${decision.action === "wait" && !waitedOut
          ? tr("Ditunda sampai ", "Paused until ") + day(decision.until) + " · " + Antive.whenLabel(comparison.today, decision.until)
          : decisions[decision.action] + " · " + day(decision.until || decision.on)}${decision.after_wait && final ? " · " + tr("setelah jeda", "after a pause") : ""}</p>` : ""}
        ${final ? `<a class="btn secondary" href="riwayat.html">${reflectionText("Lihat riwayat", "View history")}</a>` : ""}
      </section>
      ${reflection ? socraticCard(reflection) : ""}
      ${contextFollowupCard(followup, reflection, historical)}
      ${regretImpulseCard(regret)}
      ${regretTraceCard(regret)}
      ${final ? "" : waitedOut ? stillWantCard() : moodCard()}
      ${final ? "" : `<div class="${reflection || regret || !true ? "stack" : "panel-grid"}">
        <section aria-labelledby="options-title">
          <div class="section-head"><h2 id="options-title" class="h-section">${reflectionText("Dampak ke anggaran", "Impact on your budget")}</h2></div>
          <p class="small muted" style="margin:-.25rem 0 .75rem">${tr("Informasi pendukung. Muat di anggaran bukan alasan untuk membeli.", "Supporting information. Fitting the budget isn't a reason to buy.")}</p>
          <div class="stack">${comparison.options.map(option => optionCard(option, paymentMethod)).join("")}</div>
        </section>
        ${true && !reflection ? `<section class="card guidance-card" aria-labelledby="ask-title">
          <p class="eyebrow" id="ask-title">${reflectionText("Coba tanya dirimu", "Ask yourself")}</p>
          <div id="guidance-text" aria-live="polite" aria-busy="true"><p class="sr-only">${reflectionText("Memuat panduan…", "Loading guidance…")}</p>
            <div class="skeleton" style="height:18px;margin:.75rem 0 .5rem"></div><div class="skeleton" style="height:18px;width:85%;margin-bottom:.5rem"></div>
            <div class="skeleton" style="height:18px;width:60%;margin-bottom:1rem"></div><div class="skeleton" style="height:12px;width:55%"></div></div>
        </section>` : ""}
      </div>`}`;
    activateRegretTrace(regret);
    actions.hidden = Boolean(final) || waitedOut || !canSave();
    if (final) return;
    if (waitedOut) {
      document.getElementById("still-yes").onclick = () => { pendingReason = null; openBuy(); };
      document.getElementById("still-no").onclick = () => decide({ action: "skip" }, "riwayat.html");
      document.getElementById("still-wait").onclick = () => sheet("wait-sheet");
      for (const control of document.querySelectorAll(".still-card button")) control.disabled = !canSave();
    }

    const date = comparison.today;
    const income = comparison.options.find((option) => option.kind === "next_income");
    const payDay = Antive.dateAfter(date, income?.pay_on) && (localMode() || income.pay_on <= waitLimit(date))
      ? daysBetween(date, income.pay_on) : 0;
    const waits = [[1, reflectionText("1 hari", "1 day")], [3, reflectionText("3 hari", "3 days")]];
    if (payDay > 0) {
      const existing = waits.find((option) => option[0] === payDay);
      if (existing) existing[1] += reflectionText(" · saat pemasukan masuk", " · on payday");
      else waits.push([payDay, reflectionText("Saat pemasukan masuk", "On payday")]);
    }
    const preference = settings.defaultWait === "payday" ? payDay : Number(settings.defaultWait);
    const preferred = waits.some(([days]) => days === preference) ? preference : 3;
    if (localMode()) {
      const initial = decision?.action === "wait" && Antive.dateAfter(date, decision.until) ? decision.until : plusDays(date, preferred);
      waitForm.hidden = false;
      waitDate.min = plusDays(date, 1);
      waitDate.max = "9999-12-31";
      waitOptions.setAttribute("role", "group");
      waitOptions.setAttribute("aria-label", reflectionText("Lama penundaan", "How long to wait"));
      waitOptions.innerHTML = waits.map(([n, label]) => {
        const until = plusDays(date, n);
        return `<button type="button" class="choice" data-until="${until}" aria-pressed="false">${icon("hourglass_top")}<span>${escape(label)}<br><span class="small muted">${day(until)}</span></span></button>`;
      }).join("") + `<button type="button" class="choice" data-until="custom" aria-pressed="false">${icon("calendar_month")} ${reflectionText("Pilih tanggal sendiri", "Choose a date")}</button>`;
      const preset = waits.some(([n]) => plusDays(date,n) === initial);
      waitDate.value = preset ? "" : initial;
      chooseLocalWait(preset ? initial : "custom");
    } else {
      waitForm.hidden = true;
      waitDateGroup.hidden = true;
      waitDate.min = plusDays(date, 1);
      waitDate.max = waitLimit(date);
      waitDate.value = "";
      waitOptions.innerHTML = waits.map(([days, label]) =>
        `<button type="button" class="choice${days === preferred ? " preferred" : ""}" data-days="${days}">${icon("hourglass_top")}${escape(label)}${days === payDay ? ` · ${day(plusDays(date, days))}` : ""}</button>`).join("") +
        `<button type="button" class="choice" data-custom-wait>${icon("calendar_month")}${reflectionText("Pilih tanggal sendiri","Choose a date")}</button>`;
    }
    buyOptions.innerHTML = comparison.options.filter((option) => option.kind !== "next_income" && !notReady(option))
      .map((option) => `
        <button type="button" class="choice" data-buy="${option.kind === "installment" ? "buy_installment" : "buy_cash"}">
          ${icon(option.kind === "installment" ? "calendar_month" : "payments")}
          <span><strong>${optionLabel(option, paymentMethod)}</strong><br><span class="small">${rupiah(option.total)} · ${option.fits ? reflectionText("Muat di anggaran", "Fits your budget") : reflectionText("Belum muat di anggaran", "Does not fit your budget")}</span></span>
        </button>`).join("");
    document.getElementById("buy-anyway").disabled = !canRecordPurchase();
    const waitLabel = count(preferred, "hari", "day", "days");
    document.getElementById("wait-open").textContent = (decision?.action === "wait" ? tr("Ubah jeda", "Change pause") : tr("Tunda dulu", "Wait first")) + " · " + waitLabel;
    document.getElementById("skip").textContent = tr("Nggak jadi beli", "Don't buy it");
    document.getElementById("buy-anyway").textContent = tr("Tetap beli sekarang", "Buy now anyway");
    if (true && !reflection) drawGuidance(result.signals, ++revision);
  }

  async function drawGuidance(signals, requestedRevision) {
    const node = document.getElementById("guidance-text");
    if (!node) return;
    try {
      const guide = await api.guidance(signals);
      if (requestedRevision !== revision || !node.isConnected) return;
      const url = new URL(guide.source.url);
      if (url.protocol !== "https:") throw new Error("Sumber belum tersedia.");
      const english = englishUI && englishReference.get(guide.source.id);
      const title = english ? english[0] : guide.source.title;
      const locator = englishUI ? english?.[1] : guide.sources?.[0]?.locator;
      const text = englishUI
        ? englishReflections.get(guide.text?.replace(/\s+/g, " ").trim()) || "This reflection isn't available in English yet. The budget comparison still works."
        : guide.text;
      const scope = guide.source_scope && reflectionText(guide.source_scope,
        "Educational reading for this reflection, not a direct quotation or an assessment of your ability to pay.");
      node.setAttribute("aria-busy", "false");
      node.innerHTML = `<p class="question">${escape(text)}</p><p class="source">${icon("menu_book", "muted")}
        <span>${reflectionText("Sumber edukasi", "Educational reference")}: <a href="${escape(url.href)}" target="_blank" rel="noopener noreferrer" data-no-i18n>${escape(title)}</a></span></p>
        ${locator ? `<p class="small muted">${escape(locator)}</p>` : ""}
        ${scope ? `<p class="hint">${escape(scope)}</p>` : ""}
        <a class="journal-link" href="sumber.html#cari-panduan">${reflectionText("Cari rujukan tentang tren, anggaran, atau cicilan", "Find reading on trends, budgeting or instalments")}</a>`;
    } catch {
      if (requestedRevision !== revision || !node.isConnected) return;
      node.setAttribute("aria-busy", "false");
      node.textContent = reflectionText("Panduan belum tersedia. Perbandingan anggaran tetap bisa digunakan.",
        "Guidance isn't available yet. The budget comparison still works.");
    }
  }

  function showResultLoading() {
    // The message is the live region; a busy ancestor would suppress its announcement.
    page.removeAttribute("aria-busy");
    page.innerHTML = `<p class="result-loading" role="status" aria-atomic="true" data-no-i18n>
      <span class="result-loading-ledger" aria-hidden="true">
        <span></span><span></span><span></span>
      </span>
      <span>${reflectionText("Memproses…", "Processing…")}</span>
    </p>`;
  }

  async function load() {
    if (loadingResult) return;
    actions.hidden = true;
    if (!state.profile) return;
    const selectedProfile = new URLSearchParams(location.search).get("profile");
    if ((checkId && selectedProfile !== state.profile) || (!checkId && !draftEntry)) {
      page.innerHTML = `<div class="card stack"><h2 class="h-section">${reflectionText("Mulai dari Cek Belanja", "Start with a purchase check")}</h2>
        <p>${reflectionText("Konfirmasi barang dan harga untuk melihat dampaknya pada anggaran profil ini.", "Confirm an item and its price to see how it affects this budget.")}</p>
        <a class="btn primary" href="cek.html">${reflectionText("Cek belanja", "Check a purchase")}</a></div>`;
      return;
    }
    loadingResult = true;
    showResultLoading();
    try {
      [result, mode] = await Promise.all([
        checkId ? api.check(checkId) : api.evaluate(draftEntry.purchase),
        Antive.profileMode().catch(() => null)
      ]);
      if (localMode()) {
        document.querySelector("#buy-sheet p").textContent = Antive.cloudLinked() ? reflectionText("Keputusan disimpan di akunmu, tanpa mengubah saldo atau membuat tagihan.",
          "The decision is saved in your account. It does not change your balance or create a bill.")
          : reflectionText("Keputusan disimpan di browser ini, tanpa mengubah saldo atau membuat tagihan.",
          "The decision stays in this browser. It does not change your balance or create a bill.");
        document.querySelector("#wait-sheet p").textContent = reflectionText("Pilih tanggal untuk meninjau ulang. Tanggal ini mengikuti simulasi, bukan kalender perangkatmu.",
          "Choose a date to review this plan. It follows the simulation calendar, not your device.");
      }
      loadMood();
      draw();
    } catch (error) {
      showError(page, { status: error.status, message: localizedError(error) }, load);
    } finally {
      loadingResult = false;
    }
  }

  function setSaving(value) {
    saving = value;
    const controls = [...document.querySelectorAll(".action-bar button, .sheet button")];
    for (const control of controls) control.disabled = value;
    if (!value && result) document.getElementById("buy-anyway").disabled = !canRecordPurchase();
  }

  function undoMessage(decision) {
    if (decision.action === "wait") {
      const days = decision.days ?? daysBetween(result.comparison.today, decision.until);
      return reflectionText(`Ditunda ${count(days, "hari", "day", "days")}`,
        `Paused for ${count(days, "hari", "day", "days")}`);
    }
    if (decision.action === "skip") return reflectionText(`${money(result.price)} tidak jadi keluar`, `${money(result.price)} not spent`);
    return reflectionText("Dicatat sebagai dibeli", "Marked as bought");
  }

  /* Decisions are held for a few seconds so a mis-tap can be undone, then saved. */
  async function decide(decision, next) {
    if (saving || !result || !canSave()) return;
    const thought = currentReflection();
    if (thought) decision = { ...decision, reflection: thought };
    closeSheet();
    setSaving(true);
    try {
      if (!checkId) {
        const saved = await api.saveCheck(draftEntry.purchase, draftEntry.requestId, draftSocratic(), draftFollowup());
        checkId = saved.id;
        history.replaceState(null, "", resultLink(checkId));
      }
    } catch (error) {
      setSaving(false);
      toast(localizedError(error));
      return;
    }
    if (localMode()) {
      pending = {decision,next}; await commit(); return;
    }
    const timer = setTimeout(() => commit(), UNDO_MS);
    pending = { decision, next, timer };
    toast(undoMessage(decision), { label: reflectionText("Urungkan", "Undo"), duration: UNDO_MS, run: () => {
      clearTimeout(timer);
      pending = null;
      setSaving(false);
      toast(reflectionText("Keputusan dibatalkan.", "Decision undone."));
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
          ? decision.until ?? plusDays(result.comparison.today, decision.days) : null;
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
      toast(localizedError(error));
    }
  }


  // Leaving during the undo window still saves the decision.
  window.addEventListener("pagehide", () => {
    if (mode !== "writable" || !pending || !checkId) return;
    clearTimeout(pending.timer);
    // The preview always uses the configured transport, even on page exit.
    fetch("/profiles/" + encodeURIComponent(state.profile) + "/checks/" + encodeURIComponent(checkId) + "/decision", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(pending.decision), keepalive: true,
    });
    pending = null;
  });

  function chooseLocalWait(choice) {
    localWaitChoice = choice;
    waitDateGroup.hidden = choice !== "custom";
    for (const button of waitOptions.querySelectorAll("[data-until]")) {
      button.setAttribute("aria-pressed", String(button.dataset.until === choice));
    }
    renderWaitDate();
  }

  function renderWaitDate(showError = false) {
    if (!result) return null;
    const today = result.comparison.today;
    const until = !localMode() || localWaitChoice === "custom" ? waitDate.value : localWaitChoice;
    const valid = Antive.dateAfter(today, until) && (localMode() || until <= waitLimit(today));
    waitDate.setAttribute("aria-invalid", String(showError && !valid));
    waitStatus.textContent = valid
      ? reflectionText("Ditunda sampai ", "Waiting until ") + day(until) + "."
      : !localMode() ? reflectionText("Pilih tanggal setelah hari ini dan dalam lima tahun.", "Choose a date after today and within five years.")
        : showError ? reflectionText("Pilih tanggal setelah ", "Choose a date after ") + day(today) + "."
          : reflectionText("Pilih tanggal setelah hari simulasi.", "Choose a date after the simulation date.");
    return valid ? until : null;
  }

  waitDate.addEventListener("input", () => renderWaitDate());
  waitForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (saving || !canSave() || !result || waitingReminder) return;
    const until = renderWaitDate(true);
    if (!until) { waitDate.focus(); return; }
    if (!localMode()) { beginWritableWait(daysBetween(result.comparison.today, until)); return; }
    setSaving(true);
    waitDate.disabled = true;
    try {
      const saved = await api.saveLocalWait(checkId || draftEntry.requestId, result, until,
        checkId ? null : draftSocratic(), checkId ? null : draftFollowup(), currentReflection());
      checkId = saved.id;
      result = saved;
      history.replaceState(null, "", resultLink(checkId));
      waitingReminder = {id:saved.id, until};
      document.getElementById("wait-reminder-date").textContent = reflectionText("Rencana disimpan sampai ", "Plan saved until ") + day(until) + ".";
      document.getElementById("notify-title").textContent = reflectionText("Tandai jadwal ini di Beranda?", "Show this date on Home?");
      document.getElementById("notify-yes").textContent = reflectionText("Ya, tandai di Beranda", "Yes, show it on Home");
      document.getElementById("wait-reminder-detail").textContent = reflectionText("Ini hanya penanda di Beranda pada tanggal simulasi, bukan notifikasi perangkat.",
        "This is a reminder on Home for the simulation date, not a device notification.");
      setSaving(false);
      sheet("notify-sheet");
    } catch (error) {
      setSaving(false);
      waitStatus.textContent = localizedError(error);
      waitDate.focus();
    } finally { waitDate.disabled = false; }
  });

  function returnAfterWait() {
    if (!waitingReminder) return;
    const info = waitingReminder;
    waitingReminder = null;
    Antive.showWaitReturn(info.id);
    location.href = "beranda.html";
  }

  // Escape or a scrim dismissal keeps the saved plan but does not enable a reminder.
  notifySheet.addEventListener("antive:sheetclosed", returnAfterWait);

  // Writable native installations keep their existing notification and undo flow.
  let waitUntil = null;
  function beginWritableWait(days) {
    if (mode !== "writable" || !Number.isInteger(days) || days < 1 || days > 1830) return;
    const today = result.comparison.today;
    waitUntil = plusDays(today, days);
    if (waitUntil > waitLimit(today)) return;
    if (!settings.notifyAsked) sheet("notify-sheet");
    else decide({action:"wait", until:waitUntil}, "ditunda.html");
  }
  document.getElementById("notify-yes").onclick = async () => {
    if (localMode()) {
      if (!waitingReminder || reminderBusy) return;
      reminderBusy = true;
      const current = waitingReminder;
      try {
        await api.setLocalWaitReminder(current.id, current.until);
        returnAfterWait();
      } catch {
        document.getElementById("wait-reminder-detail").textContent = reflectionText("Rencana tersimpan, tapi pengingat tidak tersimpan. Coba lagi atau pilih Nanti saja.",
          "Your plan was saved, but the reminder wasn't. Try again or select Not now.");
      } finally { reminderBusy = false; }
      return;
    }
    if (mode !== "writable" || waitUntil === null) return;
    const permission = await Antive.askNotifications();
    Object.assign(settings, { notifyAsked: true, notifyPaused: permission === "granted" }); saveSettings();
    if (permission !== "granted") toast(reflectionText("Pengingat tetap muncul di Beranda saat waktunya habis.", "The reminder will still appear on Home when it’s time to review the plan."));
    decide({action:"wait", until:waitUntil}, "ditunda.html");
  };
  document.getElementById("notify-no").onclick = () => {
    if (localMode()) { returnAfterWait(); return; }
    if (mode !== "writable" || waitUntil === null) return;
    Object.assign(settings, { notifyAsked: true, notifyPaused: false }); saveSettings();
    decide({action:"wait", until:waitUntil}, "ditunda.html");
  };

  waitOptions.addEventListener("click", (event) => {
    const localChoice = event.target.closest("[data-until]");
    if (localMode() && localChoice) {
      chooseLocalWait(localChoice.dataset.until);
      if (localWaitChoice === "custom") waitDate.focus();
      return;
    }
    if (mode !== "writable") return;
    if (event.target.closest("[data-custom-wait]")) {
      waitForm.hidden = false;
      waitDateGroup.hidden = false;
      renderWaitDate();
      waitDate.focus();
      return;
    }
    const choice = event.target.closest("[data-days]");
    if (choice) beginWritableWait(Number(choice.dataset.days));
  });
  buyOptions.addEventListener("click", (event) => {
    const choice = event.target.closest("[data-buy]");
    if (choice) decide({ action: choice.dataset.buy, ...(pendingReason ? { reason: pendingReason } : {}) }, "riwayat.html");
  });
  document.getElementById("skip").onclick = () => decide({ action: "skip" }, "riwayat.html");
  /* ---------- Buy anyway: only with a real-need reason ---------- */
  const REASONS = [
    ["broken", tr("Mengganti barang yang rusak atau hilang", "Replacing something broken or lost")],
    ["promo_ending", tr("Promonya sebentar lagi habis", "The promo ends soon")],
    ["needed_soon", tr("Dibutuhkan untuk kuliah atau kerja dalam waktu dekat", "Needed for school or work soon")],
    ["just_want", tr("Lagi pengen aja", "I just want it")],
    ["planned", tr("Sudah direncanakan dan ditabung sebelum lihat penawaran ini", "Planned and saved for before seeing this offer")],
    ["others_have", tr("Teman atau influencer punya", "Friends or influencers have it")],
    ["health", tr("Untuk kesehatan atau keselamatan", "For health or safety")],
    ["mood", tr("Biar mood membaik", "To feel better")],
  ];
  const reasonOptions = document.getElementById("reason-options");
  const reasonNote = document.getElementById("reason-note");
  const reasonNoteGroup = document.getElementById("reason-note-group");
  const reasonStatus = document.getElementById("reason-status");
  const reasonNext = document.getElementById("reason-next");
  let reasonCode = null;
  if (englishUI) {
    document.getElementById("reason-title").textContent = "Why do you need to buy it now?";
    document.getElementById("reason-lede").textContent = "Antive pauses every want first. Buying now is only for real needs.";
    document.querySelector('label[for="reason-note"]').textContent = "Briefly describe the need";
    reasonNote.placeholder = "Example: my old phone broke and I need one for work";
    reasonNext.textContent = "Continue to payment";
    document.getElementById("reason-wait").textContent = "Just wait";
  }
  reasonOptions.setAttribute("role", "radiogroup");
  reasonOptions.setAttribute("aria-label", tr("Alasan membeli sekarang", "Reason to buy now"));
  reasonOptions.innerHTML = REASONS.map(([code, label]) =>
    `<button type="button" class="choice" role="radio" aria-checked="false" data-reason="${code}">${escape(label)}</button>`).join("");

  function checkReason() {
    const reason = reasonCode ? { code: reasonCode, note: reasonNote.value } : null;
    const problem = impulse.reasonError(reason, currentReflection());
    const impulsive = impulse.impulsive.includes(reasonCode);
    const shortNote = reasonCode && !impulsive && reasonNote.value.trim().length < 15;
    reasonNoteGroup.hidden = !reasonCode || impulsive;
    reasonStatus.classList.toggle("warn", Boolean(problem && reasonCode && !shortNote));
    reasonStatus.textContent = !reasonCode ? ""
      : !problem ? tr("Alasan diterima. Pilih cara bayar berikutnya.", "Reason accepted. Choose how to pay next.")
        : shortNote ? tr("Tulis minimal satu kalimat tentang kebutuhannya.", "Write at least one sentence about the need.") : problem;
    reasonNext.disabled = Boolean(problem);
    return problem ? null : reason;
  }
  reasonOptions.addEventListener("click", (event) => {
    const button = event.target.closest("[data-reason]");
    if (!button) return;
    reasonCode = button.dataset.reason;
    for (const option of reasonOptions.querySelectorAll("[data-reason]")) option.setAttribute("aria-checked", String(option === button));
    checkReason();
    if (!reasonNoteGroup.hidden) reasonNote.focus();
  });
  reasonNote.addEventListener("input", checkReason);
  document.getElementById("reason-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const reason = checkReason();
    if (!reason) return;
    pendingReason = { code: reason.code, note: reason.note.trim() };
    openBuy();
  });
  document.getElementById("reason-wait").onclick = () => sheet("wait-sheet");
  function openBuy() {
    if (!canRecordPurchase()) { toast(tr("Lengkapi harga atau rincian cicilan dulu.", "Complete the price or instalment details first.")); return; }
    sheet("buy-sheet");
  }
  document.getElementById("buy-anyway").onclick = () => {
    if (!mood) {
      toast(tr("Pilih perasaanmu dulu, ya.", "Pick how you're feeling first."));
      document.getElementById("mood-card")?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    reasonCode = null; pendingReason = null; reasonNote.value = "";
    for (const option of reasonOptions.querySelectorAll("[data-reason]")) option.setAttribute("aria-checked", "false");
    checkReason();
    sheet("reason-sheet");
  };

  window.addEventListener("pageshow", (event) => { if (event.persisted) load(); });
  load();
})();
