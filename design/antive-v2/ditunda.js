(() => {
  const { api, state, day, rupiah, escape, icon, whenLabel, resultLink, loading, showError } = Antive;
  const page = document.getElementById("page");

  async function render() {
    if (!state.profile) return;
    loading(page);
    try {
      const [profile, checks, cloud] = await Promise.all([api.profile(), api.checks(),
        window.AntiveCloud?.config().catch(() => null)]);
      const shared = Antive.cloudLinked() || Boolean(cloud?.enabled);
      const waiting = checks.filter((check) => check.decision?.action === "wait");
      page.removeAttribute("aria-busy");
      const ready = waiting.filter((check) => check.decision.until <= profile.budget.today);
      const later = waiting.filter((check) => check.decision.until > profile.budget.today);
      const en0 = Antive.locale === "en-US", tt = (id, english) => en0 ? english : id;
      const signs = (check) => {
        const band = check.decision?.reflection?.band;
        if (!band) return "";
        const level = band === "pause" ? tt("tinggi", "high") : band === "reflect" ? tt("sedang", "moderate") : tt("rendah", "low");
        return `<span class="small muted">${tt(`Sinyal impulsif saat ditunda: ${level}`, `Impulse signal when paused: ${level}`)}</span>`;
      };
      const card = (check, isReady) => `<li class="card stack ${isReady ? "ready-card" : ""}" style="padding:1rem 1.125rem;gap:.75rem">
            <div class="between" style="align-items:flex-start"><h2 class="h-section" style="font-family:var(--font);font-weight:600;font-size:16px">${escape(check.item)}</h2>
              <span class="amount">${check.price === null ? "Harga belum diisi" : rupiah(check.price)}</span></div>
            <div class="between">
              ${isReady ? `<span class="badge amber">${icon("notifications_active")} ${tt("Masih mau?", "Still want it?")}</span>`
                        : `<span class="badge">${icon("hourglass_top")} ${day(check.decision.until)} · ${whenLabel(profile.budget.today, check.decision.until)}</span>`}
              <a class="btn ${isReady ? "primary" : "secondary"}" style="min-height:40px" href="${escape(resultLink(check.id))}">${isReady ? tt("Putuskan", "Decide") : tt("Lihat", "View")}</a>
            </div>
            ${signs(check)}
            ${shared ? `<button class="btn ghost" type="button" style="min-height:40px;align-self:flex-start;padding-inline:0" data-share="${escape(check.id)}">${icon("group_add")} ${tt("Nabung bareng", "Save together")}</button>` : ""}
          </li>`;
      const local = Antive.runtime?.().capabilities?.local_journal === true;
      const en = Antive.locale === "en-US";
      const together = shared ? `<a class="card row" href="bareng.html" style="border-top:1px solid var(--hairline)"><span class="leading">${icon("group")}</span>
        <span class="grow"><span class="title" style="display:block">${tt("Keinginan Bareng", "Shared wishes")}</span><span class="sub">${tt("Nabung untuk satu keinginan bersama teman atau keluarga", "Save for one want with friends or family")}</span></span>${icon("chevron_right", "muted")}</a>` : "";
      page.innerHTML = (waiting.length ? `
        <p class="muted" style="margin:0">${local ? (en ? "Open a paused plan to review its saved result and decision." : "Buka rencana yang ditunda untuk meninjau hasil cek dan keputusannya.") : "Rencana beli yang sedang kamu beri jeda. Cek ulang menghitung dengan anggaran terbaru."}</p>
        ${ready.length ? `<section><div class="section-head"><h2 class="h-section">${tt("Jeda selesai", "Pause over")}</h2></div>
          <ul class="list stack cards-grid">${ready.map((check) => card(check, true)).join("")}</ul></section>` : ""}
        ${later.length ? `<section><div class="section-head"><h2 class="h-section">Masih menunggu</h2></div>
          <ul class="list stack cards-grid">${later.map((check) => card(check, false)).join("")}</ul></section>` : ""}`
        : `<div class="empty">${icon("hourglass_empty")}<p style="font-weight:600;color:var(--text);margin:.5rem 0 .25rem">Belum ada yang ditunda</p>
          <p style="margin:0 0 1rem">${tt("Setiap keinginan yang kamu catat diberi jeda dulu. Daftarnya muncul di sini.", "Every want you log gets a pause first. They show up here.")}</p><a class="btn secondary" href="cek.html">${tt("Catat keinginan", "Log a want")}</a></div>`) + together;
      page.querySelectorAll("[data-share]").forEach((button) => { button.onclick = () => {
        const { item, price } = waiting.find((check) => check.id === button.dataset.share);
        sessionStorage.setItem("antive-v2-share", JSON.stringify({ item, price }));
        location.href = "bareng.html#baru";
      }; });
    } catch (error) { showError(page, error, render); }
  }

  window.addEventListener("pageshow", (event) => { if (event.persisted) render(); });
  render();
})();
