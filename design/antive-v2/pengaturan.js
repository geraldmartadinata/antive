(() => {
  const { api, state, escape, loading, showError } = Antive;
  const page = document.getElementById("page");
  const save = document.getElementById("save");
  const maxAmount = 1e12;
  const en = Antive.locale === "en-US";
  const t = (id, english) => en ? english : id;
  const fromHome = new URLSearchParams(location.search).get("from") === "home";
  const backUrl = fromHome ? "beranda.html" : "profil.html";

  const numberField = (name, label, value, min = 0) => `<label class="field"><span class="label">${label}</span>
    <input class="input" type="number" inputmode="numeric" name="${name}" min="${min}" max="${maxAmount}"
      step="1" value="${escape(value)}" required></label>`;
  const row = (bill, tomorrow) => `<fieldset class="bill-editor card stack" data-id="${escape(bill.id)}">
    <legend class="small">${t("Tagihan atau setoran", "Bill or deposit")}</legend>
    <label class="field"><span class="label">${t("Nama", "Name")}</span><input class="input" name="bill-name" maxlength="60" required value="${escape(bill.name)}"></label>
    <div class="form-pair">${numberField("bill-amount", t("Jumlah (Rp)", "Amount (Rp)"), bill.amount, 1)}
      <label class="field"><span class="label">${t("Jatuh tempo", "Due date")}</span><input class="input" name="bill-due" type="date" min="${tomorrow}" value="${escape(bill.due)}" required></label></div>
    <div class="form-pair"><label class="field"><span class="label">${t("Jenis", "Type")}</span><select class="input" name="bill-kind">
      <option value="bill" ${bill.kind === "bill" ? "selected" : ""}>${t("Tagihan", "Bill")}</option>
      <option value="saving" ${bill.kind === "saving" ? "selected" : ""}>${t("Setoran", "Deposit")}</option></select></label>
      <label class="field"><span class="label">${t("Jadwal", "Schedule")}</span><select class="input" name="bill-every">
        ${[["once", t("Sekali", "Once")], ["weekly", t("Mingguan", "Weekly")], ["monthly", t("Bulanan", "Monthly")]].map(([value,label]) =>
          `<option value="${value}" ${bill.every === value ? "selected" : ""}>${label}</option>`).join("")}</select></label></div>
    <button type="button" class="btn ghost" data-remove-bill>${t("Hapus baris", "Remove entry")}</button>
  </fieldset>`;

  function renderLocalEditor(settings, section, barBack) {
    const tomorrow = new Date(Date.parse(settings.today) + 86400000).toISOString().slice(0,10);
    const goal = settings.goal || { name: "", saved: 0, target: 0 };
    const cfg = {
      saldo: [t("Saldo", "Balance"), t("Samakan dengan uang yang benar-benar bisa kamu pakai sekarang. Setelah itu Antive melanjutkan hitungannya dari angka ini.", "Match this to the money you can really use now. Antive carries on counting from this figure.")],
      pemasukan: [t("Pemasukan", "Income"), t("Pemasukan rutin yang ditambahkan ke saldo setiap periode.", "Regular income added to your balance each period.")],
      batas: [t("Ruang belanja", "Spending room"), t("Atur batas belanja periode ini. Sisa yang bisa dibelanjakan dihitung dari batas, saldo, dan kewajibanmu.", "Set a limit for this period. Your available spending room is calculated from that limit, your balance and upcoming commitments.")],
      tagihan: [t("Tagihan dan setoran", "Bills and deposits"), t("Tambahkan pengeluaran terjadwal. Beranda menampilkan yang jatuh tempo sebelum pemasukan berikutnya.", "Add scheduled bills and deposits. Home shows those due before your next income.")],
      tujuan: [t("Tujuan tabungan", "Savings goal"), t("Atur target dan jumlah yang sudah terkumpul untuk melihat kemajuanmu di Beranda.", "Set a target and the amount already saved to track your progress on Home.")]
    }[section];
    let fields;
    const { income } = settings;
    if (section === "saldo") fields = numberField("balance", t("Saldo yang bisa dipakai (Rp)", "Usable balance (Rp)"), settings.balance, -maxAmount);
    if (section === "pemasukan") fields = `<label class="field"><span class="label">${t("Nama", "Name")}</span><input class="input" name="income-name" required maxlength="60" value="${escape(income.name)}"></label>
      ${numberField("income-amount", t("Jumlah (Rp)", "Amount (Rp)"), income.amount)}
      <div class="form-pair"><label class="field"><span class="label">${t("Masuk berikutnya", "Next payday")}</span><input class="input" name="income-next" type="date" min="${tomorrow}" value="${escape(income.next_on)}" required></label>
      <label class="field"><span class="label">${t("Periode", "Period")}</span><select class="input" name="income-every">
        <option value="monthly" ${income.every === "monthly" ? "selected" : ""}>${t("Bulanan", "Monthly")}</option>
        <option value="weekly" ${income.every === "weekly" ? "selected" : ""}>${t("Mingguan", "Weekly")}</option></select></label></div>`;
    if (section === "batas") fields = numberField("limit", t("Batas belanja periode ini (Rp)", "Spending limit this period (Rp)"), settings.flex_limit);
    if (section === "tagihan") fields = `<div id="bill-rows" class="stack">${settings.obligations.map(b => row(b,tomorrow)).join("")}</div>
      <p class="hint" id="no-bills"${settings.obligations.length ? " hidden" : ""}>${t("Belum ada tagihan atau setoran.", "No bills or deposits yet.")}</p>
      <button type="button" id="add-bill" class="btn secondary">${t("Tambah tagihan atau setoran", "Add a bill or deposit")}</button>`;
    if (section === "tujuan") fields = `<label class="field"><span class="label">${t("Nama tujuan", "Goal name")}</span>
      <input class="input" name="goal-name" required maxlength="60" value="${escape(goal.name)}"></label>
      <div class="form-pair">${numberField("goal-target", t("Target (Rp)", "Target (Rp)"), goal.target || "",1)}
      ${numberField("goal-saved", t("Sudah terkumpul (Rp)", "Already saved (Rp)"), goal.saved)}</div>`;
    page.removeAttribute("aria-busy");
    save.closest(".action-bar").hidden = true;
    const saveLabel = t("Simpan perubahan", "Save changes");
    page.innerHTML = `<section class="card stack" id="${section}" aria-labelledby="local-editor-title">
      <h2 class="h-section" id="local-editor-title" tabindex="-1">${cfg[0]}</h2><p class="hint">${cfg[1]}</p>
      <form class="stack" id="local-budget-form">${fields}
        <p class="hint">${Antive.cloudLinked() ? t("Perubahan tersimpan di akunmu.", "Changes are saved in your account.") : t("Perubahan tersimpan di browser ini saja.", "Changes are saved in this browser only.")}</p>
        <p class="well" role="alert" id="settings-error" hidden></p>
        <div class="local-budget-actions"><button type="submit" class="btn primary" id="local-save" disabled>${saveLabel}</button>
        <a class="btn ghost" id="local-cancel" href="${backUrl}">${t("Batal","Cancel")}</a></div>
      </form></section>`;
    document.getElementById("local-editor-title")?.focus({preventScroll:true});
    const form = document.getElementById("local-budget-form");
    const submit = form.querySelector("#local-save"), alert = form.querySelector("#settings-error");
    const bills = form.querySelector("#bill-rows");
    let pending = false, dirty = false;
    function readPatch() {
      const v = name => form.elements.namedItem(name).value;
      if (section === "saldo") return { balance: Number(v("balance")) };
      if (section === "pemasukan") return { income: { name: v("income-name").trim(), amount: Number(v("income-amount")), next_on: v("income-next"), every: v("income-every") } };
      if (section === "batas") return { flex_limit: Number(v("limit")) };
      if (section === "tujuan") return { goal: { name: v("goal-name").trim(), target: Number(v("goal-target")), saved: Number(v("goal-saved")) } };
      return { obligations: Array.from(bills.children, fieldset => {
        const f = key => fieldset.querySelector('[name="bill-' + key + '"]').value;
        return {id: fieldset.dataset.id || null, name:f("name").trim(), amount:Number(f("amount")), due:f("due"), kind:f("kind"), every:f("every")};
      }) };
    }
    const baseline = JSON.stringify(readPatch());
    const configureDueDates = () => {
      const [year, month, date] = settings.today.split("-").map(Number);
      const lastDayOfMonth = new Date(Date.UTC(year + 10, month, 0)).getUTCDate();
      const lastDay = new Date(Date.UTC(year + 10, month - 1, Math.min(date, lastDayOfMonth))).toISOString().slice(0,10);
      for (const due of form.querySelectorAll('[name="bill-due"]')) due.max = lastDay;
    };
    configureDueDates();
    function refresh() {
      dirty = JSON.stringify(readPatch()) !== baseline;
      submit.disabled = pending || !dirty;
      alert.hidden = true;
      if (bills) form.querySelector("#no-bills").hidden = bills.children.length > 0;
    }
    form.addEventListener("input",refresh);
    form.addEventListener("change",refresh);
    if (bills) {
      const add = form.querySelector("#add-bill");
      add.onclick = () => {
        if (pending) return;
        if (bills.children.length >= 24) {
          alert.textContent = t("Kamu bisa menyimpan maksimal 24 tagihan dan setoran.", "You can save up to 24 bills and deposits."); alert.hidden = false;
          return;
        }
        bills.insertAdjacentHTML("beforeend",row({id:"", name:"", amount:null, due:tomorrow, kind:"bill", every:"once"},tomorrow));
        configureDueDates();
        bills.lastElementChild.querySelector("input").focus();
        refresh();
      };
      bills.onclick = event => {
        const button = event.target.closest("[data-remove-bill]");
        if (!button || pending) return;
        const fieldset = button.closest("fieldset"), next = fieldset.nextElementSibling;
        fieldset.remove();
        (next?.querySelector("input") || add).focus();
        refresh();
      };
    }
    const guardCancel = event => {
      if (pending || (dirty && !window.confirm(t("Buang perubahan yang belum disimpan?", "Discard your unsaved changes?")))) event.preventDefault();
    };
    form.querySelector("#local-cancel").addEventListener("click",guardCancel);
    if (barBack) {
      barBack.href = backUrl;
      barBack.onclick = guardCancel;
    }
    form.onsubmit = async event => {
      event.preventDefault();
      if (pending || !dirty || !form.reportValidity()) return;
      const patch = readPatch();
      const badName = patch.income && !patch.income.name ? form.elements.namedItem("income-name")
        : patch.goal && !patch.goal.name ? form.elements.namedItem("goal-name")
        : patch.obligations?.some(b => !b.name) ? Array.from(bills.querySelectorAll('[name="bill-name"]')).find(f => !f.value.trim()) : null;
      if (badName) {
        alert.textContent = t("Isi nama yang belum terisi.", "Enter the missing name."); alert.hidden = false; badName.focus(); return;
      }
      pending = true; alert.hidden = true;
      const controls = Array.from(form.querySelectorAll("input, select, button"));
      controls.forEach(el => { el.disabled = true; });
      submit.textContent = t("Menyimpan…","Saving…");
      form.setAttribute("aria-busy","true");
      try {
        await api.updateProfile(patch);
        dirty = false;
        location.assign(backUrl);
      } catch (error) {
        pending = false;
        controls.forEach(el => { el.disabled = false; });
        form.removeAttribute("aria-busy");
        submit.textContent = saveLabel;
        const message = error?.message;
        const help = /^Tanggal pemasukan terlalu jauh/.test(message)
          ? t("Pemasukan berikutnya paling jauh satu periode lagi: 7 hari untuk mingguan, satu bulan untuk bulanan.", "The next payday can be at most one period away: 7 days if weekly, one month if monthly.")
          : /^(?:Gunakan tanggal yang valid|Tanggal di luar rentang)/.test(message)
          ? t("Pilih tanggal setelah hari ini dan paling jauh sepuluh tahun ke depan.", "Choose a date after today and no more than ten years ahead.")
          : /^Browser tidak bisa menyimpan/.test(message)
          ? t("Izinkan penyimpanan situs di browser, lalu coba lagi.", "Allow this site to use browser storage and try again.")
          : t("Periksa isianmu lalu coba simpan lagi.", "Check the values and try saving again.");
        alert.textContent = t("Belum tersimpan. Isianmu masih ada.", "Not saved. Your entries are still here.") + " " + help;
        alert.hidden = false;
      }
    };
  }

  async function render() {
    save.disabled = true;
    if (!state.profile) return;
    loading(page);
    try {
      const { settings } = await api.profile();
      const back = document.querySelector(".topbar a[data-back-link]");
      if (fromHome && back) back.href = backUrl;
      const wanted = location.hash.slice(1);
      renderLocalEditor(settings, ["saldo", "pemasukan", "batas", "tagihan", "tujuan"].includes(wanted) ? wanted : "saldo", back);
    } catch (error) { showError(page, error, render); }
  }

  window.addEventListener("hashchange", render);
  render();
})();
