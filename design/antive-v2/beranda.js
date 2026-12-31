(() => {
  const { api, rupiah, day, daysBetween, whenLabel, escape, icon, resultLink, loading, showError } = Antive;
  const page = document.getElementById("page");
  const en = Antive.locale === "en-US";
  const t = (id, english) => en ? english : id;
  let waitReturnId = Antive.popWaitReturn?.();

  function announcePause(saved) {
    const live = document.getElementById("home-wait-status");
    const notice = document.createElement("section");
    notice.className = "pause-confirmation";
    notice.setAttribute("data-no-i18n", "");
    notice.setAttribute("aria-labelledby", "home-pause-title");
    notice.innerHTML = `
      <div class="pause-confirmation-copy">
        <h2 id="home-pause-title" class="pause-confirmation-title"></h2>
        <p class="pause-confirmation-detail"><strong></strong><time></time></p>
        <a class="pause-confirmation-link" href="ditunda.html"></a>
      </div>
      <button class="pause-confirmation-close" type="button"><span aria-hidden="true">×</span></button>`;
    const title = t("Penundaan tersimpan", "Purchase paused");
    const date = day(saved.decision.until);
    const detail = notice.querySelector(".pause-confirmation-detail");
    notice.querySelector("h2").textContent = title;
    detail.querySelector("strong").textContent = saved.item;
    detail.querySelector("time").dateTime = saved.decision.until;
    detail.querySelector("time").textContent = date;
    notice.querySelector("a").textContent = t("Lihat di Ditunda", "View paused plans");
    const close = notice.querySelector("button");
    close.setAttribute("aria-label", t("Tutup notifikasi", "Dismiss notification"));

    let expiry, fallback, previousFocus, expired = false, leaving = false;
    function remove() {
      clearTimeout(expiry);
      clearTimeout(fallback);
      window.removeEventListener("pagehide", remove);
      notice.remove();
      live.textContent = "";
    }
    function dismiss() {
      if (leaving) return;
      leaving = true;
      clearTimeout(expiry);
      // Never focus the incoming notice. On manual dismissal, return focus only
      // when the keyboard was inside it, so it doesn't fall back to the body.
      if (notice.contains(document.activeElement)) {
        const next = previousFocus?.isConnected && previousFocus !== document.body &&
          !previousFocus.closest("[hidden],[inert]") ? previousFocus : page;
        next.focus({preventScroll: true});
        if (notice.contains(document.activeElement)) page.focus({preventScroll: true});
      }
      notice.inert = true;
      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        remove();
        return;
      }
      notice.classList.add("is-leaving");
      notice.addEventListener("animationend", event => {
        if (event.target === notice && event.animationName === "pause-confirmation-out") remove();
      });
      fallback = setTimeout(remove, 240);
    }

    close.addEventListener("click", dismiss);
    notice.addEventListener("keydown", event => {
      if (event.key === "Escape") { event.preventDefault(); dismiss(); }
    });
    notice.addEventListener("focusin", event => {
      if (!notice.contains(event.relatedTarget)) previousFocus = event.relatedTarget;
    });
    notice.addEventListener("focusout", () => {
      if (expired) queueMicrotask(() => {
        if (!notice.contains(document.activeElement)) dismiss();
      });
    });
    window.addEventListener("pagehide", remove, {once: true});
    document.querySelector(".app").append(notice);
    live.textContent = `${title}. ${saved.item} · ${date}.`;
    expiry = setTimeout(() => {
      expired = true;
      if (!notice.contains(document.activeElement)) dismiss();
    }, 5000);
  }

  async function render() {
    if (!Antive.state.profile) return;
    loading(page);
    try {
      const [profile, checks, mode] = await Promise.all([api.profile(), api.checks(), Antive.profileMode()]);
      const capabilities = Antive.runtime?.()?.capabilities;
      const canEditBudget = mode === "writable" || (mode === "browser_demo" && capabilities?.local_budget_edit === true);
      const editLink = (anchor, label, detailLabel) => {
        const href = "pengaturan.html?from=home#" + anchor;
        return canEditBudget ? `<a class="btn ghost home-edit" href="${href}" aria-label="${label}">${icon("edit")} ${t("Ubah", "Edit")}</a>`
          : detailLabel ? `<a class="btn ghost home-edit" href="${href}" aria-label="${detailLabel}">${t("Rincian", "Details")}${icon("chevron_right")}</a>` : "";
      };
      const { budget, summary } = profile;
      const goal = budget.goal;
      const waiting = checks.filter((check) => check.decision?.action === "wait");
      const ready = waiting.filter((check) => check.decision.until <= budget.today);
      const picker = ready[0] || waiting[0];
      const local = mode === "browser_demo";
      const localJournal = local && capabilities?.local_journal === true;
      const preferences = Antive.settings;
      const inbox = localJournal ? window.AntiveInbox?.collect(profile, checks, preferences, budget.today) : null;
      const saved = localJournal && waiting.find(check => check.id === waitReturnId);
      const review = local
        ? (localJournal && preferences.notifyPaused
          ? waiting.filter(check => check.decision.reminder === true && typeof check.decision.until === "string")
            .sort((a, b) => a.decision.until.localeCompare(b.decision.until))[0]
          : null)
        : ready[0];
      page.removeAttribute("aria-busy");
      const named = Boolean(profile.name);
      const usedPct = budget.flex_limit ? Math.min(100, Math.round(budget.flex_spent / budget.flex_limit * 100)) : 0;
      const daysLeft = daysBetween(budget.today, budget.next_income.on);
      page.innerHTML = `
        <section>
          <p class="eyebrow">${day(budget.today)}</p>
          ${named ? `<h1 class="serif" style="font-size:30px;line-height:36px;margin:.375rem 0 0">Halo, ${escape(profile.name)}.</h1>` : ""}
        </section>

        ${ready.length ? `<section class="card stack col-12 still-home" aria-labelledby="still-home-title">
          <p class="eyebrow" style="margin:0">${t("Jeda selesai", "Pause over")}</p>
          <h2 class="serif" id="still-home-title" style="font-size:24px;line-height:30px;margin:0">${ready.length === 1
            ? t(`Masih mau ${escape(ready[0].item)}?`, `Still want ${escape(ready[0].item)}?`)
            : t(`${ready.length} keinginan selesai dijeda. Masih mau?`, `${ready.length} wants finished their pause. Still want them?`)}</h2>
          <p class="muted" style="margin:0">${t("Banyak keinginan mereda setelah ditunggu. Putuskan dengan tenang.", "Many wants fade after a wait. Decide calmly.")}</p>
          <a class="btn primary" href="${escape(resultLink(ready[0].id))}" style="align-self:flex-start">${t("Putuskan sekarang", "Decide now")} ${icon("chevron_right")}</a>
        </section>` : ""}

        <section class="card decision-hero stack col-7 stretch" aria-labelledby="kept-label">
          <span class="stamp" style="right:18px;top:18px" aria-hidden="true">${t("TERTAHAN", "HELD BACK")}</span>
          <p class="eyebrow hstack" id="kept-label" style="gap:.5rem;margin:0"><span style="width:7px;height:7px;background:var(--stamp);transform:rotate(45deg)"></span>${t("Tidak jadi dibelanjakan", "Not spent")}</p>
          <div class="h-display amount">${rupiah(summary.money_kept)}</div>
          <p class="muted" style="margin:0">${t(`${summary.skipped} keinginan dilepas`, `${summary.skipped} ${summary.skipped === 1 ? "want" : "wants"} let go`)}${summary.let_go ? t(` · ${summary.let_go} setelah dijeda`, ` · ${summary.let_go} after a pause`) : ""} · ${t(`${waiting.length} sedang dijeda`, `${waiting.length} paused`)}</p>
          <div class="impulse-stats">
            <div><strong>${summary.checks}</strong><span class="small muted">${t("dicatat", "logged")}</span></div>
            <div><strong>${waiting.length}</strong><span class="small muted">${t("dijeda", "paused")}</span></div>
            <div><strong>${summary.skipped}</strong><span class="small muted">${t("dilepas", "let go")}</span></div>
            <div><strong>${summary.bought}</strong><span class="small muted">${t("dibeli", "bought")}</span></div>
          </div>
          <p class="hint" style="margin:0">${summary.checks
            ? t("Setiap keinginan yang dicatat diberi jeda dulu sebelum diputuskan.", "Every want you log gets a pause before you decide.")
            : t("Catat keinginan pertamamu. Antive memberi jeda supaya kamu bisa memutuskan dengan tenang.", "Log your first want. Antive adds a pause so you can decide calmly.")}</p>
        </section>

        <section class="card col-5 stretch peach-card">
          <span class="blush" aria-hidden="true"></span>
          <span class="stamp round" style="right:16px;bottom:16px" aria-hidden="true">PIKIR<br>DULU</span>
          <p class="eyebrow" style="color:#6b4a3c">${t("Sebelum checkout", "Before checkout")}</p>
          <h2 class="serif" style="font-size:24px;line-height:30px;margin:.375rem 0 .25rem">${t("Lagi pengen beli sesuatu?", "Feel like buying something?")}</h2>
          <p style="margin:0 0 1rem;color:#4f3e36;max-width:16rem">${t("Catat dulu, beri jeda, lalu putuskan dengan tenang.", "Log it first, give it a pause, then decide calmly.")}</p>
          <a class="btn primary" href="cek.html" style="min-height:52px">${icon("add_circle")} ${t("Catat keinginan", "Log a want")}</a>
        </section>

        ${review && !ready.length ? `
        <a class="card hstack ready-card" href="${escape(resultLink(review.id))}" style="gap:.875rem">
          <span class="leading" style="background:var(--amber-wash);color:var(--amber)">${icon("notifications_active")}</span>
          <span style="flex:1;min-width:0"><span style="display:block;font-weight:600">${local
            ? t("Jadwal cek ulang", "Review schedule")
            : t(`${ready.length} rencana siap diputuskan`, `${ready.length} ${ready.length === 1 ? "plan is" : "plans are"} ready to review`)}</span>
            <span class="small muted">${escape(review.item)} · <span class="amount">${local
              ? day(review.decision.until)
              : review.price === null ? t("Harga belum diisi", "Price not entered") : rupiah(review.price)}</span></span></span>
          ${icon("chevron_right", "muted")}
        </a>` : ""}

        ${Array.isArray(inbox) ? `<section class="card stack col-12" aria-labelledby="home-inbox-title">
          <div class="between" style="flex-wrap:wrap;gap:.5rem 1rem">
            <h2 class="h-section" id="home-inbox-title">${t("Pengingat", "Reminders")}</h2>
            <a href="pengaturan-aplikasi.html#kotak-pengingat">${t("Buka kotak pengingat", "Open reminders")}</a>
          </div>
          <p class="hint" style="margin:0">${inbox.length
            ? t(`${inbox.length} pengingat untuk ${day(budget.today)}.`, `${inbox.length} ${inbox.length === 1 ? "reminder" : "reminders"} for ${day(budget.today)}.`)
            : t("Tidak ada pengingat aktif hari ini.", "No active reminders today.")}</p>
        </section>` : ""}

        <div class="panel-grid">
          <section class="card stack" aria-labelledby="wait-title">
            <div class="between"><h2 class="h-section" id="wait-title">${t("Sedang dijeda", "On pause")}</h2><a href="ditunda.html">${t("Lihat daftar", "See list")}</a></div>
            ${waiting.length ? `<ul class="plain-list">${waiting.slice().sort((x, y) => x.decision.until.localeCompare(y.decision.until)).slice(0, 3).map((check) => `
              <li class="between"><a href="${escape(resultLink(check.id))}" data-no-i18n>${escape(check.item)}</a>
                <span class="row-values"><span class="amount">${check.price === null ? "—" : rupiah(check.price)}</span><span class="badge ${check.decision.until <= budget.today ? "amber" : ""}">${check.decision.until <= budget.today ? t("siap diputuskan", "ready") : whenLabel(budget.today, check.decision.until)}</span></span></li>`).join("")}</ul>`
              : `<p class="hint">${t("Keinginan yang kamu tunda muncul di sini sampai jedanya selesai.", "Wants you pause appear here until their pause ends.")}</p>`}
          </section>
          <section class="card stack" aria-labelledby="room-label">
          <p class="eyebrow hstack" id="room-label" style="gap:.5rem;margin:0"><span style="width:7px;height:7px;background:var(--stamp);transform:rotate(45deg)"></span>${t("Ruang belanja saat ini", "Current spending room")}</p>
          <div class="amount" style="font-size:28px;font-weight:700">${rupiah(budget.room)}</div>
          <p class="muted" style="margin:0">sampai ${escape(budget.next_income.name.toLowerCase())} masuk <b style="color:var(--text)">${day(budget.next_income.on)}</b>${daysLeft > 0 ? " · " + daysLeft + " hari lagi" : ""}</p>
          <div class="gauge">
            <div class="between small"><span style="font-weight:600">Batas belanja periode ini</span><span class="muted amount">${rupiah(budget.flex_limit)}</span></div>
            <div class="meter" role="img" aria-label="${usedPct}% batas belanja terpakai"><span style="width:${usedPct}%"></span></div>
            <div class="between small"><span class="muted">Terpakai <b class="amount" style="color:var(--text)">${rupiah(budget.flex_spent)}</b></span>
              <span class="muted">Sisa <b class="amount" style="color:var(--text)">${rupiah(budget.flex_left)}</b></span></div>
          </div>
          <div class="home-room-tools"><details class="why">
            <summary>Kenapa segini? ${icon("expand_more")}</summary>
            <div class="well stack" style="gap:.5rem;margin-top:.25rem">
              <div class="between"><span>Sisa batas belanja</span><strong class="amount">${rupiah(budget.flex_left)}</strong></div>
              <div class="between"><span>Saldo setelah tagihan dan setoran</span><strong class="amount">${rupiah(budget.free_balance)}</strong></div>
              <p class="hint" style="margin:0">${t(`Saldo tercatat ${rupiah(budget.balance)}. Antive menghitungnya dari pemasukan, tagihan, pengeluaran, dan pembelian yang tercatat.`, `Recorded balance ${rupiah(budget.balance)}. Antive works it out from the income, bills, expenses and purchases on record.`)} <a href="pengaturan.html?from=home#saldo" style="text-decoration:underline">${t("Beda dengan saldo asli? Perbarui", "Different from your real balance? Update it")}</a></p>
              <p class="hint" style="margin:0">${t("Antive memakai angka yang lebih kecil dari dua rincian di atas, dengan batas bawah Rp0.", "Antive uses the smaller of the two amounts above, with a minimum of Rp0.")}</p>
            </div>
          </details>${editLink("batas", t("Ubah batas belanja", "Edit spending limit"))}</div>
        </section>

          <section class="card stack" aria-labelledby="due-title">
            <div class="between"><h2 class="h-section" id="due-title" data-no-i18n>${t("Sebelum pemasukan masuk", "Before your next income")}</h2>${editLink("tagihan", t("Ubah tagihan dan setoran", "Edit bills and deposits"), t("Lihat rincian tagihan dan setoran", "View bill and deposit details"))}</div>
            ${budget.due_before_income.length ? `<ul class="plain-list">${budget.due_before_income.map((row) => `
              <li class="between"><span>${escape(row.name)}<small>${day(row.due)} · ${row.kind === "saving" ? "Setoran" : "Tagihan"}</small></span>
                <span class="row-values"><span class="amount">${rupiah(row.amount)}</span><span class="badge ${daysBetween(budget.today, row.due) <= 1 ? "amber" : ""}">${whenLabel(budget.today, row.due)}</span></span></li>`).join("")}</ul>
              <div class="well between"><strong>Disisihkan dari saldo</strong><strong class="amount">${rupiah(budget.reserved_for_obligations)}</strong></div>`
              : '<p class="hint">Belum ada tagihan atau setoran sebelum pemasukan berikutnya.</p>'}
          </section>
          <section class="card stack" aria-labelledby="goal-title">
            <div class="between"><h2 class="h-section" id="goal-title">Tujuan tabungan</h2>${editLink("tujuan", t("Ubah tujuan tabungan", "Edit savings goal"), t("Lihat rincian tujuan tabungan", "View savings goal details"))}</div>
            ${goal ? `<div class="between"><span style="font-weight:600">${escape(goal.name)}</span><span class="badge sage">${Math.round(Math.min(goal.saved, goal.target) / goal.target * 100)}% tercapai</span></div>
              <progress value="${Math.min(goal.saved, goal.target)}" max="${goal.target}" aria-label="Kemajuan tujuan tabungan"></progress>
              <div class="between small" style="flex-wrap:wrap;row-gap:.25rem"><span class="muted" style="white-space:nowrap">Terkumpul <b class="amount" style="color:var(--text)">${rupiah(goal.saved)}</b></span>
                <span class="muted" style="white-space:nowrap">${goal.saved >= goal.target ? "Target tercapai" : `Kurang <b class="amount" style="color:var(--text)">${rupiah(goal.target - goal.saved)}</b>`}</span></div>
              <p class="hint" style="margin:0">Target ${rupiah(goal.target)}</p>`
            : `<p class="hint">${t("Belum ada tujuan tabungan.", "No savings goal yet.")}</p>`}
          </section>
          <section class="card stack" aria-labelledby="home-guide-title">
            <h2 class="h-section" id="home-guide-title">${t("Panduan belanja", "Shopping guidance")}</h2>
            <p class="hint">${t("Masih ragu karena promo atau cicilan? Cari panduan singkat beserta sumbernya.", "Unsure about a sale or instalment plan? Find a short answer with references.")}</p>
            <a class="btn secondary home-guide-link" href="sumber.html#cari-panduan">${t("Cari panduan", "Find guidance")} ${icon("chevron_right")}</a>
          </section>
        </div>`;
      if (saved) {
        waitReturnId = null;
        announcePause(saved);
      }
    } catch (error) { showError(page, error, render); }
  }

  window.addEventListener("pageshow", (event) => { if (event.persisted) render(); });
  render();
})();
