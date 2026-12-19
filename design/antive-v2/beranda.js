(() => {
  const { api, rupiah, day, escape, resultLink, loading, showError } = Antive;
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
      page.innerHTML = `
        <section class="card decision-hero stack" aria-labelledby="room-label">
          <h1 class="h-section" id="room-label">Ruang belanja hari ini</h1>
          <div class="h-display amount">${rupiah(budget.room)}</div>
          <p class="small" style="margin:0">${day(budget.today)} · ${escape(profile.name)}</p>
          <a class="btn primary" href="cek.html">Cek sebelum beli</a>
        </section>
        <div class="panel-grid">
          <section class="card stack" aria-labelledby="room-detail">
            <h2 class="h-section" id="room-detail">Dari mana angkanya?</h2>
            <div class="between"><span>Sisa batas belanja</span><strong class="amount">${rupiah(budget.flex_left)}</strong></div>
            <div class="between"><span>Saldo setelah tagihan dan setoran</span><strong class="amount">${rupiah(budget.free_balance)}</strong></div>
            <p class="hint">Ruang belanja dibatasi oleh ${budget.limited_by === "balance" ? "saldo setelah kewajiban" : "sisa batas belanja"}.</p>
          </section>
          <section class="card stack" aria-labelledby="goal-title">
            <div class="between"><h2 class="h-section" id="goal-title">Tabungan tercatat</h2><a href="pengaturan.html#tujuan">Ubah</a></div>
            ${goal ? `<div class="between"><span>${escape(goal.name)}</span><strong class="amount">${rupiah(goal.saved)}</strong></div>
              <progress value="${Math.min(goal.saved, goal.target)}" max="${goal.target}" aria-label="Kemajuan tujuan tabungan"></progress>
              <p class="hint">Target ${rupiah(goal.target)}</p>`
            : '<p class="hint">Tambahkan tujuan tabungan di Pengaturan.</p>'}
            <div class="between"><span>Belanja yang batal</span><strong class="amount">${rupiah(summary.money_kept)}</strong></div>
          </section>
          <section class="card stack" aria-labelledby="due-title">
            <div class="between"><h2 class="h-section" id="due-title">Sebelum pemasukan berikutnya</h2><a href="pengaturan.html#tagihan">Atur</a></div>
            <p class="hint">${escape(budget.next_income.name)} · ${day(budget.next_income.on)}</p>
            ${budget.due_before_income.length ? `<ul class="plain-list">${budget.due_before_income.map((row) => `
              <li class="between"><span>${escape(row.name)}<small>${day(row.due)}</small></span><span class="amount">${rupiah(row.amount)}</span></li>`).join("")}</ul>
              <div class="between"><strong>Total disisihkan</strong><strong class="amount">${rupiah(budget.reserved_for_obligations)}</strong></div>`
              : '<p class="hint">Belum ada tagihan atau setoran sebelum pemasukan berikutnya.</p>'}
          </section>
          <section class="card stack" aria-labelledby="wait-title">
            <div class="between"><h2 class="h-section" id="wait-title">Belanja yang ditunda</h2><a href="ditunda.html">Lihat daftar</a></div>
            ${picker ? `<div class="between"><span>${escape(picker.item)}</span><strong class="amount">${picker.price === null ? "Harga belum diisi" : rupiah(picker.price)}</strong></div>
              <p class="hint">${ready.length ? ready.length + " siap dicek ulang" : "Jeda sampai " + day(picker.decision.until)}</p>
              <a class="btn secondary" href="${escape(resultLink(picker.id))}">Cek ulang</a>`
              : '<p class="hint">Rencana akan muncul di sini setelah Anda memilih Tunda dulu.</p>'}
          </section>
        </div>`;
    } catch (error) { showError(page, error, render); }
  }

  window.addEventListener("pageshow", (event) => { if (event.persisted) render(); });
  render();
})();
