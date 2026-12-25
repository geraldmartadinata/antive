(() => {
  const { api, state, day, rupiah, escape, icon, resultLink, loading, showError, toast, closeSheet } = Antive;
  const page = document.getElementById("page");
  const form = document.getElementById("expense-form");
  const submit = form.querySelector('[type="submit"]');
  const formError = document.getElementById("expense-error");
  let expenseRequest = null;
  let saving = false;
  const labels = {
    buy_cash: "Dibeli tunai", buy_installment: "Dibeli dengan cicilan", wait: "Ditunda", skip: "Dilepas",
  };

  const filters = [["all", "Semua"], ["skip", "Dilepas"], ["buy", "Dibeli"], ["wait", "Ditunda"], ["open", "Belum diputuskan"]];
  let filter = "all";
  let data = null;
  const kind = (check) => {
    const action = check.decision?.action;
    if (!action) return "open";
    return action.startsWith("buy") ? "buy" : action;
  };
  const tone = { skip: "sage", buy: "", wait: "amber", open: "" };

  function draw() {
    const { profile, checks, expenses, mode, canLogExpense } = data;
    const shown = filter === "all" ? checks : checks.filter((check) => kind(check) === filter);
    const english = Antive.locale === "en-US";
    const local = mode === "browser_demo";
    const expenseAction = canLogExpense
      ? '<button type="button" class="btn secondary" data-sheet="expense-sheet">Catat pengeluaran</button>'
      : `<span class="hint">${english ? "Sample data only" : "Data contoh saja"}</span>`;
    page.removeAttribute("aria-busy");
    page.innerHTML = `
      <section class="card decision-hero ink stack">
        <span class="stamp round" style="right:18px;bottom:20px;color:#f7c9b6;border-color:#f7c9b6;box-shadow:inset 0 0 0 3px var(--primary),inset 0 0 0 4px #f7c9b6" aria-hidden="true">TER<br>TAHAN</span>
        <p class="eyebrow" style="margin:0">Tidak jadi dibelanjakan</p>
        <strong class="h-display amount">${rupiah(profile.summary.money_kept)}</strong>
        <p class="muted" style="margin:0;padding-right:4.5rem">${english
          ? `From ${profile.summary.skipped} ${profile.summary.skipped === 1 ? "want" : "wants"} you let go${profile.summary.let_go ? `, ${profile.summary.let_go} of them after a pause` : ""}.`
          : `Dari ${profile.summary.skipped} keinginan yang kamu lepas${profile.summary.let_go ? `, ${profile.summary.let_go} di antaranya setelah dijeda` : ""}.`}</p>
        <p class="small" style="margin:0;padding-right:4.5rem;opacity:.85">${english
          ? `${checks.length} logged · ${checks.filter(c => c.decision?.action === "wait").length} paused · ${profile.summary.bought} bought${profile.summary.bought_after_wait ? ` (${profile.summary.bought_after_wait} after a pause)` : ""}`
          : `${checks.length} dicatat · ${checks.filter(c => c.decision?.action === "wait").length} dijeda · ${profile.summary.bought} dibeli${profile.summary.bought_after_wait ? ` (${profile.summary.bought_after_wait} setelah dijeda)` : ""}`}</p>
      </section>
      <div class="panel-grid history-sections">
        <section aria-labelledby="history-title" class="stack history-filter-panel">
          <div class="history-heading"><h2 class="h-section" id="history-title">Keputusan belanja</h2></div>
          <div class="history-filter-controls">
            <div class="chips" role="group" aria-label="Saring keputusan">
              ${filters.map(([key, label]) => {
                const count = key === "all" ? checks.length : checks.filter((check) => kind(check) === key).length;
                const undecided = english ? "Undecided" : "Belum pilih";
                const accessible = key === "open" ? ` aria-label="${undecided}, ${count} ${english ? (count === 1 ? "plan" : "plans") : "rencana"}"` : "";
                return `<button class="chip" type="button" data-filter="${key}" aria-pressed="${filter === key}"${accessible}>
                  <span>${key === "open" ? undecided : label}</span> <span class="mono history-filter-count">${count}</span>
                </button>`;
              }).join("")}
            </div>
          </div>
          ${shown.length ? `<ul class="list card flush">${shown.map((check) => `
            <li><a class="row" href="${escape(resultLink(check.id))}">
              <span class="grow"><strong class="title">${escape(check.item)}</strong>
                <span class="sub">${day(check.decision?.on || check.created_on)}</span>
                ${check.decision?.action === "wait" ? `<span class="sub">Jeda sampai ${day(check.decision.until)}</span>` : ""}</span>
              <span class="row-values"><strong class="amount">${check.price === null ? "Belum ada harga" : rupiah(check.price)}</strong>
                <span class="badge ${tone[kind(check)]}">${labels[check.decision?.action] || "Belum diputuskan"}${check.decision?.after_wait && check.decision.action !== "wait" ? " · " + (english ? "after a pause" : "setelah jeda") : ""}</span></span>
            </a></li>`).join("")}</ul>`
            : `<div class="empty" style="padding:1.5rem 1rem"><p style="margin:0 0 .75rem">${checks.length ? "Tidak ada keputusan dengan status ini." : "Belum ada keputusan belanja."}</p>
              ${checks.length ? '<button class="btn secondary" type="button" data-filter="all">Tampilkan semua</button>' : ""}</div>`}
        </section>
        <section aria-labelledby="expense-title" class="stack history-expense-panel">
          <div class="history-heading"><h2 class="h-section" id="expense-title">Pengeluaran tercatat</h2></div>
          <div class="section-head history-actions">${expenseAction}</div>
          ${expenses.length ? `<ul class="list card flush">${expenses.map((expense) => `
            <li class="row"><span class="leading">${icon("receipt")}</span><span class="grow"><strong class="title">${escape(expense.item)}</strong>
              <span class="sub">${day(expense.on)} · ${expense.bucket === "flexible" ? "Keinginan" : "Kebutuhan pokok"}${local && !expense.local ? " · Contoh" : ""}</span></span>
              <strong class="amount">${rupiah(expense.amount)}</strong></li>`).join("")}</ul>`
            : '<p class="well small">Belum ada pengeluaran.</p>'}
        </section>
      </div>`;
  }

  async function render() {
    if (!state.profile) return;
    loading(page);
    try {
      const [profile, checks, expenses, mode] = await Promise.all([api.profile(), api.checks(), api.expenses(), Antive.profileMode()]);
      const localJournal = mode === "browser_demo" && Antive.runtime().capabilities?.local_journal === true;
      data = { profile, checks, expenses, mode, canLogExpense: mode === "writable" || localJournal };
      draw();
      document.getElementById("expense-policy").textContent = localJournal
        ? (Antive.locale === "en-US" ? `Saved in ${Antive.cloudLinked() ? "your account" : "this browser"}. The sample budget stays the same.`
          : `Catatan disimpan di ${Antive.cloudLinked() ? "akunmu" : "browser ini"}. Anggaran contoh tidak berubah.`)
        : (Antive.locale === "en-US" ? "Wants reduce the spending limit. Essentials only reduce the balance."
          : "Keinginan mengurangi batas belanja. Kebutuhan pokok hanya mengurangi saldo.");
    } catch (error) { showError(page, error, render); }
  }

  page.addEventListener("click", (event) => {
    const chip = event.target.closest("[data-filter]");
    if (!chip || !data) return;
    filter = chip.dataset.filter;
    draw();
    page.querySelector(`[data-filter="${filter}"]`)?.focus();
  });

  form.addEventListener("input", () => { if (!saving) expenseRequest = null; });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (saving || !data?.canLogExpense) return;
    const item = document.getElementById("e-item").value.trim();
    const raw = document.getElementById("e-amount").value.trim();
    const amount = /^(?:[1-9]\d*|[1-9]\d{0,2}(?:\.\d{3})+)$/.test(raw) ? Number(raw.replaceAll(".", "")) : NaN;
    const bucket = form.querySelector('input[name="bucket"]:checked').value;
    formError.hidden = true;
    if (!item || item.length > 100 || !Number.isSafeInteger(amount) || amount <= 0 || amount > 1e12) {
      formError.hidden = false;
      formError.textContent = "Isi nama pengeluaran dan rupiah utuh, misalnya 35.000.";
      return;
    }
    saving = true;
    submit.disabled = true;
    try {
      expenseRequest ??= crypto.randomUUID();
      await api.logExpense({ item, amount, bucket, request_id: expenseRequest });
      expenseRequest = null;
      form.reset();
      closeSheet();
      await render();
      page.querySelector('[data-sheet="expense-sheet"]')?.focus({preventScroll:true});
      toast("Pengeluaran tercatat.");
    } catch (error) {
      formError.hidden = false;
      formError.textContent = error.message;
    } finally {
      saving = false;
      submit.disabled = false;
    }
  });

  window.addEventListener("pageshow", (event) => { if (event.persisted) render(); });
  render();
})();
