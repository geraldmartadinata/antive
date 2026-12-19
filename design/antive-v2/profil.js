(() => {
  const { api, state, templates, selectProfile, day, rupiah, escape, icon, loading, showError, toast } = Antive;
  const page = document.getElementById("page");

  async function render() {
    if (!state.profile) return;
    loading(page);
    try {
      const profile = await api.profile();
      const { budget, settings } = profile;
      const alternate = profile.template === "pekerja" ? "mahasiswa" : "pekerja";
      const rows = [
        ["saldo", "account_balance_wallet", "Saldo", rupiah(budget.balance)],
        ["pemasukan", "payments", "Pemasukan berikutnya", `${rupiah(settings.income.amount)} · ${day(settings.income.next_on)}`],
        ["tagihan", "receipt_long", "Tagihan dan setoran", `${settings.obligations.length} terjadwal`],
        ["batas", "tune", "Batas belanja", rupiah(settings.flex_limit)],
        ["tujuan", "savings", "Tujuan tabungan", budget.goal ? rupiah(budget.goal.saved) : "Belum diatur"],
      ];
      const link = (href, symbol, title, sub) => `<li><a class="row" href="${href}"><span class="leading">${icon(symbol)}</span>
        <span class="grow"><span class="title" style="display:block">${title}</span><span class="sub">${escape(sub)}</span></span>${icon("chevron_right", "muted")}</a></li>`;
      page.removeAttribute("aria-busy");
      page.innerHTML = `<section class="card hstack" style="gap:1rem">
          <span class="avatar" style="width:56px;height:56px">${icon("person")}</span>
          <span style="flex:1;min-width:0"><span class="serif" style="display:block;font-size:22px;line-height:28px">${escape(profile.name)}</span>
            <span class="small muted">Profil contoh · ${day(budget.today)}</span></span>
        </section>
        <section class="stack col-6" aria-labelledby="money"><h2 class="h-section" id="money">Keuangan</h2>
          <ul class="list card flush">${rows.map(([id, symbol, label, value]) => link("pengaturan.html#" + id, symbol, label, value)).join("")}</ul>
        </section>
        <section class="stack col-6" aria-labelledby="app"><h2 class="h-section" id="app">Aplikasi</h2>
          <ul class="list card flush">
            ${link("pengaturan-aplikasi.html", "settings", "Pengaturan aplikasi", "Notifikasi, tampilan, keamanan, data")}
            <li><button class="row" id="switch" type="button" style="width:100%;border:0;border-top:1px solid var(--hairline);background:none;text-align:left;cursor:pointer">
              <span class="leading">${icon("swap_horiz")}</span><span class="grow"><span class="title" style="display:block">Beralih ke ${templates[alternate]}</span>
              <span class="sub">Kedua profil punya anggaran dan riwayat sendiri</span></span>${icon("chevron_right", "muted")}</button></li>
            ${link("pengaturan.html#tanggal-demo", "event_upcoming", "Majukan tanggal demo", "Hitung pemasukan dan tagihan berikutnya")}
          </ul>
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
