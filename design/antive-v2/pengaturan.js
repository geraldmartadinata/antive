(() => {
  const { api, state, day, escape, loading, showError, toast } = Antive;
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
      batas: [t("Ruang belanja", "Spending room"), t("Atur batas belanja periode ini. Sisa yang bisa dibelanjakan dihitung dari batas, saldo, dan kewajibanmu.", "Set a limit for this period. Your available spending room is calculated from that limit, your balance and upcoming commitments.")],
      tagihan: [t("Tagihan dan setoran", "Bills and deposits"), t("Tambahkan pengeluaran terjadwal. Beranda menampilkan yang jatuh tempo sebelum pemasukan berikutnya.", "Add scheduled bills and deposits. Home shows those due before your next income.")],
      tujuan: [t("Tujuan tabungan", "Savings goal"), t("Atur target dan jumlah yang sudah terkumpul untuk melihat kemajuanmu di Beranda.", "Set a target and the amount already saved to track your progress on Home.")]
    }[section];
    let fields;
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
        <p class="hint">${Antive.cloudLinked() ? t("Angka ini untuk simulasi. Perubahan tersimpan untuk profil ini di akunmu.", "These are simulation figures. Changes are saved for this profile in your account.")
          : t("Angka ini untuk simulasi. Perubahan hanya tersimpan untuk profil ini di browser ini.", "These are simulation figures. Changes are saved for this profile in this browser only.")}</p>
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
      const badName = patch.goal && !patch.goal.name ? form.elements.namedItem("goal-name")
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
        const help = /^(?:Gunakan tanggal yang valid|Tanggal di luar rentang)/.test(message)
          ? t("Pilih tanggal valid setelah hari simulasi dan paling jauh sepuluh tahun ke depan.", "Choose a valid date after the demo date and no more than ten years ahead.")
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
      const [{ settings }, mode] = await Promise.all([api.profile(), Antive.profileMode()]);
      const back = document.querySelector(".topbar a[data-back-link]");
      if (fromHome && back) back.href = backUrl;
      if (mode === "browser_demo") {
        const section = location.hash.slice(1);
        if (Antive.runtime?.()?.capabilities?.local_budget_edit === true && ["batas", "tagihan", "tujuan"].includes(section)) {
          renderLocalEditor(settings, section, back);
          return;
        }
        save.closest(".action-bar").hidden = true;
        page.removeAttribute("aria-busy");
        const amount = Antive.rupiah;
        const heading = section === "tagihan" ? t("Tagihan dan setoran", "Bills and deposits")
          : section === "tujuan" ? t("Tujuan tabungan", "Savings goal") : t("Anggaran contoh", "Sample budget");
        const rows = section === "tagihan" ? settings.obligations.map(b => [
          b.name, amount(b.amount) + " · " + day(b.due)
        ]) : section === "tujuan" ? (settings.goal ? [
          [t("Nama tujuan", "Goal name"), settings.goal.name],
          [t("Sudah terkumpul", "Already saved"), amount(settings.goal.saved)],
          [t("Target", "Target"), amount(settings.goal.target)]
        ] : []) : [
          [t("Batas belanja", "Spending limit"), amount(settings.flex_limit)],
          [t("Pemasukan berikutnya", "Next income"), amount(settings.income.amount) + " · " + day(settings.income.next_on)]
        ];
        const empty = section === "tujuan" ? t("Belum ada tujuan tabungan.", "No savings goal yet.")
          : t("Belum ada tagihan atau setoran.", "No bills or deposits yet.");
        page.innerHTML = `<section class="card stack"><h2 class="h-section" id="demo-budget-title" tabindex="-1">${heading}</h2>
          <p>${t("Angka ini hanya contoh dan tidak dapat diubah di mode demo.", "These sample figures cannot be changed in demo mode.")}</p>
          ${rows.length ? `<dl class="plain-list">${rows.map(([label,value]) => `<div class="between"><dt>${escape(label)}</dt><dd>${escape(value)}</dd></div>`).join("")}</dl>` : `<p class="hint">${empty}</p>`}
          <a class="btn secondary" href="${backUrl}">${fromHome ? t("Kembali ke Beranda", "Back to Home") : t("Kembali ke Profil", "Back to Profile")}</a></section>`;
        if (fromHome) document.getElementById("demo-budget-title").focus({preventScroll:true});
        return;
      }
      const tomorrow = new Date(Date.parse(settings.today) + 86400000).toISOString().slice(0, 10);
      const baseGoal = settings.goal || { name: "", saved: 0, target: 0 };
      const cleanBills = (bills) => bills.map(({ id, name, due, amount, kind, every }) =>
        ({ id, name, due, amount, kind, every }));
      const cleanIncome = ({ name, amount, next_on, every }) => ({ name, amount, next_on, every });
      const baseline = {
        balance: settings.balance, flex_limit: settings.flex_limit, income: cleanIncome(settings.income),
        obligations: cleanBills(settings.obligations), goal: settings.goal,
      };

      page.removeAttribute("aria-busy");
      page.innerHTML = `<form class="stack" id="settings-form">
        <p class="hint">Angka ini dipakai untuk menghitung ulang ruang belanja dan rencana yang tersimpan.</p>
        <section class="card stack" id="saldo"><h2 class="h-section">Saldo</h2>${numberField("balance", "Saldo yang bisa dipakai (Rp)", settings.balance, -maxAmount)}</section>
        <section class="card stack" id="pemasukan">
          <h2 class="h-section">Pemasukan</h2>
          <label class="field"><span class="label">Nama</span><input class="input" name="income-name" required maxlength="60" value="${escape(settings.income.name)}"></label>
          ${numberField("income-amount", "Jumlah (Rp)", settings.income.amount)}
          <div class="form-pair">
            <label class="field"><span class="label">Masuk berikutnya</span><input class="input" name="income-next" type="date" value="${settings.income.next_on}" min="${tomorrow}" required></label>
            <label class="field"><span class="label">Periode</span><select class="input" name="income-every">
              <option value="monthly" ${settings.income.every === "monthly" ? "selected" : ""}>Bulanan</option>
              <option value="weekly" ${settings.income.every === "weekly" ? "selected" : ""}>Mingguan</option>
            </select></label>
          </div>
        </section>
        <section class="card stack" id="tagihan"><h2 class="h-section">Tagihan dan setoran</h2>
          <div id="bill-rows" class="stack">${settings.obligations.map((bill) => row(bill, tomorrow)).join("")}</div>
          <button type="button" class="btn secondary" id="add-bill">Tambah tagihan atau setoran</button>
        </section>
        <section class="card stack" id="batas"><h2 class="h-section">Batas belanja</h2>${numberField("limit", "Batas belanja fleksibel (Rp)", settings.flex_limit)}
          <p class="hint warn" id="limit-warn" hidden><span class="icon">warning</span><span>Batas ini lebih besar dari pemasukanmu, jadi ruang belanja akan dibatasi oleh saldo.</span></p></section>
        <section class="card stack" id="tujuan"><h2 class="h-section">Tujuan tabungan</h2>
          <label class="field"><span class="label">Nama tujuan</span><input class="input" name="goal-name" maxlength="60" value="${escape(baseGoal.name)}"></label>
          <div class="form-pair">${numberField("goal-saved", "Dana tercatat (Rp)", baseGoal.saved)}
            ${numberField("goal-target", "Target (Rp)", baseGoal.target)}</div>
          <p class="hint warn" id="goal-warn" hidden><span class="icon">celebration</span><span>Dana tercatat sudah mencapai target. Mau naikkan targetnya?</span></p>
        </section>
        <p class="well" role="alert" id="settings-error" hidden></p>
      </form>
      <section class="card stack" id="tanggal-demo"><h2 class="h-section">Tanggal demo</h2>
        <p class="hint">Hari ini ${day(settings.today)}. Majukan tanggal untuk menghitung pemasukan, tagihan, dan rencana yang sudah siap dicek ulang.</p>
        <form id="advance-form" class="stack">
          <label class="field"><span class="label">Majukan ke</span><input class="input" name="to" type="date" required min="${tomorrow}" value="${settings.income.next_on}"></label>
          <button type="submit" class="btn secondary">Majukan tanggal</button>
        </form>
      </section>`;

      const form = document.getElementById("settings-form");
      const bills = document.getElementById("bill-rows");
      const formError = document.getElementById("settings-error");
      const errorMessage = (message) => {
        formError.hidden = false;
        formError.textContent = message;
        formError.scrollIntoView({ block: "nearest" });
      };
      let dirty = false;
      let leaveAfterSave = false;
      const value = (name) => Number(form.elements[name]?.value || 0);
      // Save only after a change, and flag values that don't add up (error prevention).
      const refresh = () => {
        save.disabled = !dirty;
        save.textContent = dirty ? "Simpan perubahan" : "Tidak ada perubahan";
        document.getElementById("limit-warn").hidden = value("limit") <= value("income-amount");
        document.getElementById("goal-warn").hidden = !(value("goal-target") > 0 && value("goal-saved") >= value("goal-target"));
      };
      form.oninput = () => { dirty = true; refresh(); };
      document.getElementById("add-bill").onclick = () => {
        bills.insertAdjacentHTML("beforeend", row({ id: "", name: "", amount: null, kind: "bill", due: tomorrow, every: "once" }, tomorrow));
        bills.lastElementChild.querySelector("input").focus();
        dirty = true;
        refresh();
      };
      bills.onclick = (event) => {
        const remove = event.target.closest("[data-remove-bill]");
        if (!remove) return;
        const fieldset = remove.closest("fieldset");
        const next = fieldset.nextElementSibling;
        fieldset.remove();
        (next?.querySelector("input") || document.getElementById("add-bill")).focus();
        dirty = true;
        refresh();
      };

      form.onsubmit = async (event) => {
        event.preventDefault();
        if (save.disabled) return;
        formError.hidden = true;
        const data = new FormData(form);
        const income = {
          name: data.get("income-name").trim(), amount: Number(data.get("income-amount")),
          next_on: data.get("income-next"), every: data.get("income-every"),
        };
        const goal = { name: data.get("goal-name").trim(), saved: Number(data.get("goal-saved")), target: Number(data.get("goal-target")) };
        const obligations = [...bills.children].map((element) => {
          const field = (name) => element.querySelector(`[name="bill-${name}"]`).value;
          return {
            id: element.dataset.id || null, name: field("name").trim(), due: field("due"),
            amount: Number(field("amount")), kind: field("kind"), every: field("every"),
          };
        });
        if (!income.name || obligations.some((bill) => !bill.name)) return errorMessage("Isi nama pemasukan dan setiap tagihan.");
        const hasGoal = Boolean(goal.name || goal.saved || goal.target || settings.goal);
        if (hasGoal && (!goal.name || goal.target < 1)) return errorMessage("Isi nama tujuan dan target tabungan yang lebih dari nol.");
        const next = { balance: Number(data.get("balance")), flex_limit: Number(data.get("limit")),
          income, obligations, goal: hasGoal ? goal : null };
        const changed = Object.fromEntries(Object.entries(next).filter(([key, value]) =>
          JSON.stringify(value) !== JSON.stringify(baseline[key])));
        if (!Object.keys(changed).length) {
          dirty = false;
          refresh();
          if (leaveAfterSave || fromHome) { location.href = backUrl; return; }
          toast("Angka sudah sesuai dengan yang tersimpan.");
          return;
        }
        save.disabled = true;
        const advanceButton = document.querySelector("#advance-form button");
        advanceButton.disabled = true;
        try {
          await api.updateProfile(changed);
          if (leaveAfterSave || fromHome) { location.href = backUrl; return; }
          await render();
          toast("Pengaturan tersimpan.");
        } catch (error) {
          leaveAfterSave = false;
          errorMessage(error.message);
          save.disabled = false;
          advanceButton.disabled = false;
        }
      };

      document.getElementById("advance-form").onsubmit = async (event) => {
        event.preventDefault();
        if (dirty) {
          toast("Simpan perubahan pengaturan sebelum memajukan tanggal.");
          return;
        }
        const button = event.currentTarget.querySelector("button");
        button.disabled = true;
        save.disabled = true;
        try {
          await api.advance(new FormData(event.currentTarget).get("to"));
          await render();
          toast("Tanggal demo diperbarui.");
        } catch (error) {
          toast(error.message);
          button.disabled = false;
          save.disabled = false;
        }
      };

      refresh();
      // Leaving with unsaved changes asks first.
      if (back && !back.dataset.guarded) {
        back.dataset.guarded = "true";
        back.addEventListener("click", (event) => {
          if (!document.getElementById("settings-form")) return;
          if (!save.disabled) { event.preventDefault(); Antive.sheet("leave-sheet"); }
        });
      }
      document.querySelector("#leave-sheet a").href = backUrl;
      document.getElementById("leave-save").onclick = () => {
        Antive.closeSheet();
        leaveAfterSave = true;
        save.disabled = false;
        form.requestSubmit();
      };
      const anchor = document.getElementById(location.hash.slice(1));
      anchor?.scrollIntoView({ block: "start" });
      if (fromHome) {
        const title = anchor?.querySelector("h2");
        if (title) { title.tabIndex = -1; title.focus({preventScroll:true}); }
      }
    } catch (error) { showError(page, error, render); }
  }

  render();
})();
