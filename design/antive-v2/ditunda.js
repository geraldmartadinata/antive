(() => {
  const { api, state, day, rupiah, escape, icon, whenLabel, resultLink, loading, showError } = Antive;
  const page = document.getElementById("page");

  async function render() {
    if (!state.profile) return;
    loading(page);
    try {
      const [profile, checks] = await Promise.all([api.profile(), api.checks()]);
      const waiting = checks.filter((check) => check.decision?.action === "wait");
      page.removeAttribute("aria-busy");
      const ready = waiting.filter((check) => check.decision.until <= profile.budget.today);
      const later = waiting.filter((check) => check.decision.until > profile.budget.today);
      const card = (check, isReady) => `<li class="card stack ${isReady ? "ready-card" : ""}" style="padding:1rem 1.125rem;gap:.75rem">
            <div class="between" style="align-items:flex-start"><h2 class="h-section" style="font-family:var(--font);font-weight:600;font-size:16px">${escape(check.item)}</h2>
              <span class="amount">${check.price === null ? "Harga belum diisi" : rupiah(check.price)}</span></div>
            <div class="between">
              ${isReady ? `<span class="badge amber">${icon("notifications_active")} Waktunya memutuskan</span>`
                        : `<span class="badge">${icon("hourglass_top")} ${day(check.decision.until)} · ${whenLabel(profile.budget.today, check.decision.until)}</span>`}
              <a class="btn ${isReady ? "primary" : "secondary"}" style="min-height:40px" href="${escape(resultLink(check.id))}">Cek ulang</a>
            </div>
          </li>`;
      const local = Antive.runtime?.().capabilities?.local_journal === true;
      const en = Antive.locale === "en-US";
      page.innerHTML = waiting.length ? `
        <p class="muted" style="margin:0">${local ? (en ? "Open a paused plan to review its saved result and decision." : "Buka rencana yang ditunda untuk meninjau hasil cek dan keputusannya.") : "Rencana beli yang sedang kamu beri jeda. Cek ulang menghitung dengan anggaran terbaru."}</p>
        ${ready.length ? `<section><div class="section-head"><h2 class="h-section">Siap diputuskan</h2></div>
          <ul class="list stack cards-grid">${ready.map((check) => card(check, true)).join("")}</ul></section>` : ""}
        ${later.length ? `<section><div class="section-head"><h2 class="h-section">Masih menunggu</h2></div>
          <ul class="list stack cards-grid">${later.map((check) => card(check, false)).join("")}</ul></section>` : ""}`
        : `<div class="empty">${icon("hourglass_empty")}<p style="font-weight:600;color:var(--text);margin:.5rem 0 .25rem">Belum ada yang ditunda</p>
          <p style="margin:0 0 1rem">Saat cek belanja, pilih "Tunda dulu" untuk memberi jeda.</p><a class="btn secondary" href="cek.html">Cek sebelum beli</a></div>`;
    } catch (error) { showError(page, error, render); }
  }

  window.addEventListener("pageshow", (event) => { if (event.persisted) render(); });
  render();
})();
