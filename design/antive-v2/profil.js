(() => {
  const { api, state, day, rupiah, escape, icon, loading, showError, toast } = Antive;
  const page = document.getElementById("page");

  async function render() {
    if (!state.profile) return;
    loading(page);
    try {
      const profile = await api.profile();
      const online = Antive.cloudLinked();
      const account = online || Boolean((await window.AntiveCloud.config().catch(() => null))?.enabled);
      const en = Antive.locale === "en-US";
      const { budget, settings } = profile;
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
          <span style="flex:1;min-width:0" data-no-i18n><span class="serif" style="display:block;font-size:22px;line-height:28px;overflow-wrap:anywhere">${escape(profile.name) || (en ? "Add your nickname" : "Isi nama panggilan")}</span>
            <span class="small muted" style="overflow-wrap:anywhere">${escape(online ? window.AntiveCloud.link().email : en ? "Without an account" : "Tanpa akun")}</span></span>
          <button class="icon-btn" type="button" id="rename" aria-label="Ubah nama">${icon("edit")}</button>
        </section>
        <section class="stack col-6" aria-labelledby="money"><h2 class="h-section" id="money">Keuangan</h2>
          <ul class="list card flush">${rows.map(([id, ...row]) => link("pengaturan.html#" + id, ...row)).join("")}</ul>
          <p class="hint" data-no-i18n>${en ? `Changes are saved ${online ? "in your account" : "in this browser"}.` : `Perubahan tersimpan di ${online ? "akunmu" : "browser ini"}.`}</p>
        </section>
        <section class="stack col-6" aria-labelledby="app"><h2 class="h-section" id="app">Aplikasi</h2>
          <ul class="list card flush">
            ${account ? link("akun.html", online ? "cloud_done" : "cloud", en ? "Account" : "Akun", online
              ? (en ? "Saved online" : "Tersimpan online")
              : en ? "Sign in to save your data online" : "Masuk untuk menyimpan datamu online") : ""}
            ${account ? link("bareng.html", "group", en ? "Shared wishes" : "Keinginan Bareng", en ? "Save for a want together" : "Nabung untuk satu keinginan bersama") : ""}
            ${link("pengaturan-aplikasi.html", "settings", "Pengaturan aplikasi", "Notifikasi, tampilan, keamanan, data")}
            ${online ? link("akun.html#keluar", "logout", en ? "Log out" : "Keluar", en ? "Your data stays in your account" : "Datamu tetap tersimpan di akun") : ""}
          </ul>
        </section>`;
      document.getElementById("rename").onclick = () => {
        const input = document.getElementById("name-input");
        input.value = profile.name;
        Antive.sheet("name-sheet");
        setTimeout(() => input.select(), 60);
      };
    } catch (error) { showError(page, error, render); }
  }

  render();
  document.getElementById("name-form").onsubmit = async (event) => {
    event.preventDefault();
    const name = document.getElementById("name-input").value.trim();
    if (!name) return;
    const button = event.submitter;
    button.disabled = true;
    try {
      await Antive.setNickname(name);
      Antive.closeSheet();
      toast("Nama disimpan.");
      await render();
    } catch (error) { toast(error.message); }
    button.disabled = false;
  };
})();
