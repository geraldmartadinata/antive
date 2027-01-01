/* Login page, then a short form for the user's own budget. */
(() => {
  const { startBudget, resumeBudget, state, toast, escape, icon } = Antive;
  const cloud = window.AntiveCloud;
  const en = Antive.locale === "en-US";
  const t = (id, english) => en ? english : id;
  const $ = (id) => document.getElementById(id);
  const shift = (days) => { const day = new Date(Antive.today() + "T00:00:00Z"); day.setUTCDate(day.getUTCDate() + days); return day.toISOString().slice(0, 10); };
  const nextMonth = () => {
    const [year, month, day] = Antive.today().split("-").map(Number);
    return new Date(Date.UTC(year, month, Math.min(day, new Date(Date.UTC(year, month + 1, 0)).getUTCDate()))).toISOString().slice(0, 10);
  };

  function show(step) {
    $("step-1").hidden = step !== 1;
    $("step-2").hidden = step !== 2;
    $(step === 1 ? "intro-title" : "setup-title").focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }

  /* ---------- Login ---------- */
  const google = $("google"), guest = $("guest"), hint = $("login-hint");
  google.innerHTML = `${icon("login")} ${t("Masuk dengan Google", "Sign in with Google")}`;
  guest.textContent = t("Coba tanpa akun", "Try without an account");
  $("to-step-1").setAttribute("aria-label", t("Kembali", "Back"));
  const guestNote = t("Tanpa akun, datamu hanya ada di browser ini.", "Without an account, your data stays in this browser only.");
  hint.textContent = guestNote;
  cloud.config().then(({ enabled }) => {
    google.disabled = !enabled;
    // The main button is the one that works.
    google.classList.toggle("primary", enabled); google.classList.toggle("secondary", !enabled);
    guest.classList.toggle("primary", !enabled); guest.classList.toggle("secondary", enabled);
    if (!enabled) hint.textContent = t("Login Google belum aktif. ", "Google sign-in is not switched on yet. ") + guestNote;
  }).catch((error) => { hint.textContent = cloud.message(error); google.disabled = false; });
  google.onclick = async () => {
    google.disabled = true;
    try { await cloud.signIn("beranda.html"); } // leaves this page for Google
    catch (error) { google.disabled = false; toast(cloud.message(error)); }
  };
  const enter = () => { if (resumeBudget()) location.replace("beranda.html"); else { setup(); show(2); } };
  guest.onclick = enter;
  $("to-step-1").onclick = () => show(1);

  /* ---------- Budget ---------- */
  const money = (id, label, help) => `<div class="field"><label for="${id}">${label}</label>
    <input class="input" id="${id}" inputmode="numeric" autocomplete="off" maxlength="17" placeholder="0" aria-describedby="${id}-hint">
    <span class="hint" id="${id}-hint">${help}</span></div>`;
  function setup() {
    const form = $("setup"), linked = cloud.linked();
    $("to-step-1").hidden = linked;
    form.innerHTML = `<div class="stack" style="gap:.5rem">
        <h1 id="setup-title" tabindex="-1" class="serif" style="font-size:30px;line-height:36px;margin:0">${t("Isi anggaranmu", "Set up your budget")}</h1>
        <p class="muted" style="margin:0">${t("Antive memakainya untuk menghitung ruang belanjamu. Angka boleh dibulatkan dan bisa diubah kapan saja.", "Antive uses this to work out your spending room. Round the figures if you like; you can change them any time.")}</p>
        ${linked ? `<p class="small muted" style="margin:0">${t("Masuk sebagai", "Signed in as")} <strong>${escape(cloud.link().email)}</strong> · <a href="akun.html" style="text-decoration:underline">${t("Akun", "Account")}</a></p>` : ""}
      </div>
      <div class="field"><label for="nickname">${t("Nama panggilan (opsional)", "Nickname (optional)")}</label>
        <input class="input" id="nickname" maxlength="30" autocomplete="given-name" value="${escape(state.demoNames.utama || "")}"></div>
      <fieldset class="field" style="border:0;padding:0;margin:0"><legend class="label" style="padding:0;margin-bottom:.5rem">${t("Pemasukan rutin", "Regular income")}</legend>
        <div class="pick" style="display:grid;grid-template-columns:1fr 1fr;gap:.75rem">
          ${[["weekly", "calendar_view_week", t("Mingguan", "Weekly")], ["monthly", "calendar_month", t("Bulanan", "Monthly")]].map(([value, symbol, label]) => `
          <span style="display:contents"><input class="profile-radio" type="radio" name="every" id="every-${value}" value="${value}"${value === "monthly" ? " checked" : ""}>
          <label class="choice" for="every-${value}"><span class="leading" aria-hidden="true">${icon(symbol)}</span><span style="font-weight:600">${label}</span></label></span>`).join("")}
        </div></fieldset>
      ${money("income", t("Jumlah pemasukan (Rp)", "Income amount (Rp)"), t("Gaji, uang saku, atau kiriman tiap periode.", "Salary, allowance or transfer each period."))}
      <div class="field"><label for="payday">${t("Masuk berikutnya", "Next payday")}</label><input class="input" id="payday" type="date" min="${shift(1)}"></div>
      ${money("balance", t("Saldo saat ini (Rp)", "Current balance (Rp)"), t("Uang yang bisa dipakai sampai pemasukan berikutnya.", "Money you can use until your next payday."))}
      ${money("limit", t("Batas belanja keinginan (Rp)", "Limit for wants (Rp)"), t("Paling banyak untuk jajan, hiburan, dan barang yang tidak wajib sampai pemasukan berikutnya.", "The most you want to spend on snacks, fun and non-essentials until your next payday."))}
      <p class="well small" role="alert" id="setup-error" hidden style="margin:0"></p>
      <button class="btn primary block" type="submit" id="finish">${t("Simpan dan mulai", "Save and start")}</button>
      <p class="hint" style="margin:0">${icon("lock")}<span>${linked
        ? t("Disimpan di akunmu. Pengelola database Antive bisa melihatnya. ", "Saved in your account. The people who manage Antive's database can see it. ")
        : t("Disimpan di browser ini saja. ", "Saved in this browser only. ")}${t("Jangan isi nomor rekening, kartu, atau kata sandi.", "Never enter account numbers, card numbers or passwords.")}</span></p>`;
    const limitPayday = () => {
      const weekly = $("every-weekly").checked;
      $("payday").max = weekly ? shift(7) : nextMonth();
    };
    form.querySelectorAll("[name=every]").forEach((radio) => { radio.onchange = limitPayday; });
    limitPayday();
    form.querySelectorAll("[inputmode=numeric]").forEach((field) => { field.oninput = () => {
      const digits = field.value.replace(/\D/g, "").replace(/^0+(?=\d)/, "").slice(0, 13);
      field.value = digits ? Number(digits).toLocaleString(en ? "en-US" : "id-ID") : "";
    }; });
    form.onsubmit = submit;
  }

  async function submit(event) {
    event.preventDefault();
    const button = $("finish"), problem = $("setup-error");
    if (button.disabled) return;
    const amount = (id) => $(id).value === "" ? NaN : Number($(id).value.replace(/\D/g, ""));
    const every = $("every-weekly").checked ? "weekly" : "monthly", payday = $("payday");
    const wrong = (id, text) => { problem.textContent = text; problem.hidden = false; $(id).focus(); };
    problem.hidden = true;
    if (!(amount("income") > 0)) return wrong("income", t("Isi jumlah pemasukanmu.", "Enter your income amount."));
    if (!payday.value || payday.value < payday.min || payday.value > payday.max) return wrong("payday", every === "weekly"
      ? t("Pilih tanggal pemasukan berikutnya, paling jauh 7 hari lagi.", "Choose your next payday, at most 7 days away.")
      : t("Pilih tanggal pemasukan berikutnya, paling jauh satu bulan lagi.", "Choose your next payday, at most one month away."));
    if (!Number.isSafeInteger(amount("balance"))) return wrong("balance", t("Isi saldo saat ini. Tulis 0 kalau kosong.", "Enter your current balance. Type 0 if it is empty."));
    if (!Number.isSafeInteger(amount("limit"))) return wrong("limit", t("Isi batas belanja keinginanmu.", "Enter your limit for wants."));
    button.disabled = true;
    try {
      await startBudget({ balance: amount("balance"), flex_limit: amount("limit"),
        income: { name: t("Pemasukan", "Income"), amount: amount("income"), next_on: payday.value, every } }, $("nickname").value.trim());
      location.replace("beranda.html"); // Back must not return to this step
    } catch (error) {
      button.disabled = false;
      wrong("income", error.message);
    }
  }

  // Signed in already: only the budget is missing.
  if (cloud.linked()) enter();
})();
