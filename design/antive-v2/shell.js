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
    demoNames: Object.fromEntries(Object.keys(templates).filter((key) =>
      typeof saved?.demoNames?.[key] === "string").map((key) => [key, saved.demoNames[key].slice(0, 30)])),
    layout: "auto",
    nickname: typeof saved?.nickname === "string" ? saved.nickname.slice(0, 30) : "",
  };
  const save = () => write("localStorage", storageKey, state);

  /* App preferences (Pengaturan aplikasi). Kept in this browser; the backend stores money data only. */
  const settingsKey = "antive-v2-settings";
  const settingDefaults = {
    theme: "light", language: "id",
    notifyAsked: false, notifyPaused: true, notifyBills: true, notifyIncome: true, notifyWeekly: false, reminderTime: "19:00",
    defaultWait: "3", showQuestion: true, showIncomeDays: true, textSize: "normal", hideAmounts: false, appLock: false,
  };
  const settings = { ...settingDefaults, ...(read("localStorage", settingsKey) || {}) };
  const saveSettings = () => write("localStorage", settingsKey, settings);
  /* ---------- Reminders (browser notifications) ----------
     Checked whenever Antive opens; each reminder is sent once. Background push needs a push server. */
  const iconPath = "icons/icon-192.png";
  async function notify(title, body, tag) {
    const t = window.AntivePrefs?.t || ((text) => text);
    title = t(title); body = t(body);
    if (!("Notification" in window) || Notification.permission !== "granted") return false;
    try {
      const registration = await navigator.serviceWorker?.getRegistration();
      if (registration) { await registration.showNotification(title, { body, tag, icon: iconPath, badge: iconPath }); return true; }
    } catch { /* fall back to a page notification */ }
    try { new Notification(title, { body, tag, icon: iconPath }); return true; } catch { return false; }
  }
  async function askNotifications() {
    if (!("Notification" in window)) return "unsupported";
    if (!window.isSecureContext) return "insecure";
    if (Notification.permission === "default") return Notification.requestPermission();
    return Notification.permission;
  }
  async function checkReminders() {
    if (!state.profile || !("Notification" in window) || Notification.permission !== "granted") return;
    if (!(settings.notifyPaused || settings.notifyBills || settings.notifyIncome || settings.notifyWeekly)) return;
    try {
      const [profile, checks] = await Promise.all([api.profile(), api.checks()]);
      const { budget, summary } = profile;
      const sentKey = "antive-v2-notified";
      const sent = read("localStorage", sentKey) || {};
      const once = async (key, title, body) => { if (!sent[key] && await notify(title, body, key)) sent[key] = budget.today; };
      if (settings.notifyPaused) {
        for (const check of checks.filter((row) => row.decision?.action === "wait" && row.decision.until <= budget.today)) {
          await once(`paused-${check.id}-${check.decision.until}`, `Waktunya memutuskan: ${check.item}`, "Jeda sudah selesai. Cek ulang dengan anggaran terbaru.");
        }
      }
      if (settings.notifyBills) {
        for (const row of budget.due_before_income.filter((row) => daysBetween(budget.today, row.due) === 1)) {
          await once(`bill-${row.id}-${row.due}`, `Besok: ${row.name}`, `${rupiah(row.amount)} jatuh tempo besok.`);
        }
      }
      if (settings.notifyIncome && budget.period_start === budget.today) {
        await once(`income-${budget.today}`, "Periode baru dimulai", `Ruang belanjamu sekarang ${rupiah(budget.room)}.`);
      }
      if (settings.notifyWeekly && new Date(budget.today + "T00:00:00Z").getUTCDay() === 1) {
        await once(`weekly-${budget.today}`, "Ringkasan minggu ini", `${rupiah(summary.money_kept)} tidak jadi dibelanjakan dari ${summary.skipped} rencana.`);
      }
      write("localStorage", sentKey, sent);
    } catch { /* reminders never block the page */ }
  }

  /* ---------- App lock (PIN) ----------
     Stores a salted hash only. It keeps casual eyes out on a shared device; it is not encryption. */
  const lockKey = "antive-v2-lock";
  const unlockedKey = "antive-v2-unlocked";
  async function hashPin(pin, salt) {
    const text = salt + ":" + pin;
    if (window.crypto?.subtle) {
      const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
      return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
    }
    let hash = 0x811c9dc5; // FNV-1a fallback for non-secure contexts (plain http on a phone)
    for (let index = 0; index < text.length; index++) { hash ^= text.charCodeAt(index); hash = Math.imul(hash, 0x01000193) >>> 0; }
    return "fnv-" + hash.toString(16);
  }
  const lock = {
    has: () => Boolean(read("localStorage", lockKey)?.hash),
    async set(pin) {
      const salt = Math.random().toString(36).slice(2) + Date.now().toString(36);
      write("localStorage", lockKey, { salt, hash: await hashPin(pin, salt) });
      write("sessionStorage", unlockedKey, true);
    },
    async verify(pin) {
      const saved = read("localStorage", lockKey);
      return Boolean(saved) && await hashPin(pin, saved.salt) === saved.hash;
    },
    clear() { try { localStorage.removeItem(lockKey); } catch { /* storage blocked */ } },
  };

  function keypad(onDigit, onDelete) {
    const node = document.createElement("div");
    node.className = "keypad";
    node.innerHTML = [1, 2, 3, 4, 5, 6, 7, 8, 9, "", 0, "del"].map((key) => key === ""
      ? "<span></span>"
      : `<button type="button" data-key="${key}" aria-label="${key === "del" ? "Hapus" : key}">${key === "del" ? icon("backspace") : key}</button>`).join("");
    node.addEventListener("click", (event) => {
      const button = event.target.closest("[data-key]");
      if (!button) return;
      if (button.dataset.key === "del") onDelete(); else onDigit(button.dataset.key);
    });
    return node;
  }

  function showLock() {
    if (document.querySelector(".lockscreen")) return;
    const app = document.querySelector(".app");
    app?.setAttribute("inert", "");
    const screen = document.createElement("div");
    screen.className = "lockscreen";
    screen.setAttribute("role", "dialog");
    screen.setAttribute("aria-modal", "true");
    screen.setAttribute("aria-labelledby", "lock-title");
    screen.innerHTML = `${wordmark}
      <h1 class="serif" id="lock-title">Masukkan PIN</h1>
      <div class="pin-dots" aria-hidden="true"><span></span><span></span><span></span><span></span></div>
      <p class="lock-status" role="status" aria-live="polite"></p>`;
    let entry = "";
    const dots = () => screen.querySelectorAll(".pin-dots span").forEach((dot, index) => dot.classList.toggle("on", index < entry.length));
    const status = screen.querySelector(".lock-status");
    const tryPin = async () => {
      if (await lock.verify(entry)) {
        write("sessionStorage", unlockedKey, true);
        screen.remove();
        app?.removeAttribute("inert");
        document.removeEventListener("keydown", keys);
        return;
      }
      entry = ""; dots();
      status.textContent = "PIN salah. Coba lagi.";
      screen.classList.remove("shake"); void screen.offsetWidth; screen.classList.add("shake");
    };
    const digit = (value) => { if (entry.length < 4) { entry += value; dots(); status.textContent = ""; if (entry.length === 4) tryPin(); } };
    const erase = () => { entry = entry.slice(0, -1); dots(); };
    screen.append(keypad(digit, erase));
    const forgot = document.createElement("button");
    forgot.type = "button";
    forgot.className = "btn ghost";
    forgot.textContent = "Lupa PIN?";
    forgot.onclick = () => {
      if (!forgot.dataset.armed) {
        forgot.dataset.armed = "true";
        forgot.textContent = "Ketuk lagi untuk menghapus kunci dan keluar";
        status.textContent = "Profil di perangkat ini akan dilepas. Data di server tetap ada.";
        return;
      }
      lock.clear(); settings.appLock = false; saveSettings();
      try { localStorage.removeItem(storageKey); } catch { /* storage blocked */ }
      location.href = "onboarding.html";
    };
    screen.append(forgot);
    const keys = (event) => {
      if (/^[0-9]$/.test(event.key)) digit(event.key);
      if (event.key === "Backspace") erase();
    };
    document.addEventListener("keydown", keys);
    document.body.append(screen);
    screen.querySelector(".keypad button")?.focus();
  }
  let hiddenAt = 0;
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { hiddenAt = Date.now(); return; }
    if (settings.appLock && lock.has() && hiddenAt && Date.now() - hiddenAt > 5 * 60 * 1000) {
      try { sessionStorage.removeItem(unlockedKey); } catch { /* storage blocked */ }
      showLock();
    }
  });

  function applySettings() {
    document.documentElement.classList.toggle("text-large", settings.textSize === "large");
    document.body.classList.toggle("hide-amounts", Boolean(settings.hideAmounts));
    window.AntivePrefs?.applyTheme(settings);
  }
  const locale = window.AntivePrefs?.locale || "id-ID";
  const rupiah = (value) => "Rp" + Number(value).toLocaleString(locale);
  const numeric = (value) => Number(value).toLocaleString(locale);
  const escape = (value) => String(value ?? "").replace(/[&<>"']/g,
    (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[character]);
  const icon = (name, style = "") => `<span class="icon ${style}" aria-hidden="true">${name}</span>`;
  const day = (value) => value ? new Intl.DateTimeFormat(locale === "en-US" ? "en-GB" : "id-ID", {
    day: "numeric", month: "short", year: "numeric", timeZone: "UTC",
  }).format(new Date(value + 'T00:00:00Z')) : "Belum ditentukan";
  const daysBetween = (start, end) => Math.round((Date.parse(end) - Date.parse(start)) / 86400000);
  const whenLabel = (today, date) => {
    const days = daysBetween(today, date);
    if (days < 0) return "lewat " + -days + " hari";
    if (days === 0) return "hari ini";
    if (days === 1) return "besok";
    return days + " hari lagi";
  };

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
    if (!response.ok) {
      const error = new ApiError(response.status);
      if (response.status === 403 && (await response.json().catch(() => null))?.code === "read_only_demo") {
        error.message = "Demo ini hanya untuk mencoba perhitungan. Perubahan keuangan tidak disimpan.";
      }
      throw error;
    }
    return response.status === 204 ? null : response.json();
  }

  // The server declares this capability, not its hostname or a failed write.
  // A network error is retryable; it must never turn into an offline success.
  let modeRequest;
  function profileMode() {
    if (!modeRequest) modeRequest = request("/health").then((health) => {
      if (!health.ok || !["browser_demo", "writable"].includes(health.profile_mode)) {
        throw new Error("Mode profil tidak tersedia. Coba lagi.");
      }
      return health.profile_mode;
    }).catch((error) => { modeRequest = null; throw error; });
    return modeRequest;
  }

  const storageError = () => new Error("Browser tidak bisa menyimpan profil. Izinkan penyimpanan situs lalu coba lagi.");
  async function readProfile() {
    const [profile, mode] = await Promise.all([request(profilePath()), profileMode()]);
    const name = mode === "browser_demo" && state.demoNames[profile.id];
    return name ? { ...profile, name } : profile;
  }
  async function setNickname(name) {
    if (await profileMode() === "browser_demo") {
      if (!Object.hasOwn(templates, state.profile)) throw new Error("Pilih profil contoh.");
      state.demoNames[state.profile] = name;
      if (!save()) throw storageError();
    } else {
      await request(profilePath(), "PATCH", { name });
      state.nickname = name;
      save();
    }
  }

  const profilePath = () => "/profiles/" + encodeURIComponent(state.profile);
  const api = {
    profile: readProfile,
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
    if (await profileMode() === "browser_demo") {
      // Use the genuine budget and stateless AI endpoints for this exact seed.
      await request("/profiles/" + template);
      state.profile = template;
      // Keep any native profile mapping intact; do not create a shared record.
      if (!save()) throw storageError();
      return;
    }
    let id = state.profiles[template];
    if (!id || Object.hasOwn(templates, id)) {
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

  function header() {
    const { title, back } = document.body.dataset;
    const flow = document.body.classList.contains("flow");
    const bar = document.createElement("header");
    bar.className = "topbar";
    bar.innerHTML = `
      ${back ? `<a class="icon-btn" href="${escape(back)}" data-back-link aria-label="Kembali">${icon("arrow_back")}</a>` : ""}
      ${title ? `<h1>${escape(title)}</h1>` : `<a class="brand" href="beranda.html">${wordmark}</a>`}
      ${flow ? `<a class="icon-btn" href="beranda.html" data-close-flow aria-label="Tutup dan kembali ke Beranda">${icon("close")}</a>`
        : `<a class="icon-btn" href="profil.html" aria-label="Profil dan pengaturan">${icon("account_circle")}</a>`}`;
    document.querySelector(".app").prepend(bar);
    window.addEventListener("scroll", () => bar.classList.toggle("scrolled", scrollY > 4), { passive: true });
  }

  function tabbar() {
    if (document.body.classList.contains("flow")) return;
    const active = document.body.dataset.tab;
    const nav = document.createElement("nav");
    nav.className = "tabbar";
    nav.setAttribute("aria-label", "Menu utama");
    nav.innerHTML = '<span class="lens" aria-hidden="true"></span>' + tabs.map(([id, label, symbol]) => `
      <a class="tab" href="${id}.html" ${id === active ? 'aria-current="page"' : ""}>
        <span class="pill">${icon(symbol, id === active ? "filled" : "")}</span>${label}
      </a>`).join("");
    document.querySelector(".app").append(nav);
    glassLens(nav, ".tab");
  }

  /* Clear-glass lens: glides to the hovered or focused item with a spring, rests on the current page. */
  function glassLens(container, selector) {
    const lens = container.querySelector(".lens");
    const items = [...container.querySelectorAll(selector)];
    const home = () => items.find((item) => item.getAttribute("aria-current") === "page");
    const place = (item, instant) => {
      if (!item) { lens.style.opacity = "0"; return; }
      const box = container.getBoundingClientRect();
      const rect = item.getBoundingClientRect();
      if (instant) lens.classList.add("instant");
      lens.style.opacity = "1";
      lens.style.width = rect.width + "px";
      lens.style.height = rect.height + "px";
      lens.style.transform = `translate(${rect.left - box.left - container.clientLeft}px, ${rect.top - box.top - container.clientTop}px)`;
      container.classList.toggle("lens-away", item !== home());
      if (instant) requestAnimationFrame(() => requestAnimationFrame(() => lens.classList.remove("instant")));
    };
    for (const item of items) {
      item.addEventListener("pointerenter", () => place(item));
      item.addEventListener("focus", () => place(item));
      item.addEventListener("pointerdown", () => { place(item); lens.classList.add("pressed"); });
    }
    const release = () => lens.classList.remove("pressed");
    container.addEventListener("pointerup", release);
    container.addEventListener("pointercancel", release);
    container.addEventListener("pointerleave", () => { release(); place(home()); });
    container.addEventListener("focusout", (event) => { if (!container.contains(event.relatedTarget)) place(home()); });
    const settle = () => place(home(), true);
    window.addEventListener("resize", settle);
    if (document.fonts?.ready) document.fonts.ready.then(settle);
    settle();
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
      <nav aria-label="Menu utama (desktop)"><span class="lens" aria-hidden="true"></span>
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
    glassLens(aside.querySelector("nav"), ".rail-item");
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

  /* A 404 usually means the server lost this device's profile (for example after a restart with a
     temporary database). Recreate the same sample profile and carry on instead of showing a dead end. */
  let recovering = false;
  async function profileMissing() {
    try { await request(profilePath()); return false; }
    catch (error) { return error.status === 404; }
  }
  async function recoverProfile() {
    const template = (Object.hasOwn(templates, state.profile) ? state.profile : null)
      || Object.keys(state.profiles).find((key) => state.profiles[key] === state.profile)
      || Object.keys(templates).find((key) => String(state.profile || "").startsWith(key + "-")) || "pekerja";
    delete state.profiles[template];
    await selectProfile(template);
    if (state.nickname && await profileMode() === "writable") await setNickname(state.nickname).catch(() => {});
  }
  function showError(page, error, retry) {
    page.removeAttribute("aria-busy");
    const draw = (message, label, action) => {
      page.innerHTML = `<section class="card stack"><p role="alert" style="margin:0">${escape(message)}</p>
        <button class="btn secondary" type="button">${label}</button></section>`;
      page.querySelector("button").onclick = action;
    };
    if (error.status === 404 && state.profile && !recovering) {
      recovering = true;
      page.innerHTML = '<section class="card"><p style="margin:0">Menyiapkan ulang profil…</p></section>';
      profileMissing().then(async (missing) => {
        if (missing) {
          await recoverProfile();
          toast("Server dimulai ulang tanpa data lama, jadi profil contoh dibuat lagi.");
          recovering = false;
          retry();
        } else {
          recovering = false;
          draw("Data ini sudah tidak ada. Mungkin sudah dihapus atau profilnya direset.", "Kembali ke Beranda", () => { location.href = "beranda.html"; });
        }
      }).catch((failure) => {
        recovering = false;
        draw(failure.message || error.message, "Pilih profil contoh", () => { location.href = "onboarding.html"; });
      });
      return;
    }
    draw(error.message, "Coba lagi", retry);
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
    api, state, saveState: save, templates, selectProfile, profileMode, setNickname, saveDraft, draft, resultLink, rupiah, numeric, escape, icon,
    day, daysBetween, whenLabel, toast, loading, showError, sheet, closeSheet, settings, saveSettings, applySettings,
    notify, askNotifications, lock, keypad, locale,
  };

  state.layout = "auto"; // the layout follows the screen width
  document.documentElement.dataset.layout = "auto";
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
    if (settings.appLock && lock.has() && !read("sessionStorage", unlockedKey)) showLock();
    setTimeout(checkReminders, 1500);
  }

  // Installable app shell (works on localhost and HTTPS).
  if ("serviceWorker" in navigator && window.isSecureContext) {
    window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
  }
})();
