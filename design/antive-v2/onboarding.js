(() => {
  const { selectProfile, profileMode, setNickname } = Antive;
  const en = Antive.locale === "en-US";
  const t = (id, english) => en ? english : id;
  const intro = document.getElementById("profile-intro");
  intro.textContent = t("Pilih satu anggaran contoh untuk mencoba cek belanja.", "Choose a sample budget to try a purchase check.");
  profileMode().then((mode) => {
    if (mode !== "browser_demo") return;
    if (Antive.runtime?.()?.capabilities?.local_budget_edit === true) {
      intro.textContent = t(
        "Mulai dari anggaran contoh. Batas belanja, tagihan, dan tujuan tabungan bisa kamu ubah. Pilihan, nama, dan perubahan anggaran hanya tersimpan di browser ini.",
        "Start with a sample budget. You can edit the spending limit, bills and savings goal. Your selection, nickname and budget edits are saved in this browser only.");
      document.getElementById("sample-data-warning").textContent = t(
        "Pakai angka simulasi saja. Jangan masukkan nomor rekening atau kata sandi.",
        "Use sample figures only. Do not enter bank account numbers or passwords.");
    } else {
      intro.textContent = t(
        "Di demo ini, pilihan profil dan nama panggilan hanya tersimpan di browser ini. Anggaran memakai angka contoh dan tidak bisa diubah.",
        "In this demo, your profile choice and nickname stay in this browser. The sample budgets cannot be changed.");
    }
  }).catch(() => {}); // The submit handler retries and shows any connection error.
  // Someone with an account can fetch their data instead of starting over.
  window.AntiveCloud?.config().then(({ enabled }) => {
    if (!enabled) return;
    const account = document.getElementById("have-account");
    if (window.AntiveCloud.linked()) return; // already signed in, only the sample profile is missing
    account.textContent = t("Sudah punya akun? Masuk", "Already have an account? Sign in");
    account.hidden = false;
  }).catch(() => {});
  const first = document.getElementById("step-1");
  const second = document.getElementById("step-2");
  const finish = document.getElementById("finish");
  const status = document.getElementById("onboarding-status");
  const profiles = [...document.querySelectorAll('input[type="radio"][data-profile]')];
  const nicknameField = document.getElementById("nickname");
  const error = document.getElementById("pick-error");
  const back = document.getElementById("to-step-1");

  function show(step) {
    first.hidden = step !== 1;
    second.hidden = step !== 2;
    document.getElementById(step === 1 ? "intro-title" : "pick-title").focus();
    window.scrollTo(0, 0);
  }

  document.getElementById("to-step-2").onclick = () => show(2);
  back.onclick = () => show(1);
  for (const radio of profiles) {
    radio.checked = false;
    radio.addEventListener("change", () => {
      error.hidden = true;
      error.textContent = "";
      status.textContent = "";
    });
  }
  finish.onclick = async () => {
    if (finish.disabled) return;
    const chosen = profiles.find(radio => radio.checked)?.value;
    if (chosen !== "mahasiswa" && chosen !== "pekerja") {
      status.textContent = "";
      error.textContent = t("Pilih uang saku mingguan atau gaji bulanan untuk lanjut.", "Choose a weekly allowance or a monthly salary to continue.");
      error.hidden = false;
      profiles[0]?.focus();
      return;
    }
    const nickname = nicknameField.value.trim();
    const controls = [finish, back, nicknameField, ...profiles];
    for (const control of controls) control.disabled = true;
    status.textContent = "Menyiapkan profil…";
    try {
      await selectProfile(chosen);
      if (nickname) await setNickname(nickname);
      location.replace("beranda.html"); // Back must not return to this step
    } catch (failure) {
      status.textContent = failure.message;
      for (const control of controls) control.disabled = false;
      finish.focus();
    }
  };
})();
