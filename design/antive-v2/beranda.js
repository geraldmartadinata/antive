(() => {
  const { api, rupiah, day, daysBetween, escape, icon, resultLink, loading, showError } = Antive;
  const page = document.getElementById("page");

  async function render() {
    if (!Antive.state.profile) return;
    loading(page);
    try {
      const [profile, checks] = await Promise.all([api.profile(), api.checks()]);
      const { budget, summary } = profile;
      const goal = budget.goal;
      const waiting = checks.filter((check) => check.decision?.action === "wait");
      const ready = waiting.filter((check) => check.decision.until <= budget.today);
      const picker = ready[0] || waiting[0];
      page.removeAttribute("aria-busy");
      const usedPct = budget.flex_limit ? Math.min(100, Math.round(budget.flex_spent / budget.flex_limit * 100)) : 0;
      const daysLeft = daysBetween(budget.today, budget.next_income.on);
      page.innerHTML = `
        <section>
          <p class="eyebrow">${day(budget.today)} · ${escape(profile.name)}</p>
        </section>

        <section class="card decision-hero stack col-7 stretch" aria-labelledby="room-label">
          <span class="stamp" style="right:18px;top:18px" aria-hidden="true">AMAN</span>
          <p class="eyebrow hstack" id="room-label" style="gap:.5rem;margin:0"><span style="width:7px;height:7px;background:var(--stamp);transform:rotate(45deg)"></span>Aman dibelanjakan</p>
          <div class="h-display amount">${rupiah(budget.room)}</div>
          <p class="muted" style="margin:0">sampai ${escape(budget.next_income.name.toLowerCase())} masuk <b style="color:var(--text)">${day(budget.next_income.on)}</b>${daysLeft > 0 ? " · " + daysLeft + " hari lagi" : ""}</p>
          <div>
            <div class="between small muted" style="margin-bottom:.375rem"><span>Batas belanja terpakai</span><span class="mono amount" style="font-weight:500">${rupiah(budget.flex_spent)} / ${rupiah(budget.flex_limit)}</span></div>
            <div class="meter" role="img" aria-label="${usedPct}% batas belanja terpakai"><span style="width:${usedPct}%"></span></div>
          </div>
          <details class="why">
            <summary>Kenapa segini? ${icon("expand_more")}</summary>
            <div class="well stack" style="gap:.5rem;margin-top:.25rem">
              <div class="between"><span>Sisa batas belanja</span><strong class="amount">${rupiah(budget.flex_left)}</strong></div>
              <div class="between"><span>Saldo setelah tagihan dan setoran</span><strong class="amount">${rupiah(budget.free_balance)}</strong></div>
              <p class="hint" style="margin:0">Antive memakai angka yang lebih kecil, yaitu ${budget.limited_by === "balance" ? "saldo setelah kewajiban" : "sisa batas belanja"}, supaya tagihan dan setoran tetap terbayar.</p>
            </div>
          </details>
        </section>

        <section class="card col-5 stretch peach-card">
          <span class="blush" aria-hidden="true"></span>
          <span class="stamp round" style="right:16px;bottom:16px" aria-hidden="true">PIKIR<br>DULU</span>
          <p class="eyebrow" style="color:#6b4a3c">Sebelum checkout</p>
          <h2 class="serif" style="font-size:24px;line-height:30px;margin:.375rem 0 .25rem">Mau beli sesuatu?</h2>
          <p style="margin:0 0 1rem;color:#4f3e36;max-width:16rem">Lihat dampaknya ke tagihan dan tabunganmu dulu.</p>
          <a class="btn primary" href="cek.html" style="min-height:52px">${icon("add_circle")} Cek sebelum beli</a>
        </section>

        ${ready.length ? `
        <a class="card hstack ready-card" href="${escape(resultLink(ready[0].id))}" style="gap:.875rem">
          <span class="leading" style="background:var(--amber-wash);color:var(--amber)">${icon("notifications_active")}</span>
          <span style="flex:1;min-width:0"><span style="display:block;font-weight:600">${ready.length} rencana siap diputuskan</span>
            <span class="small muted">${escape(ready[0].item)} · <span class="amount">${ready[0].price === null ? "Harga belum diisi" : rupiah(ready[0].price)}</span></span></span>
          ${icon("chevron_right", "muted")}
        </a>` : ""}

        <div class="panel-grid">
          <section class="card stack" aria-labelledby="due-title">
            <div class="between"><h2 class="h-section" id="due-title">Sebelum ${escape(budget.next_income.name.toLowerCase())} masuk</h2><a href="pengaturan.html#tagihan">Atur</a></div>
            ${budget.due_before_income.length ? `<ul class="plain-list">${budget.due_before_income.map((row) => `
              <li class="between"><span>${escape(row.name)}<small>${day(row.due)} · ${row.kind === "saving" ? "Setoran" : "Tagihan"}</small></span><span class="amount">${rupiah(row.amount)}</span></li>`).join("")}</ul>
              <div class="well between"><strong>Disisihkan dari saldo</strong><strong class="amount">${rupiah(budget.reserved_for_obligations)}</strong></div>`
              : '<p class="hint">Belum ada tagihan atau setoran sebelum pemasukan berikutnya.</p>'}
          </section>
          <section class="card stack" aria-labelledby="goal-title">
            <div class="between"><h2 class="h-section" id="goal-title">Tujuan tabungan</h2><a href="pengaturan.html#tujuan">Ubah</a></div>
            ${goal ? `<div class="between"><span>${escape(goal.name)}</span><span class="badge">${Math.round(Math.min(goal.saved, goal.target) / goal.target * 100)}%</span></div>
              <progress value="${Math.min(goal.saved, goal.target)}" max="${goal.target}" aria-label="Kemajuan tujuan tabungan"></progress>
              <div class="between small muted"><span class="amount">${rupiah(goal.saved)} terkumpul</span><span class="amount">Target ${rupiah(goal.target)}</span></div>`
            : '<p class="hint">Tambahkan tujuan tabungan di Pengaturan.</p>'}
            <div class="well between"><span class="hstack">${icon("shield", "sage")} Tidak jadi dibelanjakan</span><strong class="amount">${rupiah(summary.money_kept)}</strong></div>
          </section>
          <section class="card stack" aria-labelledby="wait-title">
            <div class="between"><h2 class="h-section" id="wait-title">Belanja yang ditunda</h2><a href="ditunda.html">Lihat daftar</a></div>
            ${picker ? `<div class="between"><span>${escape(picker.item)}</span><strong class="amount">${picker.price === null ? "Harga belum diisi" : rupiah(picker.price)}</strong></div>
              <p class="hint" style="margin:0">${ready.length ? ready.length + " siap dicek ulang" : "Jeda sampai " + day(picker.decision.until)}</p>
              <a class="btn secondary" href="${escape(resultLink(picker.id))}">Cek ulang</a>`
              : '<p class="hint">Rencana muncul di sini setelah kamu memilih Tunda dulu.</p>'}
          </section>
        </div>`;
    } catch (error) { showError(page, error, render); }
  }

  window.addEventListener("pageshow", (event) => { if (event.persisted) render(); });
  render();
})();
