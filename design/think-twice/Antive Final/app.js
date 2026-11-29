/* Shared navigation for the Antive HTML prototype. */
(function () {
  "use strict";

  const DEADLINE_KEY = "antive-cooling-deadline";
  const DAY_MS = 24 * 60 * 60 * 1000;
  const currentFile = decodeURIComponent(location.pathname.split("/").pop() || "").toLowerCase();

  const destinations = {
    "dashboard-overview": "Beranda.html",
    beranda: "Beranda.html",
    "cek-belanja": "Cek_belanja.html",
    "cek-beli": "Cek_belanja.html",
    "evaluasi-dampak": "Evaluasi.html",
    "evaluasi-insight": "Analysis.html",
    "insight-evaluasi": "Analysis.html",
    "riwayat-insight": "Riwayat.html",
    riwayat: "Riwayat.html",
    wishlist: "Wishlist.html",
    "wishlist-jeda-berpikir": "Wishlist.html",
    "profil-dan-pengaturan": "Profile.html",
    "pengaturan-profil-finansial": "Financial_settings.html",
  };

  function go(file) {
    if (file) location.href = file;
  }

  function updateCoolingTimer() {
    const node = document.getElementById("countdown-timer");
    if (!node) return;

    const deadline = Number(localStorage.getItem(DEADLINE_KEY));
    if (!deadline) return;
    const seconds = Math.max(0, Math.floor((deadline - Date.now()) / 1000));
    const pad = (value) => String(value).padStart(2, "0");
    node.textContent = `${pad(Math.floor(seconds / 3600))} : ${pad(Math.floor((seconds % 3600) / 60))} : ${pad(seconds % 60)}`;

    if (seconds === 0) {
      localStorage.removeItem(DEADLINE_KEY);
      go("Cooling_off_done.html");
    }
  }

  document.addEventListener("click", function (event) {
    const target = event.target instanceof Element ? event.target : null;
    const action = target && target.closest("a, button");
    if (!action) return;

    const path = action.getAttribute("data-path");
    if (path && destinations[path]) {
      event.preventDefault();
      event.stopImmediatePropagation();
      go(destinations[path]);
      return;
    }

    const label = (action.innerText || action.textContent || "").trim().toLowerCase();

    if (currentFile === "onboarding_1.html" && action.tagName === "BUTTON") {
      if (label.includes("lewati")) {
        event.preventDefault(); event.stopImmediatePropagation(); go("Beranda.html");
      } else if (label.includes("mulai petakan")) {
        event.preventDefault(); event.stopImmediatePropagation(); go("Onboarding_2.html");
      }
      return;
    }

    if (currentFile === "onboarding_2.html" && label.includes("simpan & lanjut")) {
      event.preventDefault(); event.stopImmediatePropagation(); go("Onboarding_3.html");
      return;
    }

    if (currentFile === "profile.html" && action.closest("a") && action.closest("a").parentElement?.innerText.toLowerCase().includes("parameter finansial")) {
      event.preventDefault(); event.stopImmediatePropagation(); go("Financial_settings.html");
      return;
    }

    if (currentFile === "evaluasi.html" && action.tagName === "BUTTON") {
      if (label.includes("tunda 24 jam")) {
        event.preventDefault(); event.stopImmediatePropagation(); go("Cooling_off.html");
      } else if (label.includes("wishlist")) {
        event.preventDefault(); event.stopImmediatePropagation(); go("Wishlist.html");
      }
      return;
    }

    if (currentFile === "cooling_off.html" && label.includes("kunci jeda")) {
      event.preventDefault(); event.stopImmediatePropagation();
      localStorage.setItem(DEADLINE_KEY, String(Date.now() + DAY_MS));
      updateCoolingTimer();
    }
  }, true);

  updateCoolingTimer();
  window.setInterval(updateCoolingTimer, 1000);
})();
