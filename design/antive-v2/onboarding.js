(() => {
  const { selectProfile, profileMode, setNickname } = Antive;
  profileMode().then((mode) => {
    if (mode === "browser_demo") document.getElementById("profile-intro").textContent =
      "Di demo ini, pilihan profil dan nama panggilan hanya tersimpan di browser ini. Anggaran memakai angka contoh dan tidak bisa diubah.";
  }).catch(() => {}); // The submit handler retries and shows any connection error.
  const first = document.getElementById("step-1");
  const second = document.getElementById("step-2");
  const finish = document.getElementById("finish");
  const status = document.getElementById("onboarding-status");
  const profiles = [...document.querySelectorAll("[data-profile]")];
  let chosen = "pekerja";

  function show(step) {
    first.hidden = step !== 1;
    second.hidden = step !== 2;
    document.getElementById(step === 1 ? "intro-title" : "pick-title").focus();
    window.scrollTo(0, 0);
  }

  document.getElementById("to-step-2").onclick = () => show(2);
  document.getElementById("to-step-1").onclick = () => show(1);
  for (const button of profiles) {
    button.onclick = () => {
      chosen = button.dataset.profile;
      for (const choice of profiles) choice.setAttribute("aria-pressed", String(choice === button));
    };
  }
  finish.onclick = async () => {
    for (const button of [finish, ...profiles]) button.disabled = true;
    status.textContent = "Menyiapkan profil…";
    try {
      await selectProfile(chosen);
      const nickname = document.getElementById("nickname").value.trim();
      if (nickname) await setNickname(nickname);
      location.href = "beranda.html";
    } catch (error) {
      status.textContent = error.message;
      for (const button of [finish, ...profiles]) button.disabled = false;
    }
  };
})();
