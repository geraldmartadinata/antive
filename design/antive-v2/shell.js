(() => {
  "use strict";

  const storageKey = "antive-v2-live";
  const draftKey = "antive-v2-confirmed";
  const modes = ["auto", "phone", "desktop"];
  const OWN = "utama"; // everyone has one budget of their own
  const tabs = [
    ["beranda", "Beranda", "home"],
    ["cek", "Cek", "add_circle"],
    ["ditunda", "Ditunda", "hourglass_top"],
    ["riwayat", "Riwayat", "history"],
  ];
  const wordmark = '<span class="wordmark"><img src="antive-wordmark.webp" alt="Antive" width="176" height="176" decoding="async" fetchpriority="high"></span>';

  // Critical navigation stays legible before external fonts load.
  const navigationPaths = {
    beranda: '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-4.5v-6h-7v6H4a1 1 0 0 1-1-1z"/>',
    cek: '<circle cx="12" cy="12" r="8.75"/><path d="M12 8.5v7m-3.5-3.5h7"/>',
    ditunda: '<path d="M6 3h12M6 21h12M7.5 3v4a3 3 0 0 0 1 2.2l3.5 2.8-3.5 2.8a3 3 0 0 0-1 2.2v4m9-18v4a3 3 0 0 1-1 2.2L12 12l3.5 2.8a3 3 0 0 1 1 2.2v4"/>',
    riwayat: '<path d="M3 10.3a9 9 0 1 1 1.8 7.5M3 5.2v5.1h5.1M12 7.5V12l3.5 2"/>',
    profil: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="9" r="2.5"/><path d="M6.5 18.8a5.5 5.5 0 0 1 11 0"/>',
  };
  const navigationIcon = (id, active = false) =>
    `<svg class="icon" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${active ? 2 : 1.7}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${navigationPaths[id]}</svg>`;

  function read(storage, key) {
    try { return JSON.parse(window[storage].getItem(key) || "null"); }
    catch { return null; }
  }

  function write(storage, key, data) {
    try { window[storage].setItem(key, JSON.stringify(data)); }
    catch { return false; }
    return true;
  }

  const saved = read("localStorage", storageKey);
  const budgetKey = "antive-v2-budget:" + OWN;
  const state = {
    // Without a budget there is nothing to open yet, for example after deleting the data on another device.
    profile: saved?.profile === OWN && read("localStorage", budgetKey) ? OWN : null,
    demoNames: typeof saved?.demoNames?.[OWN] === "string" ? { [OWN]: saved.demoNames[OWN].slice(0, 30) } : {},
    layout: "auto",
  };
  const save = () => write("localStorage", storageKey, state);

  /* Preferences stay in this browser in both runtime modes. */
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
      if (runtimeInfo.profile_mode === "browser_demo") return; // Simulation never sends device notifications.
      const { budget, summary } = profile;
      const sentKey = "antive-v2-notified";
      const sent = read("localStorage", sentKey) || {};
      const once = async (key, title, body) => { if (!sent[key] && await notify(title, body, key)) sent[key] = budget.today; };
      if (settings.notifyPaused) {
        for (const check of checks.filter((row) => row.decision?.action === "wait" && row.decision.until <= budget.today)) {
          await once(`paused-${check.id}-${check.decision.until}`, `Masih mau ${check.item}?`, "Jedanya sudah selesai. Buka Antive untuk memutuskan dengan tenang.");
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
      const salt = [...crypto.getRandomValues(new Uint8Array(16))].map((byte) => byte.toString(16).padStart(2, "0")).join("");
      write("localStorage", lockKey, { salt, hash: await hashPin(pin, salt) });
      write("sessionStorage", unlockedKey, true);
    },
    async verify(pin) {
      const saved = read("localStorage", lockKey);
      if (!saved || lock.waitSeconds()) return false;
      if (await hashPin(pin, saved.salt) === saved.hash) {
        write("localStorage", lockKey, { salt: saved.salt, hash: saved.hash });
        return true;
      }
      // Four digits are quick to guess, so every fifth wrong PIN in a row costs a wait: 30 s, 1 min, 2 min, up to 1 hour.
      const wrong = (saved.wrong || 0) + 1;
      const until = wrong % 5 ? 0 : Date.now() + Math.min(3600, 30 * 2 ** (wrong / 5 - 1)) * 1000;
      write("localStorage", lockKey, { ...saved, wrong, until });
      return false;
    },
    waitSeconds: () => Math.max(0, Math.ceil(((read("localStorage", lockKey)?.until || 0) - Date.now()) / 1000)),
    // What to say after a PIN that did not work.
    problem() {
      const wait = lock.waitSeconds();
      if (!wait) return "PIN salah. Coba lagi.";
      const minutes = Math.ceil(wait / 60);
      if (settings.language === "en") return `Too many wrong PINs. Try again in ${wait < 60 ? wait + " seconds" : minutes + (minutes === 1 ? " minute" : " minutes")}.`;
      return `Terlalu banyak PIN salah. Coba lagi dalam ${wait < 60 ? wait + " detik" : minutes + " menit"}.`;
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
    closeSheet(); // an open sheet would stay reachable by keyboard behind the lock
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
        write("sessionStorage", hiddenKey, null);
        screen.remove();
        app?.removeAttribute("inert");
        document.removeEventListener("keydown", keys);
        return;
      }
      entry = ""; dots();
      status.textContent = lock.problem();
      screen.classList.remove("shake"); void screen.offsetWidth; screen.classList.add("shake");
    };
    const digit = (value) => { if (entry.length < 4) { entry += value; dots(); status.textContent = ""; if (entry.length === 4) tryPin(); } };
    const erase = () => { entry = entry.slice(0, -1); dots(); };
    screen.append(keypad(digit, erase));
    const forgot = document.createElement("button");
    forgot.type = "button";
    forgot.className = "btn ghost";
    forgot.textContent = "Lupa PIN?";
    forgot.onclick = async () => {
      if (!forgot.dataset.armed) {
        forgot.dataset.armed = "true";
        forgot.textContent = "Ketuk lagi untuk menghapus kunci dan keluar";
        const en = settings.language === "en";
        status.textContent = cloudLinked()
          ? en ? "You will be signed out here. Your data stays in your account." : "Kamu akan keluar dari akun di perangkat ini. Datamu tetap tersimpan di akun."
          : en ? "This signs out of the profile on this device. Your journal is not deleted." : "Profil di perangkat ini akan dilepas. Jurnal tidak dihapus.";
        return;
      }
      if (cloudLinked()) {
        // The PIN guards a signed-in account, so getting past it needs a new sign-in.
        forgot.disabled = true;
        try { await window.AntiveCloud.signOut(); }
        catch (error) { forgot.disabled = false; status.textContent = window.AntiveCloud.message(error); return; }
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
  // Kept beside the unlocked mark, because a browser may unload a hidden tab and open it again later.
  const hiddenKey = "antive-v2-hidden-at";
  const awayTooLong = () => { const since = read("sessionStorage", hiddenKey); return Boolean(since) && Date.now() - since > 5 * 60 * 1000; };
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { write("sessionStorage", hiddenKey, Date.now()); return; }
    if (settings.appLock && lock.has() && awayTooLong()) {
      try { sessionStorage.removeItem(unlockedKey); } catch { /* storage blocked */ }
      showLock();
    }
  });

  window.addEventListener("storage", event => {
    if (event.storageArea === localStorage && event.key === storageKey && event.newValue === null && state.profile) {
      sessionStorage.removeItem(draftKey); sessionStorage.removeItem(unlockedKey);
      location.replace("onboarding.html");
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
        404: "Data ini sudah tidak tersedia. Buka ulang halaman.",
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
      throw new ApiError(response.status);
    }
    return response.status === 204 ? null : response.json();
  }

  // The server declares this capability, not its hostname or a failed write.
  // A network error is retryable; it must never turn into an offline success.
  let modeRequest;
  let runtimeInfo = {};
  /* Budgets, decisions and expenses live in this browser (and in the account when signed in).
     The server only reads text and looks up guidance, so the same screens work locally and online. */
  function profileMode() {
    if (!modeRequest) modeRequest = request("/health").then((health) => {
      if (!health.ok) throw new Error("Antive belum siap. Coba lagi.");
      runtimeInfo = { ...health, capabilities: { ...health.capabilities, local_journal: true, local_budget_edit: true } };
      return "browser_demo";
    }).catch((error) => { modeRequest = null; throw error; });
    return modeRequest;
  }

  const storageError = () => new Error("Browser tidak bisa menyimpan data. Izinkan penyimpanan situs lalu coba lagi.");
  // Tells online saving (cloud.js) which entry is about to change. Does nothing when signed out.
  const cloudLinked = () => Boolean(window.AntiveCloud?.linked());
  const changing = (key) => window.AntiveCloud?.changing(key);

  const today = () => {
    const now = new Date(), two = (value) => String(value).padStart(2, "0");
    return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
  };
  function engine() {
    if (!window.AntiveLocalBudget) throw new Error(locale === "en-US" ? "Your budget could not be loaded. Reload and try again." : "Anggaran belum dapat dimuat. Muat ulang lalu coba lagi.");
    return window.AntiveLocalBudget;
  }
  function baseBudget() {
    const base = read("localStorage", budgetKey);
    if (!base) throw new ApiError(404);
    return base;
  }
  function saveBase(base) {
    changing(budgetKey);
    if (!write("localStorage", budgetKey, base)) throw storageError();
  }
  /* What happened to the money since the budget was set: logged expenses, purchases and instalments. */
  function moves() {
    const spends = localExpenses(OWN).map((row) => ({ on:row.on, amount:row.amount, bucket:row.bucket, at:row.recorded_at }));
    const payments = [];
    for (const row of journal()) {
      const { action, on, at } = row.decision || {};
      if (!at) continue;
      if (action === "buy_cash" && row.price > 0) spends.push({ on, amount:row.price, bucket:row.bucket, at });
      if (action !== "buy_installment") continue;
      const plan = row.comparison.options.find((option) => option.kind === "installment");
      if (plan?.status !== "ready") continue;
      if (plan.terms.upfront) spends.push({ on, amount:plan.terms.upfront, bucket:row.bucket, at });
      const label = { paylater:"PayLater", credit:"Kartu kredit", installment:"Cicilan" }[plan.method] || "Cicilan";
      const later = plan.payments.filter((payment) => payment.on > on);
      later.forEach((payment, index) => payments.push({
        id:`beli-${row.id.toLowerCase().replace(/[^a-z0-9]/g, "").slice(0, 12)}-${index + 1}`,
        name:`${label} ${row.item}${later.length > 1 ? ` ${index + 1}/${later.length}` : ""}`,
        due:payment.on, amount:payment.amount,
      }));
    }
    return { spends, payments };
  }
  async function startBudget(input, name) {
    const base = engine().start(input, today(), new Date().toISOString());
    if (name) { changing("name:" + OWN); state.demoNames[OWN] = name.slice(0, 30); }
    saveBase(base);
    state.profile = OWN;
    if (!save()) throw storageError();
  }
  // Reopens a budget that is already in this browser. False when there is none.
  function resumeBudget() {
    if (!read("localStorage", budgetKey)) return false;
    state.profile = OWN;
    return save();
  }
  async function editProfile(patch) {
    saveBase(engine().rebase(baseBudget(), moves(), today(), patch, new Date().toISOString()));
    return readProfile();
  }
  const purchaseFields = ["item", "price", "installment", "bucket", "pressure", "urgent", "text", "payment_method", "cash_buffer"];
  const selectFields = (value, fields) => Object.fromEntries(fields
    .filter((key) => Object.hasOwn(value, key)).map((key) => [key, value[key]]));
  function purchasePayload(purchase) {
    if (!purchase || typeof purchase !== "object" || Array.isArray(purchase)) return purchase;
    const body = selectFields(purchase, purchaseFields);
    const plan = body.installment;
    if (plan && typeof plan === "object" && !Array.isArray(plan)) {
      body.installment = selectFields(plan, ["payment", "months", "first_due", "upfront"]);
    }
    return body;
  }
  async function evaluatePurchase(purchase) {
    return {...engine().ownCheck(baseBudget(), moves(), today(), purchasePayload(purchase)), calculation_mode:"browser_local"};
  }
  async function readProfile() {
    if (!state.profile) throw new ApiError(422);
    await profileMode();
    const { settings, budget } = engine().own(baseBudget(), moves(), today());
    const rows = journal(), skipped = rows.filter(x => x.decision?.action === "skip");
    return {id:OWN, template:OWN, name:state.demoNames[OWN] || "", settings, budget, summary:{
      checks:rows.length, skipped:skipped.length,
      money_kept:skipped.reduce((sum,r) => sum + (r.price || 0), 0),
      bought:rows.filter(r => r.decision?.action?.startsWith("buy")).length,
      open:rows.filter(r => !r.decision || r.decision.action === "wait").length,
      let_go:skipped.filter(r => r.decision?.after_wait).length,
      bought_after_wait:rows.filter(r => r.decision?.action?.startsWith("buy") && r.decision?.after_wait).length,
    }};
  }
  async function setNickname(name) {
    changing("name:" + OWN);
    state.demoNames[OWN] = name;
    if (!save()) throw storageError();
  }

  const journalPrefix = (id = state.profile) => "antive-journal-v1:" + id + ":";
  function journal(id = state.profile) {
    const prefix = journalPrefix(id);
    return Object.keys(localStorage).filter(k => k.startsWith(prefix)).map(k => {
      const r = read("localStorage", k);
      if (!r || typeof r.id !== "string" || !r.comparison) throw new Error("Riwayat lokal tidak dapat dibaca.");
      return r;
    }).sort((a,b) => b.recorded_at.localeCompare(a.recorded_at));
  }
  function storeEntry(entry) {
    changing(journalPrefix() + entry.id);
    if (!write("localStorage", journalPrefix() + entry.id, entry)) throw storageError();
    return entry;
  }
  function cleanLocalSocratic(reflection) {
    if (window.AntiveSocratic?.analyze?.(reflection)?.status !== "ready") return null;
    return selectFields(reflection, ["version", "planned", "urge", "pressure", "compared", "considerTomorrow"]);
  }
  function cleanLocalContextFollowup(value, socratic) {
    return socratic ? (window.AntiveContextFollowups?.clean?.(value) || null) : null;
  }
  // Introduce validated answers only into browser journal rows. Later updates
  // retain them even on routes that don't load the optional reflection modules.
  function withLocalReflection(result, reflection, contextFollowup) {
    const { socratic_context: _ignoredReflection, context_followup: _ignoredFollowup, ...row } = result;
    const socratic = cleanLocalSocratic(reflection);
    if (socratic) {
      row.socratic_context = socratic;
      const followup = cleanLocalContextFollowup(contextFollowup, socratic);
      if (followup) row.context_followup = followup;
    }
    return row;
  }
  function getLocal(id) {
    const rec = read("localStorage", journalPrefix() + id);
    if (!rec) throw new ApiError(404);
    return rec;
  }
  function expensePrefix(profile) {
    if (profile !== OWN) throw new ApiError(422);
    return "antive-v2-expense:" + profile + ":";
  }
  function localExpenses(profile) {
    const prefix = expensePrefix(profile);
    return Object.keys(localStorage).filter(k => k.startsWith(prefix)).map(k => {
      const row = read("localStorage", k);
      if (!row?.local || !Number.isSafeInteger(row.amount) || !/^\d{4}-\d{2}-\d{2}$/.test(row.on) ||
          !row.recorded_at || typeof row.item !== "string") throw new Error("Catatan pengeluaran lokal tidak dapat dibaca.");
      return row;
    }).sort((a,b) => b.recorded_at.localeCompare(a.recorded_at) || b.id.localeCompare(a.id));
  }
  async function recordExpense(expense) {
    const profile = state.profile;
    const prefix = expensePrefix(profile), {amount, bucket, request_id:id} = expense;
    const item = typeof expense.item === "string" ? expense.item.trim() : "";
    if (!item || item.length > 100 || !Number.isSafeInteger(amount) || amount < 1 || amount > 1e12 ||
      !["essential","flexible"].includes(bucket) || typeof id !== "string" || !/^[A-Za-z0-9_-]{1,100}$/.test(id)) throw new ApiError(422);
    const key = prefix + id, prior = read("localStorage", key);
    if (prior) {
      if (prior.item !== item || prior.amount !== amount || prior.bucket !== bucket) throw new ApiError(409);
      return prior;
    }
    const row = {id, on:today(), item, amount, bucket, local:true, recorded_at:new Date().toISOString()};
    changing(key);
    if (!write("localStorage", key, row)) throw storageError();
    return row;
  }
  function clearJournal() {
    for (const store of [localStorage,sessionStorage]) {
      Object.keys(store).filter(k => k === "antive-v2" || k.startsWith("antive-v2-") || k.startsWith("antive-journal-v1:")).forEach(k => store.removeItem(k));
    }
  }
  const waitReturnKey = "antive-v2-wait-return";
  const dateAfter = (today, until) => {
    if (!/^[1-9]\d{3}-\d{2}-\d{2}$/.test(until) || until <= today) return false;
    const stamp = Date.parse(until);
    return Number.isFinite(stamp) && new Date(stamp).toISOString().slice(0, 10) === until;
  };
  const showWaitReturn = (id) => write("sessionStorage", waitReturnKey, {id, profile:state.profile});
  const popWaitReturn = () => {
    const notice = read("sessionStorage", waitReturnKey);
    try { sessionStorage.removeItem(waitReturnKey); } catch { /* local storage unavailable */ }
    return notice?.profile === state.profile ? notice.id : null;
  };
  /* Impulse rules: mirror of antive/impulse.py. Every want is paused by default; buying before
     the pause ends needs a real-need reason. Impulse reasons are explained but never unlock buying. */
  const impulse = (() => {
    const valid = ["broken", "needed_soon", "health", "planned"];
    const impulsive = ["promo_ending", "just_want", "others_have", "mood"];
    const moods = ["calm", "happy", "bored", "stressed", "tired", "rushed"];
    const en = () => locale === "en-US";
    function reasonError(reason, reflection) {
      if (!reason?.code) return en() ? "Choose a reason first. Purchases are paused unless there's a real need." : "Pilih alasan dulu. Belanja ditunda kecuali ada kebutuhan nyata.";
      if (impulsive.includes(reason.code)) return en()
        ? "That's a sign of a passing want. Wait first; if you still want it afterwards, you can buy it."
        : "Alasan ini tanda keinginan sesaat. Tunda dulu; kalau setelahnya masih mau, kamu bisa membelinya.";
      if (!valid.includes(reason.code)) return en() ? "Unknown reason." : "Alasan tidak dikenal.";
      const note = String(reason.note || "").split(/\s+/).filter(Boolean).join(" ");
      const words = note.split(" ").filter((word) => /\p{L}/u.test(word));
      if (note.length < 15 || words.length < 3 || new Set(note.replace(/ /g, "").toLowerCase()).size < 4)
        return en() ? "Briefly explain the need in at least one sentence." : "Jelaskan singkat kebutuhannya, minimal satu kalimat.";
      if (reason.code === "planned" && Number.isInteger(reflection?.planned) && reflection.planned <= 1) return en()
        ? "You answered that you hadn't planned this purchase. Choose another reason or wait first."
        : "Tadi kamu menjawab belum merencanakan pembelian ini. Pilih alasan lain atau tunda dulu.";
      return null;
    }
    const clean = (r) => {
      if (!r || typeof r !== "object") return null;
      const out = {};
      if (moods.includes(r.mood)) out.mood = r.mood;
      if (["light", "reflect", "pause"].includes(r.band)) out.band = r.band;
      if (Number.isInteger(r.planned) && r.planned >= 0 && r.planned <= 5) out.planned = r.planned;
      return Object.keys(out).length ? out : null;
    };
    const waitedOut = (decision, today) => decision?.action === "wait" && typeof decision.until === "string" && decision.until <= today;
    return { reasonError, clean, waitedOut, valid, impulsive, moods };
  })();
  const api = {
    profile: readProfile,
    updateProfile: editProfile,
    preview: (text) => request("/api/parse", "POST", { text, today: today() }),
    checks: async () => journal(),
    check: async (id) => {
      const row = getLocal(id);
      if (row.decision && row.decision.action !== "wait") return row;
      return {...row, ...await evaluatePurchase(row), id:row.id, created_on:row.created_on, recorded_at:row.recorded_at, decision:row.decision};
    },
    evaluate: evaluatePurchase,
    saveCheck: async (draft, requestId, reflection, contextFollowup) => {
      const profile = state.profile;
      const existing = read("localStorage", journalPrefix(profile) + requestId);
      if (existing) return existing;
      const result = await api.evaluate(draft);
      if (profile !== state.profile) throw new ApiError(409);
      return storeEntry({...withLocalReflection(result, reflection, contextFollowup), id:requestId, created_on:result.comparison.today,
        recorded_at:new Date().toISOString(), decision:null});
    },
    saveLocalWait: async (id, result, until, reflection, contextFollowup, thought) => {
      if (typeof id !== "string" || !id || !result?.comparison?.today) throw new ApiError(422);
      const current = read("localStorage", journalPrefix() + id);
      if (current?.decision && current.decision.action !== "wait") throw new ApiError(409);
      const on = today();
      if (!dateAfter(on, until)) throw new ApiError(422);
      if (current?.decision?.until === until) return current;
      const entry = current || {...withLocalReflection(result, reflection, contextFollowup), id, created_on:on, recorded_at:new Date().toISOString()};
      const kept = impulse.clean(thought) || current?.decision?.reflection;
      return storeEntry({...entry, decision:{action:"wait", on, until, reminder:false,
        ...(kept ? {reflection:kept} : {}), ...(current?.decision ? {after_wait:true} : {})}});
    },
    setLocalWaitReminder: async (id, until) => {
      const entry = getLocal(id), prior = entry.decision;
      if (prior?.action !== "wait" || prior.until !== until) throw new ApiError(409);
      if (prior.reminder === true) return entry;
      return storeEntry({...entry, decision:{...prior, reminder:true}});
    },
    decide: async (id, choice) => {
      // Freeze the comparison the user is deciding on, not an earlier draft
      // computed before they changed this browser's budget.
      const entry = await api.check(id), on = entry.comparison.today;
      if (entry.decision && entry.decision.action !== "wait") {
        if (entry.decision.action === choice.action) return entry;
        throw new ApiError(409);
      }
      if (!["wait","buy_cash","buy_installment","skip"].includes(choice.action)) throw new ApiError(422);
      // Buying changes the budget, so the amounts have to be known.
      const plan = entry.comparison.options.find((option) => option.kind === "installment");
      if (choice.action === "buy_cash" && !entry.price || choice.action === "buy_installment" && plan?.status !== "ready") throw new ApiError(422);
      const decision = {action:choice.action, on, at:new Date().toISOString()};
      const prior = entry.decision, kept = impulse.clean(choice.reflection) || prior?.reflection;
      if (choice.action.startsWith("buy") && !impulse.waitedOut(prior, on)) {
        const problem = impulse.reasonError(choice.reason, kept);
        if (problem) throw Object.assign(new ApiError(422), {message:problem});
        decision.reason = {code:choice.reason.code, note:String(choice.reason.note).split(/\s+/).filter(Boolean).join(" ")};
      }
      if (kept) decision.reflection = kept;
      if (prior) decision.after_wait = true;
      if (choice.action === "wait") {
        if (!Number.isInteger(choice.days) || choice.days < 1 || choice.days > 30) throw new ApiError(422);
        decision.until = new Date(Date.parse(on) + choice.days * 86400000).toISOString().slice(0,10);
      }
      return storeEntry({...entry, decision});
    },
    searchGuide: (text) => request("/api/ai/search", "POST", {text}),
    guidance: (signals) => request("/guidance", "POST", signals),
    expenses: async () => localExpenses(state.profile),
    logExpense: recordExpense,
    reset: async () => {
      if (cloudLinked()) {
        // Online rows go first. If that fails, nothing is deleted here either.
        try { await window.AntiveCloud.wipe(); }
        catch (error) { throw new Error(window.AntiveCloud.message(error)); }
      }
      clearJournal();
    },
  };

  function saveDraft(purchase, displayDetails = null) {
    const details = displayDetails && {...displayDetails};
    if (details && Object.hasOwn(details, "context_followup")) {
      const followup = cleanLocalContextFollowup(details.context_followup, cleanLocalSocratic(details.socratic_context));
      delete details.context_followup;
      if (followup) details.context_followup = followup;
    }
    const savedDraft = write("sessionStorage", draftKey, {
      profile: state.profile, purchase, requestId: crypto.randomUUID(),
      ...(details ? { displayDetails: details } : {}),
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
    const workspace = document.body.hasAttribute("data-workspace");
    const flow = document.body.classList.contains("flow");
    const bar = document.createElement("header");
    bar.className = `topbar${back ? " topbar-has-back" : ""}`;
    const backArrow = `${icon("arrow_back")}<svg class="mobile-back-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m12 5-7 7 7 7m-7-7h14" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    bar.innerHTML = `
      ${title ? `<a class="mobile-brand" href="beranda.html" data-close-flow>${wordmark}</a>` : ""}
      ${back ? `<a class="icon-btn" href="${escape(back)}" data-back-link aria-label="Kembali">${backArrow}</a>` : ""}
      ${title ? `<h1>${escape(title)}</h1>` : `<a class="brand" href="beranda.html">${wordmark}</a>`}
      ${flow ? workspace && !back ? `<a class="workspace-back" href="beranda.html" data-back-link data-close-flow aria-label="Kembali ke Beranda">${backArrow} <span>Kembali</span></a>` : workspace ? "" : `<a class="icon-btn" href="beranda.html" data-close-flow aria-label="Tutup dan kembali ke Beranda">${icon("close")}</a>`
        : `<a class="icon-btn topbar-profile" href="profil.html" aria-label="Profil dan pengaturan">${navigationIcon("profil")}</a>`}`;
    document.querySelector(".app").prepend(bar);
    const main = document.querySelector("main");
    if (main) {
      main.id ||= "page"; main.tabIndex = -1;
      const skip = document.createElement("a");
      skip.className = "skip-link"; skip.href = "#" + main.id;
      skip.textContent = "Langsung ke isi";
      skip.onclick = (event) => { event.preventDefault(); main.focus(); }; // the address stays free for page state
      document.body.prepend(skip);
    }
    window.addEventListener("scroll", () => bar.classList.toggle("scrolled", scrollY > 4), { passive: true });
  }

  function tabbar() {
    if (document.body.classList.contains("flow") && !document.body.hasAttribute("data-flow-tabs")) return;
    const active = document.body.dataset.tab;
    const nav = document.createElement("nav");
    nav.className = "tabbar";
    nav.setAttribute("aria-label", "Menu utama");
    const editCurrentDraft = active === "cek" && document.body.classList.contains("ledger-result") &&
      !new URLSearchParams(location.search).has("check") && Boolean(draft());
    nav.innerHTML = '<span class="lens" aria-hidden="true"></span>' + tabs.map(([id, label]) => `
      <a class="tab" href="${id === "cek" && editCurrentDraft ? "cek.html?edit=1" : id + ".html"}" ${id === active ? 'aria-current="page"' : ""}>
        <span class="pill">${navigationIcon(id, id === active)}</span>${label}
      </a>`).join("");
    document.querySelector(".app").append(nav);
    glassLens(nav, ".tab");
  }

  /* Clear-glass lens: glides to the hovered or focused item with a spring, rests on the current page. */
  function glassLens(container, selector) {
    const lens = container.querySelector(".lens");
    const items = [...container.querySelectorAll(selector)];
    const home = () => items.find((item) => item.getAttribute("aria-current") === "page");
    const active = () => items.includes(document.activeElement) ? document.activeElement : home();
    const place = (item, instant) => {
      if (!item) { lens.style.opacity = "0"; container.classList.remove("lens-away"); return; }
      const box = container.getBoundingClientRect();
      const rect = item.getBoundingClientRect();
      // The desktop app uses CSS zoom for larger text; rects already include it.
      const scale = selector === ".rail-item" ? (parseFloat(getComputedStyle(container.closest(".app")).zoom) || 1) : 1;
      if (instant) lens.classList.add("instant");
      lens.style.opacity = "1";
      lens.style.width = rect.width / scale + "px";
      lens.style.height = rect.height / scale + "px";
      lens.style.transform = `translate(${(rect.left - box.left) / scale - container.clientLeft}px, ${(rect.top - box.top) / scale - container.clientTop}px)`;
      container.classList.toggle("lens-away", item !== home());
      if (instant) requestAnimationFrame(() => requestAnimationFrame(() => lens.classList.remove("instant")));
    };
    for (const item of items) {
      item.addEventListener("pointerenter", () => place(item));
      item.addEventListener("focus", () => place(item));
      item.addEventListener("pointerdown", () => { place(item); lens.classList.add("pressed"); });
    }
    const release = () => { lens.classList.remove("pressed"); };
    container.addEventListener("pointerup", release);
    container.addEventListener("pointercancel", release);
    container.addEventListener("pointerleave", () => { release(); place(active()); });
    container.addEventListener("focusout", (event) => { if (!container.contains(event.relatedTarget)) place(home()); });
    const settle = () => place(active(), true);
    window.addEventListener("resize", settle);
    if (document.fonts?.ready) document.fonts.ready.then(settle);
    settle();
    return settle;
  }

  /* One collapsible desktop rail for the app and the purchase flow. */
  function rail() {
    if (document.body.classList.contains("flow") && !document.body.hasAttribute("data-workspace")) return;
    const active = document.body.dataset.tab;
    const onProfile = /profil|pengaturan/.test(location.pathname);
    const en = window.AntivePrefs?.lang === "en";
    const aside = document.createElement("aside");
    aside.className = "rail workspace-rail";
    aside.innerHTML = `
      <div class="workspace-brand" id="workspace-brand"><a class="rail-brand" href="beranda.html">${wordmark}</a></div>
      <button class="workspace-toggle" type="button" aria-controls="workspace-brand" aria-expanded="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="3.5" y="5" width="17" height="14" rx="2" stroke="currentColor" stroke-width="1.5"/><path d="M9 5v14M12 10h5m-5 4h3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
        <span class="workspace-toggle-label"></span>
      </button>
      <nav aria-label="${en ? "Main menu (desktop)" : "Menu utama (desktop)"}"><span class="lens" aria-hidden="true"></span>
        ${tabs.map(([id,label,symbol]) => `
          <a class="rail-item" href="${id}.html" aria-label="${label}" title="${label}" ${id===active?'aria-current="page"':""}>
            ${icon(symbol,id===active?"filled":"")}<span class="rail-item-label">${label}</span>
          </a>`).join("")}
      </nav>
      <a class="rail-profile" href="profil.html" aria-label="Profil" title="Profil" ${onProfile?'aria-current="page"':""}>
        <span class="avatar">${icon("person")}</span>
        <span class="rail-item-label"><span class="rail-profile-label">Profil</span><span class="small muted">Keuangan dan pengaturan</span></span>
      </a>`;
    document.querySelector(".app").prepend(aside);
    document.body.classList.add("has-rail");
    const button=aside.querySelector(".workspace-toggle");
    const brand=aside.querySelector(".workspace-brand");
    const labelNode=button.querySelector(".workspace-toggle-label");
    const key="antive-v2-workspace-compact";
    const update=compact=>{
      document.body.classList.toggle("workspace-collapsed",compact);
      brand.hidden=compact;
      button.setAttribute("aria-expanded",String(!compact));
      const label=compact?(en?"Expand navigation":"Lebarkan navigasi"):(en?"Collapse navigation":"Ciutkan navigasi");
      button.setAttribute("aria-label",label);button.title=label;labelNode.textContent=label;
    };
    update(read("localStorage",key)===true);
    const align=glassLens(aside.querySelector("nav"),".rail-item");
    const app = aside.parentElement;
    const canMove = matchMedia("(min-width: 1024px) and (prefers-reduced-motion: no-preference)");
    const motionClass = "workspace-rail-moving";
    let finishTimer;
    const finish = () => {
      clearTimeout(finishTimer);
      document.body.classList.remove(motionClass);
      requestAnimationFrame(align);
    };
    app.addEventListener("transitionend", (event) => {
      if (event.target === app && event.propertyName === "grid-template-columns") finish();
    });
    canMove.addEventListener?.("change", (event) => { if (!event.matches) finish(); });
    button.addEventListener("click",()=>{
      const compact=button.getAttribute("aria-expanded")==="true";
      const animate = canMove.matches && document.documentElement.dataset.layout !== "phone";
      clearTimeout(finishTimer);
      document.body.classList.toggle(motionClass, animate);
      update(compact);
      write("localStorage",key,compact);
      requestAnimationFrame(align);
      if (animate) finishTimer = setTimeout(finish, 320);
    });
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
    const missing = error.status === 404;
    page.innerHTML = `<section class="card stack"><p role="alert" style="margin:0">${escape(missing
      ? "Data ini sudah tidak ada. Mungkin sudah dihapus." : error.message)}</p>
      <button class="btn secondary" type="button">${missing ? "Kembali ke Beranda" : "Coba lagi"}</button></section>`;
    page.querySelector("button").onclick = missing ? () => { location.href = "beranda.html"; } : retry;
  }

  let activeSheet = null;
  let sheetTrigger = null;
  const focusables = 'button:enabled, a[href], input:enabled, select:enabled, textarea:enabled, [tabindex="0"]';

  function closeSheet() {
    if (!activeSheet) return;
    const closed = activeSheet;
    activeSheet.classList.remove("open");
    activeSheet.setAttribute("aria-hidden", "true");
    document.body.classList.remove("sheet-open");
    document.querySelector(".app").inert = false;
    sheetTrigger?.focus();
    activeSheet = null;
    sheetTrigger = null;
    closed.dispatchEvent(new Event("antive:sheetclosed"));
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
    api, state, saveState: save, profileMode, setNickname, startBudget, resumeBudget, today, saveDraft, draft, resultLink, rupiah, numeric, escape, icon,
    day, daysBetween, whenLabel, toast, loading, showError, sheet, closeSheet, settings, saveSettings, applySettings,
    notify, askNotifications, lock, keypad, locale, dateAfter, showWaitReturn, popWaitReturn, runtime: () => runtimeInfo, impulse, cloudLinked,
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
  // A page kept alive behind the Back button may belong to a profile or account that has since changed.
  const owner = () => JSON.stringify([read("localStorage", storageKey)?.profile ?? null, read("localStorage", "antive-cloud-link")?.user ?? null]);
  const ownerAtLoad = owner();
  window.addEventListener("pageshow", (event) => { if (event.persisted && owner() !== ownerAtLoad) location.reload(); });
  if (document.body.dataset.onboarding === "true") {
    // The login page is only for someone without an open budget.
    if (state.profile) location.replace("beranda.html");
  } else {
    // The account page also has to open on a new device, before a profile is chosen.
    if (!state.profile && document.body.dataset.account !== "true") location.replace("onboarding.html");
    header();
    tabbar();
    rail();
    if (settings.appLock && lock.has() && (!read("sessionStorage", unlockedKey) || awayTooLong())) showLock();
    setTimeout(checkReminders, 1500);
  }

  if (document.getElementById("privacy-info")) profileMode().then(async () => {
    const cloudOn = cloudLinked() || Boolean((await window.AntiveCloud?.config().catch(() => null))?.enabled);
    const en = locale === "en-US";
    const linked = cloudLinked();
    const sections = en ? [
      ["Where is my plan processed?", "Purchase text you type is sent to Antive’s server to be read, and guide questions are sent to look up sources. Your budget is not sent: spending room and purchase impact are worked out in this browser."],
      ["What stays in this browser?", `Your balance, income, bills, spending limit, savings goal, nickname, purchase decisions, expenses and settings stay in this browser${cloudOn ? " unless you sign in" : ""}. A purchase draft lasts only for this tab session. A display PIN does not encrypt the data.`],
      ...(cloudOn ? [["If you sign in with Google", `Signing in is optional. When you do, your nickname, budget, purchase checks, decisions and logged expenses are also saved in Antive’s online database (Supabase), together with the email address, name and profile picture link that Google shares when you sign in. Each account can only open its own entries, but the Antive team manages the database and could see them. Rounded figures are fine. In Shared wishes, the other members see the name you choose there, the amounts you log and your notes, never your email. Settings and your PIN stay on this device. To remove everything including the sign-in, use “Delete account” on the Account page. ${linked ? "You are signed in now, so “Delete” below also deletes your online entries." : "You are not signed in, so nothing is saved online from this browser."}`]] : []),
      ["What Antive never asks for", "Antive never asks for access to a bank account or e-wallet, or for account numbers, card numbers or passwords. You type every figure yourself, and Antive never moves money."],
      ["Download or delete", "Export the decisions and expenses you recorded as CSV. Delete removes your budget, history, settings, nickname and PIN. It cannot remove copies you downloaded."]
    ] : [
      ["Di mana rencana diproses?", "Teks pembelian yang kamu ketik dikirim ke server Antive untuk dibaca, dan pertanyaan Panduan dikirim untuk mencari rujukan. Anggaranmu tidak dikirim: ruang belanja dan dampak pembelian dihitung di browser ini."],
      ["Apa yang tinggal di browser?", `Saldo, pemasukan, tagihan, batas belanja, tujuan tabungan, nama panggilan, keputusan belanja, pengeluaran, dan pengaturan tersimpan di browser ini${cloudOn ? ", kecuali kamu masuk" : ""}. Draf cek hanya untuk sesi tab ini. PIN tampilan tidak mengenkripsi data.`],
      ...(cloudOn ? [["Kalau kamu masuk dengan Google", `Masuk itu opsional. Kalau kamu masuk, nama panggilan, anggaran, cek belanja, keputusan, dan pengeluaran yang dicatat juga disimpan di database online Antive (Supabase), bersama alamat email, nama, dan tautan foto profil yang dibagikan Google saat masuk. Setiap akun hanya bisa membuka catatannya sendiri, tetapi tim Antive mengelola database itu dan bisa melihatnya. Angka boleh dibulatkan. Di Keinginan Bareng, anggota lain melihat nama yang kamu pilih di sana, jumlah yang kamu catat, dan catatanmu, tetapi tidak emailmu. Pengaturan dan PIN tetap di perangkat ini. Untuk menghapus semuanya termasuk login, pakai “Hapus akun” di halaman Akun. ${linked ? "Kamu sedang masuk, jadi “Hapus” di bawah juga menghapus catatan online-mu." : "Kamu belum masuk, jadi tidak ada yang disimpan online dari browser ini."}`]] : []),
      ["Yang tidak pernah diminta", "Antive tidak meminta akses rekening bank atau e-wallet, nomor rekening, nomor kartu, atau kata sandi. Semua angka diisi sendiri, dan Antive tidak pernah memindahkan uang."],
      ["Unduh atau hapus", "Unduh keputusan dan pengeluaran yang kamu catat sebagai CSV. Hapus data menghapus anggaran, riwayat, preferensi, nama panggilan, dan PIN. Salinan yang sudah diunduh tetap ada."]
    ];
    document.getElementById("privacy-info").innerHTML = sections.map(([title, body], i) =>
      `<section class="card stack" data-no-i18n><h2 class="h-section">${title}</h2><p>${body}</p>${i === sections.length - 1 ? `<a class="btn secondary" href="pengaturan-aplikasi.html#h-data">${en ? "Open data settings" : "Buka pengaturan data"}</a>` : ""}</section>`).join("");

  }).catch(() => {});
  // Installable app shell (works on localhost and HTTPS).
  if ("serviceWorker" in navigator && window.isSecureContext) {
    window.addEventListener("load", () => navigator.serviceWorker.register("sw.js?v=25", { updateViaCache: "none" }).catch(() => {}));
  }
})();
