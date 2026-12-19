(() => {
  const { api, state, day, escape, loading, showError, toast } = Antive;
  const page = document.getElementById("page");
  const save = document.getElementById("save");
  const maxAmount = 1e12;

  const numberField = (name, label, value, min = 0) => `<label class="field"><span class="label">${label}</span>
    <input class="input" type="number" inputmode="numeric" name="${name}" min="${min}" max="${maxAmount}"
      step="1" value="${value ?? ""}" required></label>`;
  const row = (bill, tomorrow) => `<fieldset class="bill-editor card stack" data-id="${escape(bill.id)}">
    <legend class="small">Tagihan atau setoran</legend>
    <label class="field"><span class="label">Nama</span><input class="input" name="bill-name" maxlength="60" required value="${escape(bill.name)}"></label>
    <div class="form-pair">${numberField("bill-amount", "Jumlah (Rp)", bill.amount, 1)}
      <label class="field"><span class="label">Jatuh tempo</span><input class="input" name="bill-due" type="date" min="${tomorrow}" value="${bill.due}" required></label></div>
    <div class="form-pair"><label class="field"><span class="label">Jenis</span><select class="input" name="bill-kind">
      <option value="bill" ${bill.kind === "bill" ? "selected" : ""}>Tagihan</option>
      <option value="saving" ${bill.kind === "saving" ? "selected" : ""}>Setoran</option></select></label>
      <label class="field"><span class="label">Jadwal</span><select class="input" name="bill-every">
        ${[["once", "Sekali"], ["weekly", "Mingguan"], ["monthly", "Bulanan"]].map(([value,label]) =>
          `<option value="${value}" ${bill.every === value ? "selected" : ""}>${label}</option>`).join("")}</select></label></div>
    <button type="button" class="btn ghost" data-remove-bill>Hapus baris</button>
  </fieldset>`;

  async function render() {
    save.disabled = true;
    if (!state.profile) return;
    loading(page);
    try {
      const { settings } = await api.profile();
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
          if (leaveAfterSave) { location.href = "profil.html"; return; }
          toast("Angka sudah sesuai dengan yang tersimpan.");
          return;
        }
        save.disabled = true;
        const advanceButton = document.querySelector("#advance-form button");
        advanceButton.disabled = true;
        try {
          await api.updateProfile(changed);
          if (leaveAfterSave) { location.href = "profil.html"; return; }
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
      const back = document.querySelector(".topbar a[aria-label='Kembali']");
      if (back && !back.dataset.guarded) {
        back.dataset.guarded = "true";
        back.addEventListener("click", (event) => {
          if (!document.getElementById("settings-form")) return;
          if (!save.disabled) { event.preventDefault(); Antive.sheet("leave-sheet"); }
        });
      }
      document.getElementById("leave-save").onclick = () => {
        Antive.closeSheet();
        leaveAfterSave = true;
        save.disabled = false;
        form.requestSubmit();
      };
      const anchor = document.getElementById(location.hash.slice(1));
      anchor?.scrollIntoView({ block: "start" });
    } catch (error) { showError(page, error, render); }
  }

  render();
})();
