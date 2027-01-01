(() => {
  const { icon, escape, toast, sheet, closeSheet } = Antive;
  const cloud = window.AntiveCloud;
  const en = Antive.locale === "en-US";
  const t = (id, english) => en ? english : id;
  const page = document.getElementById("page");
  const card = (body) => { page.removeAttribute("aria-busy"); page.innerHTML = `<section class="card stack col-6">${body}</section>`; };
  const title = (text) => `<h2 class="h-section" id="account-title" tabindex="-1">${text}</h2>`;
  const busy = (button, on) => { button.disabled = on; button.setAttribute("aria-busy", String(on)); };

  function failed(error) {
    card(`${title(t("Belum bisa membuka akun", "Your account could not be opened"))}
      <p class="well" role="alert">${escape(cloud.message(error))}</p>
      <button class="btn primary block" type="button" id="retry">${t("Coba lagi", "Try again")}</button>`);
    document.getElementById("retry").onclick = start;
  }

  function signedOut(note = "") {
    const expired = cloud.linked();
    card(`${title(expired ? t("Masuk lagi", "Sign in again") : t("Simpan datamu online", "Save your data online"))}
      ${note ? `<p class="well" role="alert">${escape(note)}</p>` : ""}
      <p class="muted" style="margin:0">${expired
        ? t(`Sesi untuk ${escape(cloud.link().email)} sudah berakhir. Perubahanmu tetap ada di browser ini dan disimpan online setelah kamu masuk lagi.`,
            `Your session for ${escape(cloud.link().email)} has ended. Your changes are still in this browser and will be saved online once you sign in again.`)
        : t("Masuk supaya keputusan, anggaran, dan catatan pengeluaranmu tidak hilang saat data browser dihapus, dan bisa dibuka di perangkat lain. Tanpa masuk, Antive tetap bisa dipakai seperti biasa.",
            "Sign in so your decisions, budget and expenses survive clearing the browser and open on your other devices. Antive works the same without signing in.")}</p>
      <button class="btn primary block" type="button" id="sign-in">${icon("login")} ${t("Lanjutkan dengan Google", "Continue with Google")}</button>
      <p class="hint" style="margin:0">${t("Angka boleh dibulatkan. Jangan masukkan nomor rekening, kartu, atau kata sandi.", "Rounded figures are fine. Never enter account numbers, card numbers or passwords.")}
        <a href="privasi.html" style="text-decoration:underline">${t("Data yang disimpan", "What is saved")}</a></p>`);
    const button = document.getElementById("sign-in");
    button.onclick = async () => {
      busy(button, true);
      try { await cloud.signIn(cloud.takeReturn()); } // leaves this page for Google
      catch (error) { busy(button, false); toast(cloud.message(error)); }
    };
  }

  // This browser holds entries that are not in the account yet: the user decides, nothing is uploaded silently.
  function choose(user, found) {
    const parts = [
      found.records ? t(`${found.records} catatan belanja`, `${found.records} purchase ${found.records === 1 ? "entry" : "entries"}`) : "",
      found.budgets ? t("anggaran", "a budget") : "",
    ].filter(Boolean).join(t(" dan ", " and "));
    card(`${title(t("Data di browser ini", "Data in this browser"))}
      <p style="margin:0">${t(`Kamu masuk sebagai <strong>${escape(user.email)}</strong>. Browser ini menyimpan ${parts}. Mau ditambahkan ke akunmu?`,
        `You are signed in as <strong>${escape(user.email)}</strong>. This browser holds ${parts}. Add it to your account?`)}</p>
      <button class="btn primary block" type="button" data-adopt="merge">${t("Tambahkan ke akunku", "Add to my account")}</button>
      <button class="btn secondary block" type="button" data-adopt="account">${t("Hapus dari browser, pakai data akun", "Remove from browser, use account data")}</button>
      <p class="hint" style="margin:0">${t("Kalau ini perangkat bersama dan datanya bukan milikmu, pilih yang kedua.", "If this is a shared device and the data isn’t yours, choose the second option.")}</p>
      <button class="btn ghost block" type="button" id="cancel">${t("Batal dan keluar", "Cancel and sign out")}</button>`);
    page.querySelectorAll("[data-adopt]").forEach((button) => { button.onclick = async () => {
      page.querySelectorAll("button").forEach((item) => { item.disabled = true; });
      await finish(button.dataset.adopt, user);
    }; });
    document.getElementById("cancel").onclick = async () => {
      try { await cloud.leave(); signedOut(); } catch (error) { failed(error); }
    };
  }

  async function finish(choice, user) {
    try {
      const result = await cloud.adopt(choice);
      if (result.state === "signin") return signedOut();
      const back = cloud.takeReturn();
      if (back) return location.replace(back === "beranda.html" && !Antive.state.profile ? "onboarding.html" : back);
      signedIn(user, result);
    } catch (error) { failed(error); }
  }

  const when = (value) => new Intl.DateTimeFormat(en ? "en-GB" : "id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(value));
  function statusText(result) {
    const waiting = cloud.unsaved(), synced = cloud.link()?.synced_at;
    if (result.refused) return t(`${result.refused} catatan tidak diterima penyimpanan online dan hanya ada di browser ini.`, `${result.refused} ${result.refused === 1 ? "entry was" : "entries were"} not accepted online and only exist in this browser.`);
    if (result.state === "saved") return t(`Semua tersimpan online. Terakhir: ${when(synced)}.`, `Everything is saved online. Last saved: ${when(synced)}.`);
    if (result.state === "saving") return t("Menyimpan…", "Saving…");
    const reason = result.state === "error" ? t("Penyimpanan online sedang bermasalah.", "Online storage has a problem.") : t("Belum terhubung ke penyimpanan online.", "Not connected to online storage.");
    return reason + " " + (waiting ? t(`${waiting} perubahan menunggu dan aman di browser ini.`, `${waiting} ${waiting === 1 ? "change is" : "changes are"} waiting, safe in this browser.`)
      : t("Datamu di browser ini tetap bisa dipakai.", "The data in this browser still works."));
  }

  function signedIn(user, result) {
    const ready = Boolean(Antive.state.profile);
    card(`${title(t("Akunmu", "Your account"))}
      <div class="hstack" style="gap:1rem"><span class="avatar" style="width:48px;height:48px">${icon("person")}</span>
        <span style="flex:1;min-width:0;overflow-wrap:anywhere"><strong>${escape(user.email)}</strong></span></div>
      <p class="well" role="status" id="cloud-status" style="margin:0"></p>
      <a class="btn primary block" id="continue" href="${ready ? "beranda.html" : "onboarding.html"}">${ready ? t("Buka Antive", "Open Antive") : t("Isi anggaranmu", "Set up your budget")}</a>
      <button class="btn secondary block" type="button" id="sync">${t("Simpan sekarang", "Save now")}</button>
`);
    const row = (id, symbol, label, sub, danger = "") => `<li><button class="row" id="${id}" type="button" style="width:100%;border-left:0;border-right:0;border-bottom:0;background:none;text-align:left;cursor:pointer;font:inherit;color:inherit">
      <span class="leading"${danger && ' style="color:var(--rose)"'}>${icon(symbol)}</span><span class="grow"><span class="title" style="display:block${danger && ";color:var(--rose)"}">${label}</span><span class="sub">${sub}</span></span></button></li>`;
    page.insertAdjacentHTML("beforeend", `<section class="stack col-6" aria-labelledby="manage"><h2 class="h-section" id="manage">${t("Kelola akun", "Manage account")}</h2>
      <ul class="list card flush">
        ${row("switch-account", "switch_account", t("Ganti akun", "Change account"), t("Keluar, lalu pilih akun Google lain", "Sign out, then pick another Google account"))}
        ${row("sign-out", "logout", t("Keluar", "Log out"), t("Datamu tetap tersimpan di akun", "Your data stays in your account"))}
        ${row("delete-account", "person_remove", t("Hapus akun", "Delete account"), t("Akun dan semua datanya dihapus permanen", "Permanently deletes the account and all its data"), "danger")}
      </ul></section>`);
    const status = document.getElementById("cloud-status");
    status.textContent = statusText(result);
    const save = document.getElementById("sync");
    save.onclick = async () => {
      busy(save, true); status.textContent = statusText({ state: "saving" });
      const next = await cloud.sync();
      if (next.state === "signin") return signedOut();
      status.textContent = statusText(next); busy(save, false);
    };
    document.getElementById("sign-out").onclick = () => askSignOut(false);
    document.getElementById("switch-account").onclick = () => askSignOut(false, true);
    document.getElementById("delete-account").onclick = askDelete;
    if (wanted === "#keluar") { wanted = ""; askSignOut(false); }
  }

  function askDelete() {
    const word = t("HAPUS", "DELETE");
    const input = document.getElementById("remove-word"), confirm = document.getElementById("remove-confirm");
    document.getElementById("remove-title").textContent = t("Hapus akun?", "Delete your account?");
    document.getElementById("remove-text").textContent = t(
      "Nama panggilan, anggaran, keputusan, dan pengeluaranmu dihapus dari akun dan browser ini. Perangkat lain yang sudah masuk bisa masih menyimpan salinannya, jadi keluar dulu di sana. Di Keinginan Bareng, jumlah yang sudah kamu catat tetap ada tanpa namamu. Ini tidak bisa dibatalkan.",
      "Your nickname, budgets, decisions and expenses are deleted from the account and this browser. Other devices where you signed in may keep a copy, so log out there first. In Shared wishes, amounts you logged stay without your name. This cannot be undone.");
    document.getElementById("remove-label").textContent = t(`Ketik ${word} untuk melanjutkan`, `Type ${word} to continue`);
    confirm.textContent = t("Hapus akun selamanya", "Delete account forever");
    document.getElementById("remove-cancel").textContent = t("Batal", "Cancel");
    input.value = ""; confirm.disabled = true;
    input.oninput = () => { confirm.disabled = input.value.trim().toUpperCase() !== word; };
    confirm.onclick = async () => {
      busy(confirm, true); input.disabled = true;
      try { await cloud.deleteAccount(); location.replace("onboarding.html"); }
      catch (error) { closeSheet(); toast(cloud.message(error)); }
      input.disabled = false;
    };
    sheet("remove-sheet");
  }

  function askSignOut(force, change = false) {
    const waiting = cloud.unsaved();
    document.getElementById("signout-title").textContent = force ? t("Keluar tanpa menyimpan?", "Log out without saving?")
      : change ? t("Ganti akun?", "Change account?") : t("Keluar dari akun?", "Log out?");
    document.getElementById("signout-text").textContent = force
      ? t(`${waiting} perubahan belum tersimpan online dan akan hilang kalau kamu keluar sekarang.`, `${waiting} ${waiting === 1 ? "change is" : "changes are"} not saved online and will be lost if you log out now.`)
      : t("Datamu tetap aman di akun dan dihapus dari browser ini. Masuk lagi untuk membukanya.", "Your data stays safe in your account and is removed from this browser. Sign in again to open it.");
    const confirm = document.getElementById("signout-confirm");
    confirm.textContent = force ? t("Keluar dan buang perubahan", "Log out and discard changes")
      : change ? t("Keluar dan pilih akun", "Log out and choose account") : t("Keluar", "Log out");
    document.getElementById("signout-cancel").textContent = t("Batal", "Cancel");
    busy(confirm, false);
    confirm.onclick = async () => {
      busy(confirm, true);
      try {
        await cloud.signOut({ force });
        if (!change) return location.replace("onboarding.html");
        closeSheet(); signedOut();
        await cloud.signIn();
      } catch (error) {
        if (error.code === "unsaved") return askSignOut(true, change);
        closeSheet(); toast(cloud.message(error));
      }
    };
    sheet("signout-sheet");
  }

  let wanted = location.hash;
  window.addEventListener("pageshow", (event) => { if (event.persisted) location.reload(); });
  async function start() {
    page.setAttribute("aria-busy", "true");
    page.innerHTML = `<p class="muted" role="status">${t("Membuka akun…", "Opening your account…")}</p>`;
    // Google or Supabase reports a refused sign-in in the address.
    const query = new URLSearchParams(location.search + "&" + location.hash.slice(1));
    const refused = query.get("error");
    try {
      if (!(await cloud.config()).enabled) {
        card(`${title(t("Akun belum tersedia", "Accounts are not available yet"))}<p class="muted" style="margin:0">${t("Datamu tersimpan di browser ini.", "Your data is saved in this browser.")}</p>
          <a class="btn secondary block" href="pengaturan-aplikasi.html#h-data">${t("Unduh atau hapus data", "Download or delete data")}</a>`);
        return;
      }
      const active = await cloud.session();
      if (location.search || location.hash) history.replaceState(null, "", "akun.html");
      if (!active) {
        signedOut(refused === "access_denied" ? t("Masuk dibatalkan.", "Sign-in was cancelled.")
          : refused || query.get("code") ? t("Masuk tidak berhasil. Coba sekali lagi.", "Sign-in did not work. Please try once more.") : "");
        return;
      }
      const found = cloud.pendingChoice(active.user);
      if (found) choose(active.user, found); else await finish("merge", active.user);
    } catch (error) { failed(error); }
  }
  start();
})();
