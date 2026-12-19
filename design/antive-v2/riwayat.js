(() => {
  const { api, state, day, rupiah, escape, resultLink, loading, showError, toast, closeSheet } = Antive;
  const page = document.getElementById("page");
  const form = document.getElementById("expense-form");
  const submit = form.querySelector('[type="submit"]');
  const entry = document.querySelector('[data-sheet="expense-sheet"]');
  const formError = document.getElementById("expense-error");
  let expenseRequest = null;
  let saving = false;
  const labels = {
    buy_cash: "Dibeli tunai", buy_installment: "Dibeli dengan cicilan", wait: "Ditunda", skip: "Batal",
  };

  async function render() {
    if (!state.profile) return;
    entry.disabled = true;
    loading(page);
    try {
      const [profile, checks, expenses] = await Promise.all([api.profile(), api.checks(), api.expenses()]);
      page.removeAttribute("aria-busy");
      page.innerHTML = `
        <section class="card decision-hero stack">
          <h2 class="h-section">Belanja yang batal</h2>
          <strong class="h-display amount">${rupiah(profile.summary.money_kept)}</strong>
          <p class="small" style="margin:0">Dari ${profile.summary.skipped} rencana yang dibatalkan.</p>
        </section>
        <div class="panel-grid">
          <section aria-labelledby="history-title" class="stack">
            <h2 class="h-section" id="history-title">Keputusan belanja</h2>
            ${checks.length ? `<ul class="list card flush">${checks.map((check) => `
              <li><a class="row" href="${escape(resultLink(check.id))}">
                <span class="grow"><strong class="title">${escape(check.item)}</strong>
                  <span class="sub">${day(check.decision?.on || check.created_on)}</span></span>
                <span class="row-values"><strong class="amount">${check.price === null ? "Belum ada harga" : rupiah(check.price)}</strong>
                  <span class="small muted">${labels[check.decision?.action] || "Belum diputuskan"}</span></span>
              </a></li>`).join("")}</ul>` : '<p class="well small">Belum ada keputusan belanja.</p>'}
          </section>
          <section aria-labelledby="expense-title" class="stack">
            <h2 class="h-section" id="expense-title">Pengeluaran tercatat</h2>
            ${expenses.length ? `<ul class="list card flush">${expenses.map((expense) => `
              <li class="row"><span class="grow"><strong class="title">${escape(expense.item)}</strong>
                <span class="sub">${day(expense.on)} · ${expense.bucket === "flexible" ? "Fleksibel" : "Kebutuhan"}</span></span>
                <strong class="amount">${rupiah(expense.amount)}</strong></li>`).join("")}</ul>`
              : '<p class="well small">Belum ada pengeluaran.</p>'}
          </section>
        </div>`;
      entry.disabled = false;
    } catch (error) { showError(page, error, render); }
  }

  form.addEventListener("input", () => { if (!saving) expenseRequest = null; });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (saving) return;
    const item = document.getElementById("e-item").value.trim();
    const amount = Number(document.getElementById("e-amount").value.replace(/\D/g, ""));
    const bucket = form.querySelector('input[name="bucket"]:checked').value;
    formError.hidden = true;
    if (!item || !Number.isSafeInteger(amount) || amount <= 0 || amount > 1e12) {
      formError.hidden = false;
      formError.textContent = "Isi nama barang dan nominal yang benar.";
      return;
    }
    saving = true;
    submit.disabled = true;
    expenseRequest ??= crypto.randomUUID();
    try {
      await api.logExpense({ item, amount, bucket, request_id: expenseRequest });
      expenseRequest = null;
      form.reset();
      closeSheet();
      await render();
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
