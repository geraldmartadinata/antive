/* Online saving for signed-in users of the public site.

   localStorage stays the copy every page reads and writes, so Antive works the same signed out or
   offline. When someone signs in, this file keeps that copy and their rows in Supabase in step:
   - each local change is marked "dirty" until the database confirms it;
   - then the account's rows are read back, and they replace everything that isn't dirty.
   If two devices change the same entry, the one that reaches the database last wins.

   Row Level Security in the database, not this file, keeps accounts apart
   (supabase/migrations). Theme, language, PIN and reminders stay on the device. */
(() => {
  "use strict";

  const LINK = "antive-cloud-link";          // { user, email, synced_at } once data belongs to an account
  const DIRTY = "antive-cloud-dirty:";       // + local key => token of the change
  const SESSION = "antive-cloud-session";    // written by the auth client
  const RETURN = "antive-cloud-return";      // page to reopen after Google
  const LIVE = "antive-v2-live";             // shell.js state: active profile and nicknames
  const TEMPLATES = ["utama"];                // one budget per person
  const PAGE = 500;
  const CHUNK = 50;

  const read = (key) => { try { return JSON.parse(localStorage.getItem(key) || "null"); } catch { return null; } };
  const write = (key, value) => localStorage.setItem(key, JSON.stringify(value));
  const keys = (prefix) => Object.keys(localStorage).filter((key) => key.startsWith(prefix));
  // jsonb does not keep key order, so compare values rather than text.
  const canonical = (value) => Array.isArray(value) ? "[" + value.map(canonical).join(",") + "]"
    : value && typeof value === "object"
      ? "{" + Object.keys(value).sort().filter((key) => value[key] !== undefined)
        .map((key) => JSON.stringify(key) + ":" + canonical(value[key])).join(",") + "}"
      : JSON.stringify(value ?? null);

  const patterns = {
    check: /^antive-journal-v1:(utama):(.+)$/,
    expense: /^antive-v2-expense:(utama):(.+)$/,
    budget: /^antive-v2-budget:(utama)$/,
    name: /^name:(utama)$/,
  };
  function parse(key) {
    for (const [kind, pattern] of Object.entries(patterns)) {
      const match = pattern.exec(key);
      if (match) return { kind, template: match[1], id: match[2], key };
    }
    return null;
  }
  const checkKey = (row) => `antive-journal-v1:${row.template}:${row.id}`;
  const expenseKey = (row) => `antive-v2-expense:${row.template}:${row.id}`;
  const budgetKey = (template) => "antive-v2-budget:" + template;
  const names = () => read(LIVE)?.demoNames || {};
  const localRecords = () => [...keys("antive-journal-v1:"), ...keys("antive-v2-expense:")].filter(parse);
  const localBudgets = () => keys("antive-v2-budget:").filter(parse);

  const linked = () => Boolean(read(LINK)?.user);
  const dirtyKeys = () => keys(DIRTY).map((key) => key.slice(DIRTY.length)).filter(parse);
  const token = () => Date.now().toString(36) + Math.random().toString(36).slice(2);
  function mark(key) { if (parse(key)) localStorage.setItem(DIRTY + key, token()); }

  class CloudError extends Error { constructor(code, cause) { super(code); this.code = code; this.cause = cause; } }

  /* ---------- Connection ---------- */
  let configRequest, connection;
  function config() {
    configRequest ||= fetch("/api/cloud/config", { signal: AbortSignal.timeout(8000) })
      .then((response) => response.status === 404 ? { enabled: false } : response.ok ? response.json() : Promise.reject(new CloudError("offline")))
      .catch((error) => { configRequest = null; throw error instanceof CloudError ? error : new CloudError("offline", error); });
    return configRequest;
  }
  const library = () => window.supabase ? Promise.resolve() : new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "vendor/supabase-client.js?v=1";
    script.onload = resolve;
    script.onerror = () => { script.remove(); reject(new CloudError("offline")); };
    document.head.append(script);
  });
  function connect() {
    connection ||= (async () => {
      const { enabled, url, key } = await config();
      if (!enabled) throw new CloudError("disabled");
      await library();
      const auth = new window.supabase.AuthClient({
        url: url + "/auth/v1", headers: { apikey: key }, storageKey: SESSION,
        flowType: "pkce", detectSessionInUrl: true, persistSession: true, autoRefreshToken: true,
      });
      const db = new window.supabase.PostgrestClient(url + "/rest/v1", {
        headers: { apikey: key },
        fetch: async (input, init = {}) => {
          const { data } = await auth.getSession();
          if (!data.session) throw new CloudError("signin");
          const headers = new Headers(init.headers);
          headers.set("Authorization", "Bearer " + data.session.access_token);
          return fetch(input, { ...init, headers, signal: init.signal || AbortSignal.timeout(15000) });
        },
      });
      return { auth, db };
    })().catch((error) => { connection = null; throw error; });
    return connection;
  }
  async function session() {
    const { auth } = await connect();
    const { data, error } = await auth.getSession();
    if (error && !data?.session) {
      if (error.name === "AuthRetryableFetchError") throw new CloudError("offline", error);
      return null;
    }
    return data.session;
  }

  /* ---------- Database calls ---------- */
  // PostgREST answers with { error, status }; status 0 means the request never got an answer.
  async function run(query) {
    const { data, error, status } = await query;
    if (!error) return data;
    if (status === 401 || /\bsignin\b/.test(error.message || "")) throw new CloudError("signin", error);
    if (!status || status >= 500 || status === 429) throw new CloudError("offline", error);
    throw new CloudError("rejected", error);
  }
  async function readAll(db, table, columns, order) {
    const rows = [];
    for (;;) {
      let query = db.from(table).select(columns);
      for (const column of order) query = query.order(column);
      const page = await run(query.range(rows.length, rows.length + PAGE - 1));
      rows.push(...page);
      if (page.length < PAGE) return rows;
    }
  }

  function toRow({ kind, template, id, key }) {
    if (kind === "name") return names()[template] ? { template, nickname: names()[template] } : null;
    const value = read(key);
    if (!value) return null;
    if (kind === "budget") return { template, overrides: value };
    if (kind === "check") return { template, id, document: value };
    return { template, id, spent_on: value.on, item: value.item, amount: value.amount, bucket: value.bucket, recorded_at: value.recorded_at };
  }

  async function push(db) {
    const jobs = dirtyKeys().map((key) => ({ ...parse(key), token: localStorage.getItem(DIRTY + key) }))
      .map((job) => ({ ...job, row: toRow(job) }));
    const done = (job) => { if (localStorage.getItem(DIRTY + job.key) === job.token) localStorage.removeItem(DIRTY + job.key); };
    jobs.filter((job) => !job.row).forEach(done);
    const waiting = jobs.filter((job) => job.row);
    if (!waiting.length) return 0;

    // Checks and expenses point at their profile row, so it has to exist first.
    const templates = [...new Set(waiting.map((job) => job.template))].map((template) => ({ template }));
    await run(db.from("budget_profiles").upsert(templates, { onConflict: "user_id,template", ignoreDuplicates: true }));

    let refused = 0;
    async function send(table, conflict, group) {
      if (!group.length) return;
      try {
        await run(db.from(table).upsert(group.map((job) => job.row), { onConflict: conflict }));
        group.forEach(done);
      } catch (error) {
        if (error.code !== "rejected") throw error;
        // One bad entry must not block the rest: find it, keep it on this device and count it.
        if (group.length === 1) { refused += 1; console.warn("Antive: entry not saved online", error.cause); return; }
        const half = group.length >> 1;
        await send(table, conflict, group.slice(0, half));
        await send(table, conflict, group.slice(half));
      }
    }
    const tables = { budget: ["budget_profiles", "user_id,template"], name: ["budget_profiles", "user_id,template"],
      check: ["purchase_checks", "user_id,template,id"], expense: ["expenses", "user_id,template,id"] };
    for (const [kind, [table, conflict]] of Object.entries(tables)) {
      const group = waiting.filter((job) => job.kind === kind);
      for (let start = 0; start < group.length; start += CHUNK) await send(table, conflict, group.slice(start, start + CHUNK));
    }
    return refused;
  }

  async function pull(db) {
    const [profiles, checks, expenses] = await Promise.all([
      readAll(db, "budget_profiles", "template,nickname,overrides", ["template"]),
      readAll(db, "purchase_checks", "template,id,document", ["template", "id"]),
      readAll(db, "expenses", "template,id,spent_on,item,amount,bucket,recorded_at", ["template", "id"]),
    ]);
    return { profiles, checks, expenses };
  }

  // Runs without awaiting anything, so no page can write halfway through.
  function apply({ profiles, checks, expenses }) {
    // Rows of the former sample profiles are never shown, so they are not copied into this browser.
    const current = (row) => TEMPLATES.includes(row.template);
    profiles = profiles.filter(current); checks = checks.filter(current); expenses = expenses.filter(current);
    const wanted = new Map();
    for (const row of checks) wanted.set(checkKey(row), row.document);
    for (const row of expenses) wanted.set(expenseKey(row), { id: row.id, on: row.spent_on, item: row.item, amount: row.amount,
      bucket: row.bucket, local: true, recorded_at: new Date(row.recorded_at).toISOString() });
    for (const row of profiles) if (row.overrides && Object.keys(row.overrides).length) wanted.set(budgetKey(row.template), row.overrides);

    const dirty = new Set(dirtyKeys());
    let changed = false;
    for (const [key, value] of wanted) {
      if (dirty.has(key) || canonical(read(key)) === canonical(value)) continue;
      write(key, value); changed = true;
    }
    for (const key of [...localRecords(), ...localBudgets()]) {
      if (wanted.has(key) || dirty.has(key)) continue;
      localStorage.removeItem(key); changed = true;
    }
    const live = read(LIVE) || { profile: null, layout: "auto" };
    const demoNames = { ...live.demoNames };
    for (const template of TEMPLATES) {
      if (dirty.has("name:" + template)) continue;
      const nickname = profiles.find((row) => row.template === template)?.nickname;
      if (nickname) demoNames[template] = nickname; else delete demoNames[template];
    }
    if (canonical(demoNames) !== canonical(live.demoNames || {})) {
      write(LIVE, { ...live, demoNames }); changed = true;
      if (window.Antive) window.Antive.state.demoNames = demoNames;
    }
    return changed;
  }

  /* ---------- Sync ---------- */
  let status = { state: linked() ? "idle" : "off", refused: 0 };
  function report(next) {
    status = { ...status, ...next };
    document.dispatchEvent(new CustomEvent("antive:cloud", { detail: { ...status } }));
    return status;
  }
  // One tab at a time, so two tabs never push and pull over each other.
  const exclusive = (task) => navigator.locks ? navigator.locks.request("antive-cloud", task) : task();
  const sync = () => exclusive(async () => {
    const link = read(LINK);
    if (!link?.user) return report({ state: "off", changed: false });
    report({ state: "saving", changed: false });
    try {
      const active = await session();
      if (active?.user.id !== link.user) throw new CloudError("signin");
      const { db } = await connect();
      const refused = await push(db);
      const changed = apply(await pull(db));
      write(LINK, { ...link, synced_at: new Date().toISOString() });
      return report({ state: "saved", refused, changed });
    } catch (error) {
      const code = error.code === "signin" || error.code === "disabled" ? error.code
        : error.code === "rejected" ? "error" : "offline";
      if (code === "error") console.warn("Antive: online save failed", error.cause || error);
      return report({ state: code, changed: false });
    }
  });

  let timer;
  // Pages call this just before they store something.
  function changing(key) {
    if (!linked()) return;
    mark(key);
    clearTimeout(timer);
    timer = setTimeout(sync, 500);
  }

  /* ---------- Account ---------- */
  // "back" is the page to open after signing in, for example an invite.
  async function signIn(back = "") {
    const { auth } = await connect();
    const { data, error } = await auth.signInWithOAuth({ provider: "google", options: { skipBrowserRedirect: true,
      redirectTo: new URL("akun.html", location.href).href, queryParams: { prompt: "select_account" } } });
    if (error || !data?.url) throw new CloudError("offline", error);
    if (back) sessionStorage.setItem(RETURN, back);
    location.replace(data.url); // the sign-in page does not stay behind the Back button
  }
  function takeReturn() {
    const back = sessionStorage.getItem(RETURN) || "";
    sessionStorage.removeItem(RETURN);
    return /^(beranda|bareng)\.html(#[\w=-]*)?$/.test(back) ? back : "";
  }

  function clearLocal() {
    // By prefix, so rows an older version stored under the former sample profiles go too.
    for (const key of [...keys("antive-journal-v1:"), ...keys("antive-v2-expense:"), ...keys("antive-v2-budget:"), ...keys(DIRTY)]) localStorage.removeItem(key);
    localStorage.removeItem(LIVE);
    for (const key of Object.keys(sessionStorage)) if (key.startsWith("antive-v2-")) sessionStorage.removeItem(key);
  }

  // A browser that already belongs to this account needs no question.
  function pendingChoice(user) {
    if (read(LINK)?.user === user.id) return null;
    const records = localRecords().length, budgets = localBudgets().length;
    return records || budgets ? { records, budgets } : null;
  }

  async function adopt(choice) {
    const active = await session();
    if (!active) throw new CloudError("signin");
    const { user } = active;
    if (read(LINK)?.user !== user.id) {
      if (choice === "merge") {
        // The account's budget and nickname win; this browser only fills what is missing there.
        const { db } = await connect();
        const saved = await readAll(db, "budget_profiles", "template,nickname,overrides", ["template"]);
        const has = (template, field) => Boolean(saved.find((row) => row.template === template)?.[field]);
        for (const key of keys(DIRTY)) localStorage.removeItem(key);
        for (const key of localRecords()) mark(key);
        for (const template of TEMPLATES) {
          if (localStorage.getItem(budgetKey(template)) && !has(template, "overrides")) mark(budgetKey(template));
          if (names()[template] && !has(template, "nickname")) mark("name:" + template);
        }
      } else {
        const live = read(LIVE);
        clearLocal();
        if (live?.profile && TEMPLATES.includes(live.profile)) write(LIVE, { ...live, demoNames: {} });
      }
      write(LINK, { user: user.id, email: user.email || "", synced_at: null });
    }
    const result = await sync();
    if (result.state === "saved") chooseProfile();
    return result;
  }

  // Opens the account's budget. Null when the account has none yet.
  function chooseProfile() {
    const live = read(LIVE) || { demoNames: {}, layout: "auto" };
    const profile = localBudgets().length ? TEMPLATES[0] : null;
    write(LIVE, { ...live, profile });
    if (window.Antive) window.Antive.state.profile = profile;
    return profile;
  }

  async function signOut({ force = false } = {}) {
    const result = await sync();
    if (!force && dirtyKeys().length) throw new CloudError("unsaved");
    return exclusive(async () => {
      // Signing out must clear this browser even when the server cannot be reached.
      try { await (await connect()).auth.signOut({ scope: "local" }); } catch { /* the local copy still goes */ }
      clearTimeout(timer);
      clearLocal();
      localStorage.removeItem(LINK);
      localStorage.removeItem(SESSION);
      return result;
    });
  }

  // Backing out of the first sign-in: this browser's own entries stay exactly as they were.
  async function leave() {
    const { auth } = await connect();
    await auth.signOut({ scope: "local" }).catch(() => {});
    localStorage.removeItem(SESSION);
  }

  // Deletes the account's rows first. If that fails nothing is removed anywhere.
  async function wipe() {
    const link = read(LINK);
    if (!link?.user) return;
    await exclusive(async () => {
      const active = await session();
      if (active?.user.id !== link.user) throw new CloudError("signin");
      const { db } = await connect();
      await run(db.from("budget_profiles").delete().eq("user_id", link.user)); // checks and expenses go with it
      clearTimeout(timer);
      for (const key of keys(DIRTY)) localStorage.removeItem(key);
    });
  }

  // Removes the sign-in itself; the database deletes everything that belongs to it.
  async function deleteAccount() {
    await exclusive(async () => {
      if (!await session()) throw new CloudError("signin");
      const { auth, db } = await connect();
      await run(db.rpc("delete_my_account"));
      clearTimeout(timer);
      clearLocal();
      localStorage.removeItem(LINK);
      await auth.signOut({ scope: "local" }).catch(() => {});
      localStorage.removeItem(SESSION);
    });
  }

  // For pages that live online only (bareng.js): run((db) => db.from(...)...)
  const query = async (build) => run(build((await connect()).db));

  const messages = {
    offline: ["Belum bisa terhubung ke penyimpanan online. Coba lagi.", "Could not reach online storage. Try again."],
    signin: ["Sesi masukmu sudah berakhir. Masuk lagi di halaman Akun.", "Your sign-in has expired. Sign in again on the Account page."],
    disabled: ["Penyimpanan online belum aktif.", "Online storage is not switched on yet."],
    unsaved: ["Masih ada perubahan yang belum tersimpan online.", "Some changes are not saved online yet."],
    rejected: ["Penyimpanan online menolak permintaan ini.", "Online storage refused this request."],
  };
  const message = (error) => (messages[error?.code] || messages.offline)[window.AntivePrefs?.lang === "en" ? 1 : 0];

  window.AntiveCloud = Object.freeze({
    config, session, signIn, signOut, leave, deleteAccount, takeReturn, query, pendingChoice, adopt, sync, wipe, changing, linked, message,
    link: () => read(LINK), status: () => ({ ...status }), unsaved: () => dirtyKeys().length,
    owner: (error) => error instanceof CloudError,
  });

  /* ---------- Keep pages current ---------- */
  if (document.body?.dataset.account === "true") return; // akun.html runs its own flow
  let touched = false;
  const touch = () => { touched = true; };
  for (const type of ["pointerdown", "keydown", "input"]) document.addEventListener(type, touch, { passive: true });
  async function refresh() {
    if (!linked() || document.hidden) return;
    const { changed } = await sync();
    if (!changed || !["beranda", "ditunda", "riwayat"].includes(document.body.dataset.tab) || document.body.dataset.onboarding) return;
    // Redraw a list that is only being looked at; never pull a page from under someone's hands.
    if (!touched) location.reload();
    else {
      const en = window.AntivePrefs?.lang === "en";
      window.Antive?.toast(en ? "Newer data arrived from your account." : "Ada data baru dari akunmu.",
        { label: en ? "Reload" : "Muat ulang", run: () => location.reload() });
    }
  }
  window.addEventListener("load", () => setTimeout(refresh, 300));
  window.addEventListener("online", refresh);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { touched = false; refresh(); } });
})();
