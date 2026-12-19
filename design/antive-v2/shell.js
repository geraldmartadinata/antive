/* Antive v2 prototype shell.
   Every screen gets the same top bar and bottom tabs from here, so navigation never changes.
   Screen options are set on <body>:
     data-tab="beranda|cek|ditunda|riwayat"  highlights a tab (main screens)
     data-title="..."                        top bar title (omit on Beranda to show the brand)
     data-back="file.html"                   shows a back arrow instead of the brand
     class="flow"                            focused task: no tabs, a close button returns to Beranda
   Sample numbers come from the backend budget engine (antive/budget.py) for the pilot profiles. */
(function () {
  "use strict";

  const KEY = "antive-v2";
  const TABS = [
    { id: "beranda", label: "Beranda", icon: "home", href: "beranda.html" },
    { id: "cek", label: "Cek", icon: "add_circle", href: "cek.html" },
    { id: "ditunda", label: "Ditunda", icon: "hourglass_top", href: "ditunda.html" },
    { id: "riwayat", label: "Riwayat", icon: "history", href: "riwayat.html" },
  ];

  const PROFILES = {
    pekerja: {
      name: "Amanda Putri", initials: "AP", label: "Pekerja muda", email: "amanda@contoh.id",
      balance: 1700000, room: 600000, flexLimit: 950000, flexSpent: 250000, flexLeft: 700000,
      reserved: 1100000, limitedBy: "balance",
      income: { name: "Gaji", amount: 2700000, on: "Jum, 15 Jan", every: "Bulanan", unit: "hari gaji" },
      due: [
        { name: "Uang kos", amount: 800000, on: "Kam, 14 Jan", kind: "bill" },
        { name: "Setoran dana darurat", amount: 300000, on: "Kam, 14 Jan", kind: "saving" },
      ],
      goal: { name: "Dana darurat", saved: 1800000, target: 3000000 },
      result: {
        days: 17,
        options: [
          { id: "now", title: "Bayar sekarang", when: "Hari ini", fits: false,
            points: [["rose", "Lebih Rp900.000 dari ruang belanjamu"], ["rose", "Uang kos (14 Jan) kurang Rp600.000"], ["rose", "Setoran dana darurat kurang Rp300.000"]] },
          { id: "payday", title: "Bayar saat gajian", when: "Jum, 15 Jan", fits: false,
            points: [["amber", "Lebih Rp550.000 dari batas belanja bulan depan"], ["sage", "Tagihan dan setoran tetap aman"]] },
          { id: "plan", title: "Cicilan 6× Rp300.000", when: "Mulai 25 Jan", fits: true,
            points: [["sage", "Muat di batas belanja tiap bulan (32%)"], ["amber", "Total Rp1.800.000, lebih mahal Rp300.000"]] },
        ],
      },
    },
    mahasiswa: {
      name: "Bima Pratama", initials: "BP", label: "Mahasiswa", email: "bima@contoh.id",
      balance: 410000, room: 245000, flexLimit: 300000, flexSpent: 40000, flexLeft: 260000,
      reserved: 165000, limitedBy: "balance",
      income: { name: "Uang saku", amount: 350000, on: "Jum, 15 Jan", every: "Mingguan", unit: "hari uang saku" },
      due: [
        { name: "Iuran praktikum", amount: 125000, on: "Rab, 13 Jan", kind: "bill" },
        { name: "Setoran dana darurat", amount: 40000, on: "Kam, 14 Jan", kind: "saving" },
      ],
      goal: { name: "Dana darurat", saved: 160000, target: 400000 },
      result: {
        days: 30,
        options: [
          { id: "now", title: "Bayar sekarang", when: "Hari ini", fits: false,
            points: [["rose", "Lebih Rp1.255.000 dari ruang belanjamu"], ["rose", "Iuran praktikum (13 Jan) kurang Rp125.000"], ["rose", "Setoran dana darurat kurang Rp40.000"]] },
          { id: "payday", title: "Bayar saat uang saku masuk", when: "Jum, 15 Jan", fits: false,
            points: [["rose", "Lebih Rp1.200.000 dari batas belanja minggu depan"], ["amber", "Setoran dana darurat 21 Jan kurang Rp40.000"]] },
          { id: "plan", title: "Cicilan 6× Rp300.000", when: "Mulai 25 Jan", fits: true,
            points: [["amber", "Muat, tapi memakai seluruh batas belanja minggu itu"], ["amber", "Total Rp1.800.000, lebih mahal Rp300.000"]] },
        ],
      },
    },
  };

  const DEFAULT_SETTINGS = {
    notifyAsked: false, notifyPaused: false, notifyBills: true, notifyIncome: true, notifyWeekly: false, reminderTime: "19:00",
    defaultWait: "3", showQuestion: true, showIncomeDays: true,
    textSize: "normal", hideAmounts: false, appLock: false,
  };

  const DEFAULT_STATE = {
    onboarded: false,
    settings: DEFAULT_SETTINGS,
    profile: "pekerja",
    draft: { text: "Mau beli HP bekas 1,5jt, bisa cicilan 300rb x 6 bulan mulai 25 Jan", item: "HP bekas", price: 1500000,
             pay: "plan", payment: 300000, months: 6, firstDue: "2027-01-25", upfront: 0, promo: false, urgent: false },
    paused: [
      { id: "p1", item: "Sepatu lari", price: 275000, note: "Flash sale", until: "Selesai", ready: true },
      { id: "p2", item: "Headphone nirkabel", price: 650000, note: "Ingin upgrade", until: "Sab, 13 Jan", ready: false },
    ],
    history: [
      { id: "h1", item: "Jaket denim", price: 420000, action: "skip", on: "8 Jan" },
      { id: "h2", item: "Buku kuliah", price: 120000, action: "buy", on: "5 Jan" },
      { id: "h3", item: "Langganan game", price: 159000, action: "skip", on: "2 Jan" },
    ],
    expenses: [
      { item: "Belanja fleksibel tercatat", amount: 250000, on: "10 Jan", bucket: "Fleksibel" },
    ],
  };

  function load() {
    try { return Object.assign(structuredClone(DEFAULT_STATE), JSON.parse(localStorage.getItem(KEY) || "{}")); }
    catch (error) { return structuredClone(DEFAULT_STATE); }
  }
  function save(state) {
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (error) { /* preview without storage */ }
  }

  const rupiah = (value) => "Rp" + Math.round(value).toLocaleString("id-ID");
  const short = (value) => value >= 1e6 ? "Rp" + (value / 1e6).toLocaleString("id-ID", { maximumFractionDigits: 2 }) + " jt"
    : "Rp" + Math.round(value / 1000).toLocaleString("id-ID") + " rb";
  const escape = (text) => String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const icon = (name, extra = "") => `<span class="icon ${extra}" aria-hidden="true">${name}</span>`;

  const state = load();
  state.settings = Object.assign({}, DEFAULT_SETTINGS, state.settings);

  function applySettings() {
    document.documentElement.classList.toggle("text-large", state.settings.textSize === "large");
    document.body.classList.toggle("hide-amounts", !!state.settings.hideAmounts);
  }
  const profile = () => PROFILES[state.profile] || PROFILES.pekerja;

  function header() {
    const body = document.body;
    const title = body.dataset.title;
    const back = body.dataset.back;
    const flow = body.classList.contains("flow");
    const p = profile();
    const left = back
      ? `<a class="icon-btn" href="${back}" data-back aria-label="Kembali">${icon("arrow_back")}</a>`
      : "";
    const center = title ? `<h1>${escape(title)}</h1>` : `<div class="brand">Antive</div>`;
    const right = flow
      ? `<a class="icon-btn" href="beranda.html" aria-label="Tutup dan kembali ke Beranda">${icon("close")}</a>`
      : `<a class="icon-btn" href="profil.html" aria-label="Profil dan pengaturan"><span class="avatar">${p.initials}</span></a>`;
    const bar = document.createElement("header");
    bar.className = "topbar";
    bar.innerHTML = left + center + right;
    document.querySelector(".app").prepend(bar);
    window.addEventListener("scroll", () => bar.classList.toggle("scrolled", window.scrollY > 4), { passive: true });
  }

  function tabbar() {
    if (document.body.classList.contains("flow")) return;
    const active = document.body.dataset.tab;
    const ready = state.paused.filter((item) => item.ready).length;
    const nav = document.createElement("nav");
    nav.className = "tabbar";
    nav.setAttribute("aria-label", "Menu utama");
    nav.innerHTML = TABS.map((tab) => {
      const current = tab.id === active;
      const dot = tab.id === "ditunda" && ready ? `<span class="badge-dot" aria-label="${ready} siap diputuskan">${ready}</span>` : "";
      return `<a class="tab" href="${tab.href}" ${current ? 'aria-current="page"' : ""}>
        <span class="pill">${icon(tab.icon, current ? "filled" : "")}</span>${tab.label}${dot}</a>`;
    }).join("");
    document.querySelector(".app").append(nav);
  }

  /* Desktop sidebar: the same destinations as the tab bar, plus Profil. CSS shows it from 1024px. */
  function rail() {
    if (document.body.classList.contains("flow")) return;
    const active = document.body.dataset.tab;
    const onProfile = /profil|pengaturan/.test(location.pathname);
    const ready = state.paused.filter((item) => item.ready).length;
    const p = profile();
    const aside = document.createElement("aside");
    aside.className = "rail";
    aside.innerHTML = `
      <a class="rail-brand" href="beranda.html">Antive</a>
      <p class="eyebrow rail-label">Ruang utama</p>
      <nav aria-label="Menu utama (desktop)">
        ${TABS.map((tab, index) => {
          const current = tab.id === active;
          const extra = tab.id === "ditunda" && ready ? `<span class="rail-count">${ready}</span>` : `<span class="rail-index">0${index + 1}</span>`;
          return `<a class="rail-item" href="${tab.href}" ${current ? 'aria-current="page"' : ""}>${icon(tab.icon, current ? "filled" : "")}<span>${tab.label}</span>${extra}</a>`;
        }).join("")}
      </nav>
      <a class="rail-profile" href="profil.html" ${onProfile ? 'aria-current="page"' : ""}>
        <span class="avatar">${p.initials}</span>
        <span><span style="display:block;font-weight:600">${escape(p.name)}</span><span class="small muted">${escape(p.label)}</span></span>
      </a>`;
    document.querySelector(".app").prepend(aside);
    document.body.classList.add("has-rail");
  }

  function toast(message, action) {
    document.querySelectorAll(".toast").forEach((node) => node.remove());
    const node = document.createElement("div");
    node.className = "toast"; node.setAttribute("role", "status");
    node.innerHTML = `<span>${escape(message)}</span>`;
    if (action) {
      const button = document.createElement("button");
      button.type = "button"; button.textContent = action.label;
      button.onclick = () => { node.remove(); action.run(); };
      node.append(button);
    }
    document.body.append(node);
    setTimeout(() => node.remove(), action ? 6000 : 2600);
  }

  /* Decisions are applied at once but can be undone for a few seconds (user control and freedom). */
  function snapshot() { const copy = JSON.parse(JSON.stringify(state)); delete copy.undo; return copy; }
  function restore(copy) { try { localStorage.setItem(KEY, JSON.stringify(copy)); } catch (error) {} location.reload(); }
  function decide(message, change, next) {
    const before = snapshot();
    change();
    if (next) { state.undo = { message, before, page: location.pathname.split("/").pop() }; save(state); location.href = next; }
    else { save(state); toast(message, { label: "Urungkan", run: () => restore(before) }); }
  }
  function showPendingUndo() {
    if (!state.undo) return;
    const { message, before, page } = state.undo;
    delete state.undo; save(state);
    toast(message, { label: "Urungkan", run: () => { try { localStorage.setItem(KEY, JSON.stringify(before)); } catch (error) {} location.href = page || "beranda.html"; } });
  }

  let opener = null;
  function sheet(id, open) {
    document.querySelectorAll(".sheet.open").forEach((node) => { node.classList.remove("open"); node.setAttribute("aria-hidden", "true"); });
    document.body.classList.toggle("sheet-open", open);
    const node = open && document.getElementById(id);
    if (node) {
      opener = document.activeElement;
      node.classList.add("open"); node.setAttribute("aria-hidden", "false");
      setTimeout(() => node.querySelector("button, a, input")?.focus(), 50);
    } else if (opener) { opener.focus?.(); opener = null; }
  }
  const closeSheets = () => sheet(null, false);
  document.addEventListener("click", (event) => {
    const opener = event.target.closest("[data-sheet]");
    if (opener) { event.preventDefault(); sheet(opener.dataset.sheet, true); }
    if (event.target.closest(".scrim, [data-close-sheet]")) closeSheets();
    const backLink = event.target.closest("a[data-back]");
    if (backLink && document.referrer && new URL(document.referrer).pathname !== location.pathname
        && new URL(document.referrer).origin === location.origin && history.length > 1) {
      event.preventDefault(); history.back();
    }
  });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeSheets(); });

  window.Antive = { state, save: () => save(state), profile, PROFILES, rupiah, short, escape, icon, toast, decide, sheet, closeSheets, applySettings, reset() {
    localStorage.removeItem(KEY); location.href = "index.html";
  } };

  if (!state.onboarded && !/onboarding|index/.test(location.pathname)) {
    // Deep link without setup: use the sample profile instead of blocking the screen.
    state.onboarded = true; save(state);
  }
  header();
  tabbar();
  rail();
  applySettings();
  showPendingUndo();
  document.addEventListener("click", (event) => {
    if (document.body.classList.contains("hide-amounts") && event.target.closest('[data-tab="beranda"] .amount, [data-tab="beranda"] .h-display')) {
      event.preventDefault(); document.body.classList.remove("hide-amounts");
    }
  });
})();
