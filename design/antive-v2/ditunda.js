(() => {
  const { api, state, day, rupiah, escape, resultLink, loading, showError } = Antive;
  const page = document.getElementById("page");

  async function render() {
    if (!state.profile) return;
    loading(page);
    try {
      const [profile, checks] = await Promise.all([api.profile(), api.checks()]);
      const waiting = checks.filter((check) => check.decision?.action === "wait");
      page.removeAttribute("aria-busy");
      page.innerHTML = waiting.length ? `<section class="stack" aria-label="Rencana yang ditunda">
        ${waiting.map((check) => {
          const ready = check.decision.until <= profile.budget.today;
          return `<article class="card stack">
            <div class="between"><h2 class="h-section">${escape(check.item)}</h2>
              <span class="amount">${check.price === null ? "Harga belum diisi" : rupiah(check.price)}</span></div>
            <p class="hint">${ready ? "Jeda selesai pada " : "Ditunda sampai "}${day(check.decision.until)}</p>
            <a class="btn secondary" href="${escape(resultLink(check.id))}">Cek ulang dengan anggaran terbaru</a>
          </article>`;
        }).join("")}</section>`
        : '<section class="card stack"><h2 class="h-section">Belum ada yang ditunda</h2><p class="hint">Pilih Tunda dulu setelah mengecek rencana belanja.</p><a class="btn secondary" href="cek.html">Cek belanja</a></section>';
    } catch (error) { showError(page, error, render); }
  }

  window.addEventListener("pageshow", (event) => { if (event.persisted) render(); });
  render();
})();
