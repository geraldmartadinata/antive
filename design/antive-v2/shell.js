(() => {
  "use strict";

  const storageKey = "antive-v2-live";
  const draftKey = "antive-v2-confirmed";
  const modes = ["auto", "phone", "desktop"];
  const templates = { pekerja: "Pekerja muda", mahasiswa: "Mahasiswa" };
  const tabs = [
    ["beranda", "Beranda", "home"],
    ["cek", "Cek", "add_circle"],
    ["ditunda", "Ditunda", "hourglass_top"],
    ["riwayat", "Riwayat", "history"],
  ];
  const wordmark = '<span class="wordmark"><img src="antive-wordmark.png" alt="Antive" width="176" height="176"></span>';

  function read(storage, key) {
    try { return JSON.parse(window[storage].getItem(key) || "null"); }
    catch { return null; }
  }

  function write(storage, key, data) {
    try { window[storage].setItem(key, JSON.stringify(data)); }
    catch { return false; }
    return true;
  }

  const legacy = read("localStorage", "antive-v2");
  const saved = read("localStorage", storageKey);
  const legacyProfile = legacy?.onboarded && Object.hasOwn(templates, legacy.profile)
    ? legacy.profile : null;
  const state = {
    profile: saved?.profile ?? legacyProfile,
    profiles: saved?.profiles ?? (legacyProfile ? { [legacyProfile]: legacyProfile } : {}),
    layout: modes.includes(saved?.layout) ? saved.layout : "auto",
  };
  const save = () => write("localStorage", storageKey, state);

  /* App preferences (Pengaturan aplikasi). Kept in this browser; the backend stores money data only. */
  const settingsKey = "antive-v2-settings";
  const settingDefaults = {
    notifyAsked: false, notifyPaused: false, notifyBills: true, notifyIncome: true, notifyWeekly: false, reminderTime: "19:00",
    defaultWait: "3", showQuestion: true, showIncomeDays: true, textSize: "normal", hideAmounts: false, appLock: false,
  };
  const settings = { ...settingDefaults, ...(read("localStorage", settingsKey) || {}) };
  const saveSettings = () => write("localStorage", settingsKey, settings);
  function applySettings() {
    document.documentElement.classList.toggle("text-large", settings.textSize === "large");
    document.body.classList.toggle("hide-amounts", Boolean(settings.hideAmounts));
  }
  const rupiah = (value) => "Rp" + Number(value).toLocaleString("id-ID");
  const numeric = (value) => Number(value).toLocaleString("id-ID");
  const escape = (value) => String(value ?? "").replace(/[&<>"']/g,
    (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[character]);
  const icon = (name, style = "") => `<span class="icon ${style}" aria-hidden="true">${name}</span>`;
  const day = (value) => value ? new Intl.DateTimeFormat("id-ID", {
    day: "numeric", month: "short", year: "numeric", timeZone: "UTC",
  }).format(new Date(value + 'T00:00:00Z')) : "Belum ditentukan";
  const daysBetween = (start, end) => Math.round((Date.parse(end) - Date.parse(start)) / 86400000);

  class ApiError extends Error {
    constructor(status) {
      const messages = {
        404: "Data ini sudah tidak tersedia. Buka ulang halaman atau pilih profil contoh.",
        409: "Data sudah berubah. Periksa kembali sebelum melanjutkan.",
        422: "Periksa nominal, tanggal, dan isian wajib.",
      };
      super(messages[status] || "Antive gagal memuat data. Coba lagi.");
      this.status = status;
    }
  }

  async function request(path, method = "GET", payload) {
    let response;
    try {
      response = await fetch(path, {
        method,
        ...(payload === undefined ? {} : {
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }),
        signal: AbortSignal.timeout(8000),
      });
    } catch {
      throw new Error("Koneksi ke server terputus. Coba lagi.");
    }
    if (!response.ok) throw new ApiError(response.status);
    return response.status === 204 ? null : response.json();
  }

  const profilePath = () => "/profiles/" + encodeURIComponent(state.profile);
  const api = {
    profile: () => request(profilePath()),
    updateProfile: (settings) => request(profilePath(), "PATCH", settings),
    advance: (to) => request(profilePath() + "/advance", "POST", { to }),
    preview: (text) => request(profilePath() + "/parse", "POST", { text }),
    checks: () => request(profilePath() + "/checks"),
    check: (id) => request(profilePath() + "/checks/" + encodeURIComponent(id)),
    evaluate: (draft) => request(profilePath() + "/checks/evaluate", "POST", draft),
    saveCheck: (draft, requestId) => request(profilePath() + "/checks", "POST", { ...draft, request_id: requestId }),
    decide: (id, decision) => request(profilePath() + "/checks/" + encodeURIComponent(id) + "/decision", "POST", decision),
    guidance: (signals) => request("/guidance", "POST", signals),
    expenses: () => request(profilePath() + "/expenses"),
    logExpense: (expense) => request(profilePath() + "/expenses", "POST", expense),
    reset: () => request(profilePath() + "/reset", "POST"),
  };

  async function selectProfile(template) {
    if (!Object.hasOwn(templates, template)) throw new Error("Pilih profil contoh.");
    let id = state.profiles[template];
    if (!id) {
      id = template + "-" + crypto.randomUUID().replaceAll("-", "").slice(0, 25);
      state.profiles[template] = id;
      save();
    }
    const path = "/profiles/" + encodeURIComponent(id);
    try {
      await request(path);
    } catch (error) {
      if (error.status !== 404) throw error;
      try {
        await request("/profiles", "POST", { id, template });
      } catch (creationError) {
        if (creationError.status !== 409) throw creationError;
        await request(path);
      }
    }
    state.profile = id;
    save();
  }

  function saveDraft(purchase) {
    const savedDraft = write("sessionStorage", draftKey, {
      profile: state.profile, purchase, requestId: crypto.randomUUID(),
    });
    if (!savedDraft) throw new Error("Browser tidak bisa menyimpan isian untuk halaman Hasil.");
  }

  function draft() {
    const current = read("sessionStorage", draftKey);
    return current?.profile === state.profile ? current : null;
  }

  const resultLink = (id) => `hasil.html?check=${encodeURIComponent(id)}&profile=${encodeURIComponent(state.profile)}`;

  function setLayout(value) {
    state.layout = modes.includes(value) ? value : "auto";
    document.documentElement.dataset.layout = state.layout;
    save();
  }

  function header() {
    const { title, back } = document.body.dataset;
    const flow = document.body.classList.contains("flow");
    const bar = document.createElement("header");
    bar.className = "topbar";
    bar.innerHTML = `
      ${back ? `<a class="icon-btn" href="${escape(back)}" aria-label="Kembali">${icon("arrow_back")}</a>` : ""}
      ${title ? `<h1>${escape(title)}</h1>` : `<a class="brand" href="beranda.html">${wordmark}</a>`}
      ${!title && !flow ? `<label class="layout-picker"><span class="sr-only">Tampilan demo</span>
        <select><option value="auto">Otomatis</option><option value="phone">Ponsel</option><option value="desktop">Desktop</option></select></label>` : ""}
      ${flow ? `<a class="icon-btn" href="beranda.html" aria-label="Tutup dan kembali ke Beranda">${icon("close")}</a>`
        : `<a class="icon-btn" href="profil.html" aria-label="Profil dan pengaturan">${icon("account_circle")}</a>`}`;
    document.querySelector(".app").prepend(bar);
    const layout = bar.querySelector("select");
    if (layout) {
      layout.value = state.layout;
      layout.addEventListener("change", () => setLayout(layout.value));
    }
    window.addEventListener("scroll", () => bar.classList.toggle("scrolled", scrollY > 4), { passive: true });
  }

  function tabbar() {
    if (document.body.classList.contains("flow")) return;
    const active = document.body.dataset.tab;
    const nav = document.createElement("nav");
    nav.className = "tabbar";
    nav.setAttribute("aria-label", "Menu utama");
    nav.innerHTML = tabs.map(([id, label, symbol]) => `
      <a class="tab" href="${id}.html" ${id === active ? 'aria-current="page"' : ""}>
        <span class="pill">${icon(symbol, id === active ? "filled" : "")}</span>${label}
      </a>`).join("");
    document.querySelector(".app").append(nav);
  }

  /* Desktop sidebar: the same destinations as the tab bar, plus Profil. CSS shows it from 1024px. */
  function rail() {
    if (document.body.classList.contains("flow")) return;
    const active = document.body.dataset.tab;
    const onProfile = /profil|pengaturan/.test(location.pathname);
    const aside = document.createElement("aside");
    aside.className = "rail";
    aside.innerHTML = `
      <a class="rail-brand" href="beranda.html">${wordmark}</a>
      <p class="eyebrow rail-label">Ruang utama</p>
      <nav aria-label="Menu utama (desktop)">
        ${tabs.map(([id, label, symbol], index) => `
          <a class="rail-item" href="${id}.html" ${id === active ? 'aria-current="page"' : ""}>
            ${icon(symbol, id === active ? "filled" : "")}<span>${label}</span><span class="rail-index">0${index + 1}</span></a>`).join("")}
      </nav>
      <a class="rail-profile" href="profil.html" ${onProfile ? 'aria-current="page"' : ""}>
        <span class="avatar">${icon("person")}</span>
        <span><span style="display:block;font-weight:600">Profil</span><span class="small muted">Keuangan dan pengaturan</span></span>
      </a>`;
    document.querySelector(".app").prepend(aside);
    document.body.classList.add("has-rail");
  }

  /* A toast can carry one action, used for "Urungkan" (undo). */
  function toast(message, action) {
    document.querySelectorAll(".toast").forEach((node) => node.remove());
    const node = document.createElement("div");
    node.className = "toast";
    node.setAttribute("role", "status");
    const text = document.createElement("span");
    text.textContent = message;
    node.append(text);
    if (action) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = action.label;
      button.onclick = () => { node.remove(); action.run(); };
      node.append(button);
    }
    document.body.append(node);
    setTimeout(() => node.remove(), action?.duration ?? 3800);
    return node;
  }

  function loading(page) {
    page.setAttribute("aria-busy", "true");
    page.innerHTML = '<p role="status" class="well">Memuat data…</p>';
  }

  function showError(page, error, retry) {
    page.removeAttribute("aria-busy");
    page.innerHTML = `<section class="card stack"><p role="alert" style="margin:0">${escape(error.message)}</p>
      <button class="btn secondary" type="button">Coba lagi</button></section>`;
    page.querySelector("button").onclick = retry;
  }

  let activeSheet = null;
  let sheetTrigger = null;
  const focusables = 'button:enabled, a[href], input:enabled, select:enabled, textarea:enabled, [tabindex="0"]';

  function closeSheet() {
    if (!activeSheet) return;
    activeSheet.classList.remove("open");
    activeSheet.setAttribute("aria-hidden", "true");
    document.body.classList.remove("sheet-open");
    document.querySelector(".app").inert = false;
    sheetTrigger?.focus();
    activeSheet = null;
    sheetTrigger = null;
  }

  function sheet(id) {
    const node = document.getElementById(id);
    if (!node) return;
    closeSheet();
    sheetTrigger = document.activeElement;
    activeSheet = node;
    document.body.classList.add("sheet-open");
    document.querySelector(".app").inert = true;
    node.classList.add("open");
    node.setAttribute("aria-hidden", "false");
    (node.querySelector(focusables) || node).focus();
  }

  document.addEventListener("click", (event) => {
    const trigger = event.target.closest("[data-sheet]");
    if (trigger) {
      event.preventDefault();
      sheet(trigger.dataset.sheet);
    }
    if (event.target.closest(".scrim, [data-close-sheet]")) closeSheet();
  });
  document.addEventListener("keydown", (event) => {
    if (!activeSheet) return;
    if (event.key === "Escape") closeSheet();
    if (event.key === "Tab") {
      const items = [...activeSheet.querySelectorAll(focusables)].filter((item) => item.getClientRects().length);
      if (!items.length) return;
      const first = items[0], last = items.at(-1), current = document.activeElement;
      if ((!event.shiftKey && current === last) || (event.shiftKey && current === first) || !items.includes(current)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      }
    }
  });

  window.Antive = {
    api, state, templates, selectProfile, saveDraft, draft, resultLink, rupiah, numeric, escape, icon,
    day, daysBetween, toast, loading, showError, sheet, closeSheet, settings, saveSettings, applySettings,
  };

  document.documentElement.dataset.layout = state.layout;
  applySettings();
  document.addEventListener("click", (event) => {
    if (document.body.classList.contains("hide-amounts") && event.target.closest('[data-tab="beranda"] .amount, [data-tab="beranda"] .h-display')) {
      event.preventDefault();
      document.body.classList.remove("hide-amounts");
    }
  });
  if (document.body.dataset.onboarding !== "true") {
    if (!state.profile) location.replace("onboarding.html");
    header();
    tabbar();
    rail();
  }
})();
