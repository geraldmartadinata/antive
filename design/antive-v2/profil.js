(() => {
  const { api, state, templates, selectProfile, day, rupiah, escape, loading, showError, toast } = Antive;
  const page = document.getElementById("page");

  async function render() {
    if (!state.profile) return;
    loading(page);
    try {
      const profile = await api.profile();
      const { budget, settings } = profile;
      const alternate = profile.template === "pekerja" ? "mahasiswa" : "pekerja";
      const rows = [
        ["saldo", "Saldo", rupiah(budget.balance)],
        ["pemasukan", "Pemasukan berikutnya", `${rupiah(settings.income.amount)} · ${day(settings.income.next_on)}`],
        ["tagihan", "Tagihan dan setoran", `${settings.obligations.length} terjadwal`],
        ["batas", "Batas belanja", rupiah(settings.flex_limit)],
        ["tujuan", "Tujuan tabungan", budget.goal ? rupiah(budget.goal.saved) : "Belum diatur"],
      ];
      page.removeAttribute("aria-busy");
      page.innerHTML = `<section class="card stack"><h2 class="h-section">${escape(profile.name)}</h2>
        <p class="hint">Profil contoh · ${day(budget.today)}</p></section>
        <section class="stack" aria-labelledby="money"><h2 class="h-section" id="money">Keuangan</h2>
          <ul class="list card flush">${rows.map(([id, label, value]) => `
            <li><a class="row between" href="pengaturan.html#${id}"><strong>${label}</strong><span class="muted">${escape(value)}</span></a></li>`).join("")}</ul>
        </section>
        <section class="card stack" aria-labelledby="demo"><h2 class="h-section" id="demo">Profil demo</h2>
          <p class="hint">Kedua profil memiliki anggaran dan riwayat masing-masing.</p>
          <button class="btn secondary" id="switch">Beralih ke ${templates[alternate]}</button>
          <a class="btn ghost" href="pengaturan.html#tanggal-demo">Majukan tanggal demo</a>
        </section>`;
      const switcher = document.getElementById("switch");
      switcher.onclick = async () => {
        switcher.disabled = true;
        try {
          await selectProfile(alternate);
          await render();
        } catch (error) {
          toast(error.message);
          switcher.disabled = false;
        }
      };
    } catch (error) { showError(page, error, render); }
  }

  render();
})();
