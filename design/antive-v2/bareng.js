/* Shared wishes: several people log what they saved towards one want.
   Everything here lives online only and is read fresh; the database decides who may see or change what
   (supabase/migrations/20261225010000_antive_shared_wishes.sql). Antive records amounts, it never holds money. */
(() => {
  const { rupiah, escape, icon, toast, sheet, closeSheet, state } = Antive;
  const cloud = window.AntiveCloud;
  const en = Antive.locale === "en-US";
  const t = (id, english) => en ? english : id;
  const page = document.getElementById("page");
  const panel = document.getElementById("shared-sheet");
  const MAX = 1e12;
  let me = null;       // signed-in user id
  let shown = "";      // last drawn data, so a refresh without news leaves the page alone
  let timer;

  const problems = {
    invite_invalid: ["Tautan undangan ini sudah tidak berlaku. Minta tautan baru.", "This invite link no longer works. Ask for a new one."],
    wish_full: ["Keinginan ini sudah penuh (maksimal 10 orang).", "This wish is full (10 people at most)."],
    name_taken: ["Nama itu sudah dipakai anggota lain. Pakai nama yang berbeda.", "Another member already uses that name. Choose a different one."],
    too_many_entries: ["Catatanmu di keinginan ini sudah terlalu banyak. Hapus yang tidak perlu dulu.", "You have too many entries in this wish. Delete some first."],
    too_many_wishes: ["Kamu sudah ikut 20 keinginan bareng. Selesaikan atau keluar dari salah satunya dulu.", "You are already in 20 shared wishes. Leave or finish one first."],
    "row-level security": ["Keinginan ini sudah ditutup atau kamu bukan anggotanya lagi.", "This wish is closed, or you are no longer a member."],
  };
  function explain(error) {
    const text = error?.cause?.message || "";
    const known = Object.keys(problems).find((key) => text.includes(key));
    return known ? problems[known][en ? 1 : 0] : cloud.message(error);
  }
  const when = (value) => new Intl.DateTimeFormat(en ? "en-GB" : "id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(value));
  const people = (count) => t(`${count} orang`, `${count} ${count === 1 ? "person" : "people"}`);
  const amountOf = (raw) => /^(?:[1-9]\d*|[1-9]\d{0,2}(?:[.,]\d{3})+)$/.test(raw.trim()) ? Number(raw.replace(/[.,\s]/g, "")) : NaN;
  const heading = (text) => `<h2 class="h-section">${text}</h2>`;
  const note = `<p class="hint" style="margin:0">${icon("info")} ${t("Antive hanya mencatat. Uangnya tetap di rekening atau dompet masing-masing.",
    "Antive only keeps the record. The money stays in each person's own account or wallet.")}</p>`;
  const labels = { bought: t("Sudah dibeli", "Bought"), let_go: t("Dilepas bersama", "Let go together") };

  function show(html, key = "") {
    clearTimeout(timer);
    page.removeAttribute("aria-busy");
    page.innerHTML = html;
    shown = key;
  }
  const waiting = (text) => { page.setAttribute("aria-busy", "true"); page.innerHTML = `<p class="muted" role="status">${text}</p>`; shown = ""; };
  const card = (body) => `<section class="card stack col-6">${body}</section>`;
  function failed(error, again) {
    if (error?.code === "signin") return askSignIn();
    show(card(`${heading(t("Belum bisa dibuka", "This could not be opened"))}<p class="well" role="alert" style="margin:0">${escape(explain(error))}</p>
      <button class="btn primary block" type="button" id="again">${t("Coba lagi", "Try again")}</button>`));
    document.getElementById("again").onclick = again;
  }

  /* One sheet for every form. save() returns nothing on success or throws. */
  function form({ title, text = "", fields = [], action, danger = false, save, body = "" }) {
    panel.innerHTML = `<h2 class="h-section" id="shared-sheet-title" style="font-size:18px">${title}</h2>
      ${text ? `<p class="muted" style="margin:-.5rem 0 0">${text}</p>` : ""}${body}
      <form class="stack" novalidate>${fields.map((field) => `<div class="field"><label for="f-${field.name}">${field.label}</label>
        <input class="input" id="f-${field.name}" name="${field.name}" value="${escape(field.value ?? "")}" maxlength="${field.max || 60}" autocomplete="off" ${field.money ? 'inputmode="numeric"' : ""}>
        ${field.hint ? `<span class="hint">${field.hint}</span>` : ""}</div>`).join("")}
        <p class="well" role="alert" hidden style="margin:0"></p>
        ${action ? `<button class="btn ${danger ? "" : "primary"} block" type="submit" ${danger ? 'style="background:var(--rose);color:#fff"' : ""}>${action}</button>` : ""}
        <button class="btn ghost block" type="button" data-close-sheet>${action ? t("Batal", "Cancel") : t("Tutup", "Close")}</button></form>`;
    const node = panel.querySelector("form"), alert = node.querySelector("[role=alert]"), submit = node.querySelector("[type=submit]");
    node.onsubmit = async (event) => {
      event.preventDefault();
      if (!submit || submit.disabled) return;
      const values = {};
      for (const field of fields) {
        const raw = node.elements[field.name].value.trim();
        values[field.name] = field.money ? amountOf(raw) : raw;
        const wrong = field.money ? !(Number.isSafeInteger(values[field.name]) && values[field.name] <= MAX) : !field.optional && !raw;
        if (wrong) {
          alert.hidden = false;
          alert.textContent = field.money ? t("Isi rupiah utuh, misalnya 50.000.", "Enter a whole rupiah amount, for example 50,000.") : t(`Isi ${field.label.toLowerCase()} dulu.`, `Fill in ${field.label.toLowerCase()} first.`);
          node.elements[field.name].focus();
          return;
        }
      }
      alert.hidden = true; submit.disabled = true; submit.setAttribute("aria-busy", "true");
      try { await save(values); }
      catch (error) { alert.hidden = false; alert.textContent = explain(error); submit.disabled = false; submit.removeAttribute("aria-busy"); }
    };
    sheet("shared-sheet");
  }

  const nickname = () => state.demoNames?.[state.profile] || "";
  const nameField = () => ({ name: "me", label: t("Namamu di sini", "Your name here"), value: nickname(), max: 30,
    hint: t("Dilihat semua anggota. Email kamu tidak ditampilkan.", "Every member sees this. Your email is not shown.") });

  /* ---------- Signed out ---------- */
  function askSignIn() {
    const invited = location.hash.startsWith("#undangan=");
    show(card(`${heading(invited ? t("Kamu diundang nabung bareng", "You are invited to save together") : t("Nabung bareng untuk satu keinginan", "Save together for one want"))}
      <p class="muted" style="margin:0">${t("Buat keinginan bersama, undang teman atau keluarga lewat tautan, lalu catat tabungan masing-masing. Kamu perlu masuk supaya catatannya bisa dibagikan.",
        "Create a shared want, invite friends or family with a link, and log what each of you saves. You need to sign in so the record can be shared.")}</p>
      <button class="btn primary block" type="button" id="sign-in">${icon("login")} ${t("Lanjutkan dengan Google", "Continue with Google")}</button>
      ${note}`));
    document.getElementById("sign-in").onclick = async (event) => {
      const button = event.currentTarget;
      button.disabled = true;
      try { await cloud.signIn("bareng.html" + location.hash); }
      catch (error) { button.disabled = false; toast(cloud.message(error)); }
    };
  }

  /* ---------- List ---------- */
  const total = (entries) => entries.reduce((sum, entry) => sum + entry.amount, 0);
  const progress = (saved, target, name) => `<progress value="${Math.min(saved, target)}" max="${target}" aria-label="${t("Kemajuan", "Progress")} ${escape(name)}"></progress>`;
  async function entriesOf(ids) {
    const rows = [];
    for (;;) {
      const part = await cloud.query((db) => db.from("shared_wish_entries").select("id,wish_id,user_id,amount,note,created_at")
        .in("wish_id", ids).order("created_at", { ascending: false }).order("id").range(rows.length, rows.length + 499));
      rows.push(...part);
      if (part.length < 500) return rows;
    }
  }

  async function list() {
    const [wishes, members] = await Promise.all([
      cloud.query((db) => db.from("shared_wishes").select("id,name,target,status,created_at").order("created_at", { ascending: false })),
      cloud.query((db) => db.from("shared_wish_members").select("wish_id,user_id")),
    ]);
    const entries = wishes.length ? await entriesOf(wishes.map((wish) => wish.id)) : [];
    const key = "list" + JSON.stringify([wishes, members, entries]);
    if (key === shown) return;
    const row = (wish) => {
      const saved = total(entries.filter((entry) => entry.wish_id === wish.id));
      const size = members.filter((member) => member.wish_id === wish.id).length;
      return `<li><a class="card stack" href="#${wish.id}" style="padding:1rem 1.125rem;gap:.75rem;color:inherit;text-decoration:none">
        <span class="between" style="align-items:flex-start"><strong style="overflow-wrap:anywhere">${escape(wish.name)}</strong>
          <span class="badge ${wish.status === "bought" ? "sage" : ""}" style="flex-shrink:0">${wish.status === "saving" ? people(size) : labels[wish.status]}</span></span>
        ${progress(saved, wish.target, wish.name)}
        <span class="between small"><span class="amount">${rupiah(saved)}</span><span class="muted">${t("dari", "of")} ${rupiah(wish.target)}</span></span></a></li>`;
    };
    show(`<div class="between"><p class="muted" style="margin:0">${t("Keinginan yang kamu tabung bersama orang lain.", "Wants you are saving for with other people.")}</p>
        <button class="btn primary" type="button" id="new" style="flex-shrink:0">${icon("add")} ${t("Buat", "New")}</button></div>
      ${wishes.length ? `<ul class="list stack cards-grid">${wishes.map(row).join("")}</ul>`
        : `<div class="empty">${icon("group")}<p style="font-weight:600;color:var(--text);margin:.5rem 0 .25rem">${t("Belum ada keinginan bareng", "No shared wishes yet")}</p>
          <p style="margin:0">${t("Buat satu, lalu bagikan tautannya ke orang yang mau ikut nabung.", "Create one, then share its link with whoever wants to save along.")}</p></div>`}
      ${note}`, key);
    document.getElementById("new").onclick = () => create();
  }

  function create(draft = {}) {
    form({ title: t("Keinginan bareng baru", "New shared wish"), action: t("Buat keinginan", "Create wish"),
      fields: [{ name: "wish", label: t("Mau beli apa?", "What do you want to buy?"), value: draft.item?.slice(0, 60) },
        { name: "target", label: t("Target (Rp)", "Target (Rp)"), money: true, max: 20, value: draft.price ? Number(draft.price).toLocaleString(en ? "en-US" : "id-ID") : "" }, nameField()],
      save: async ({ wish, target, me: name }) => {
        const id = await cloud.query((db) => db.rpc("create_shared_wish", { wish_name: wish, wish_target: target, my_name: name }));
        closeSheet(); location.hash = id;
      } });
  }

  /* ---------- One wish ---------- */
  async function detail(id) {
    const [[wish], members, entries] = await Promise.all([
      cloud.query((db) => db.from("shared_wishes").select("id,name,target,status,created_at").eq("id", id)),
      cloud.query((db) => db.from("shared_wish_members").select("user_id,display_name,role,joined_at").eq("wish_id", id).order("joined_at").order("user_id")),
      entriesOf([id]),
    ]);
    if (location.hash !== "#" + id) return;
    if (!wish) {
      show(card(`${heading(t("Keinginan ini tidak ada", "This wish is not available"))}<p class="muted" style="margin:0">${t("Mungkin sudah dihapus, atau kamu bukan anggotanya lagi.", "It may have been deleted, or you are no longer a member.")}</p>
        <a class="btn primary block" href="#">${t("Lihat semua", "See all")}</a>`));
      return;
    }
    const key = JSON.stringify([wish, members, entries]);
    if (key === shown) return;
    const saved = total(entries), left = wish.target - saved, open = wish.status === "saving";
    const owner = members.find((member) => member.user_id === me)?.role === "owner";
    const nameOf = (user) => members.find((member) => member.user_id === user)?.display_name || t("Mantan anggota", "Former member");
    const past = total(entries.filter((entry) => !members.some((member) => member.user_id === entry.user_id)));
    const member = (row) => `<li class="row"><span class="avatar person-initial" aria-hidden="true">${escape([...row.display_name][0].toUpperCase())}</span>
      <span class="grow"><strong class="title" style="overflow-wrap:anywhere">${escape(row.display_name)}${row.user_id === me ? ` <span class="muted">(${t("kamu", "you")})</span>` : ""}</strong>
        ${row.role === "owner" ? `<span class="sub" style="display:block">${t("Pembuat", "Owner")}</span>` : ""}</span>
      <strong class="amount">${rupiah(total(entries.filter((entry) => entry.user_id === row.user_id)))}</strong>
      ${owner && row.user_id !== me ? `<button class="icon-btn" type="button" data-remove="${row.user_id}" aria-label="${t("Keluarkan", "Remove")} ${escape(row.display_name)}">${icon("person_remove")}</button>` : ""}</li>`;
    const entry = (row) => `<li class="row"><span class="leading">${icon("savings")}</span><span class="grow"><strong class="title" style="overflow-wrap:anywhere">${escape(nameOf(row.user_id))}${row.user_id === me ? ` <span class="muted">(${t("kamu", "you")})</span>` : ""}</strong>
        <span class="sub" style="display:block;overflow-wrap:anywhere">${when(row.created_at)}${row.note ? " · " + escape(row.note) : ""}</span></span>
      <strong class="amount">+${rupiah(row.amount)}</strong>
      ${open && row.user_id === me ? `<button class="icon-btn" type="button" data-undo="${row.id}" aria-label="${t("Hapus catatan", "Delete entry")} ${rupiah(row.amount)}">${icon("close")}</button>` : ""}</li>`;
    const button = (act, symbol, label) => `<button class="btn secondary" type="button" data-act="${act}">${icon(symbol)} ${label}</button>`;
    show(`<a class="btn ghost" href="#" style="align-self:flex-start;justify-self:start;padding-inline:0">${icon("arrow_back")} ${t("Semua keinginan bareng", "All shared wishes")}</a>
      <section class="card stack col-6" aria-labelledby="wish-name">
        <div class="between" style="align-items:flex-start"><h2 class="h-section" id="wish-name" style="font-size:22px;line-height:28px;overflow-wrap:anywhere">${escape(wish.name)}</h2>
          ${open ? "" : `<span class="badge ${wish.status === "bought" ? "sage" : ""}">${labels[wish.status]}</span>`}</div>
        <p class="shared-total" style="margin:0"><strong class="amount">${rupiah(saved)}</strong><span class="muted">${t("dari", "of")} ${rupiah(wish.target)}</span></p>
        ${progress(saved, wish.target, wish.name)}
        <p style="margin:0" class="small muted">${left > 0 ? t(`${Math.floor(saved / wish.target * 100)}% terkumpul, kurang ${rupiah(left)}.`, `${Math.floor(saved / wish.target * 100)}% saved, ${rupiah(left)} to go.`)
          : t("Target tercapai. Masih mau? Putuskan bareng sebelum beli.", "Target reached. Still want it? Decide together before buying.")}</p>
        ${open ? `<button class="btn primary block" type="button" data-act="save">${icon("add")} ${t("Catat tabungan", "Log savings")}</button>` : ""}
        ${note}
      </section>
      <section class="stack col-6" aria-labelledby="members"><div class="section-head" style="margin:0;align-items:center"><h2 class="h-section" id="members">${t("Anggota", "Members")} (${members.length})</h2>
          ${owner && open ? button("invite", "person_add", t("Undang", "Invite")) : ""}</div>
        <ul class="list card flush">${members.map(member).join("")}${past ? `<li class="row"><span class="leading">${icon("person_off")}</span><span class="grow"><span class="title">${t("Mantan anggota", "Former members")}</span></span><strong class="amount">${rupiah(past)}</strong></li>` : ""}</ul></section>
      <section class="stack col-6" aria-labelledby="entries"><h2 class="h-section" id="entries">${t("Catatan tabungan", "Savings log")}</h2>
        ${entries.length ? `<ul class="list card flush">${entries.map(entry).join("")}</ul>` : `<p class="well small" style="margin:0">${t("Belum ada tabungan yang dicatat.", "No savings logged yet.")}</p>`}</section>
      <section class="stack col-6" aria-labelledby="manage"><h2 class="h-section" id="manage">${t("Kelola", "Manage")}</h2>
        <div class="hstack" style="flex-wrap:wrap">${owner ? (open ? button("edit", "edit", t("Ubah", "Edit")) + button("bought", "check", t("Sudah dibeli", "Bought")) + button("let_go", "spa", t("Lepas", "Let go"))
          : button("saving", "undo", t("Buka lagi", "Reopen"))) : ""}
          ${button("leave", "logout", t("Keluar dari keinginan", "Leave wish"))}${owner ? button("remove", "delete", t("Hapus", "Delete")) : ""}</div></section>`, key);

    const redraw = async () => { closeSheet(); await detail(id); };
    const update = (values) => cloud.query((db) => db.from("shared_wishes").update(values).eq("id", id));
    const leaveUser = (user) => cloud.query((db) => db.from("shared_wish_members").delete().eq("wish_id", id).eq("user_id", user));
    const acts = {
      save() {
        const request = crypto.randomUUID(); // the same entry if a slow connection makes someone press twice
        form({ title: t("Catat tabungan", "Log savings"), text: t("Catat jumlah yang sudah kamu sisihkan sendiri.", "Log an amount you have already set aside yourself."), action: t("Simpan catatan", "Save entry"),
          fields: [{ name: "amount", label: t("Jumlah (Rp)", "Amount (Rp)"), money: true, max: 20 }, { name: "note", label: t("Catatan (opsional)", "Note (optional)"), optional: true, max: 100 }],
          save: async ({ amount, note: text }) => {
            await cloud.query((db) => db.from("shared_wish_entries").upsert({ id: request, wish_id: id, amount, note: text || null }, { onConflict: "id", ignoreDuplicates: true }));
            await redraw(); toast(t("Tabungan tercatat.", "Savings logged."));
          } });
      },
      invite: () => invite(id, wish.name),
      edit: () => form({ title: t("Ubah keinginan", "Edit wish"), action: t("Simpan perubahan", "Save changes"),
        fields: [{ name: "name", label: t("Nama", "Name"), value: wish.name }, { name: "target", label: t("Target (Rp)", "Target (Rp)"), money: true, max: 20, value: wish.target.toLocaleString(en ? "en-US" : "id-ID") }],
        save: async (values) => { await update(values); await redraw(); } }),
      bought: () => form({ title: t("Tandai sudah dibeli?", "Mark as bought?"), text: t("Catatan tabungan dikunci. Kamu bisa membukanya lagi nanti.", "The savings log is locked. You can reopen it later."), action: t("Sudah dibeli", "Bought"),
        save: async () => { await update({ status: "bought" }); await redraw(); } }),
      let_go: () => form({ title: t("Lepas keinginan ini?", "Let this wish go?"), text: t("Sepakati dulu dengan anggota lain. Catatan dikunci dan setiap orang tetap memegang uangnya sendiri.", "Agree with the others first. The log is locked and everyone keeps their own money."), action: t("Lepas bersama", "Let go together"),
        save: async () => { await update({ status: "let_go" }); await redraw(); } }),
      saving: async () => { try { await update({ status: "saving" }); await detail(id); } catch (error) { toast(explain(error)); } },
      leave: () => form({ title: t("Keluar dari keinginan ini?", "Leave this wish?"), danger: true, action: t("Keluar", "Leave"),
        text: members.length === 1 ? t("Kamu satu-satunya anggota, jadi keinginan ini ikut terhapus.", "You are the only member, so this wish will be deleted.")
          : t("Jumlah yang sudah kamu catat tetap ada sebagai “Mantan anggota”.", "Amounts you logged stay under “Former members”.") + (owner ? " " + t("Anggota terlama menjadi pembuat yang baru.", "The longest-standing member becomes the owner.") : ""),
        save: async () => { await leaveUser(me); closeSheet(); location.hash = ""; } }),
      remove: () => form({ title: t("Hapus untuk semua orang?", "Delete for everyone?"), danger: true, action: t("Hapus selamanya", "Delete forever"),
        text: t("Keinginan dan semua catatan tabungannya hilang untuk semua anggota. Ini tidak bisa dibatalkan.", "The wish and its whole savings log disappear for every member. This cannot be undone."),
        save: async () => { await cloud.query((db) => db.from("shared_wishes").delete().eq("id", id)); closeSheet(); location.hash = ""; } }),
    };
    page.querySelectorAll("[data-act]").forEach((node) => { node.onclick = acts[node.dataset.act]; });
    page.querySelectorAll("[data-undo]").forEach((node) => { node.onclick = () => form({ title: t("Hapus catatan ini?", "Delete this entry?"), danger: true, action: t("Hapus", "Delete"),
      save: async () => { await cloud.query((db) => db.from("shared_wish_entries").delete().eq("id", node.dataset.undo)); await redraw(); } }); });
    page.querySelectorAll("[data-remove]").forEach((node) => { node.onclick = () => form({ title: t(`Keluarkan ${escape(nameOf(node.dataset.remove))}?`, `Remove ${escape(nameOf(node.dataset.remove))}?`), danger: true, action: t("Keluarkan", "Remove"),
      text: t("Mereka tidak bisa melihat keinginan ini lagi, dan tautan undangan yang sekarang berhenti berlaku. Jumlah yang sudah dicatat tetap ada.", "They can no longer see this wish, and the current invite link stops working. Amounts they logged stay."),
      save: async () => {
        // Replace the link first: with the old one, the removed person could simply join again.
        await cloud.query((db) => db.rpc("shared_wish_invite", { wish: id, renew: true }));
        await leaveUser(node.dataset.remove); await redraw();
      } }); });
  }

  async function invite(id, name, renew = false) {
    try {
      const [{ code, expires_at }] = await cloud.query((db) => db.rpc("shared_wish_invite", { wish: id, renew }));
      const url = new URL("bareng.html#undangan=" + code, location.href).href;
      form({ title: t("Undang nabung bareng", "Invite to save together"),
        text: t(`Siapa pun yang punya tautan ini bisa bergabung sampai ${when(expires_at)}. Kirim hanya ke orang yang kamu ajak.`, `Anyone with this link can join until ${when(expires_at)}. Only send it to people you want to invite.`),
        body: `<div class="shared-link"><input class="input" id="invite-url" readonly value="${escape(url)}" aria-label="${t("Tautan undangan", "Invite link")}"><button class="btn secondary" type="button" id="copy">${t("Salin", "Copy")}</button></div>
          ${navigator.share ? `<button class="btn primary block" type="button" id="share">${icon("share")} ${t("Bagikan", "Share")}</button>` : ""}
          <button class="btn ghost block" type="button" id="renew">${t("Buat tautan baru, matikan yang lama", "Make a new link, stop the old one")}</button>` });
      const field = document.getElementById("invite-url");
      document.getElementById("copy").onclick = async () => {
        try { await navigator.clipboard.writeText(url); toast(t("Tautan disalin.", "Link copied.")); }
        catch { field.focus(); field.select(); }
      };
      const share = document.getElementById("share");
      if (share) share.onclick = () => navigator.share({ title: "Antive", text: t(`Yuk nabung bareng untuk ${name}`, `Let's save together for ${name}`), url }).catch(() => {});
      document.getElementById("renew").onclick = async (event) => { event.currentTarget.disabled = true; await invite(id, name, true); toast(t("Tautan baru siap.", "New link ready.")); };
    } catch (error) { toast(explain(error)); }
  }

  /* ---------- Invited ---------- */
  async function invited(code) {
    const [found] = await cloud.query((db) => db.rpc("preview_shared_wish", { code }));
    if (found?.joined) return location.replace("#" + found.id);
    if (!found) {
      show(card(`${heading(t("Undangan tidak berlaku", "Invite not valid"))}<p class="muted" style="margin:0">${problems.invite_invalid[en ? 1 : 0]}</p><a class="btn primary block" href="#">${t("Lihat keinginan bareng", "See shared wishes")}</a>`));
      return;
    }
    show(card(`${heading(t("Kamu diundang nabung bareng", "You are invited to save together"))}
      <p style="margin:0;overflow-wrap:anywhere">${t(`<strong>${escape(found.owner_name)}</strong> mengajakmu menabung untuk <strong>${escape(found.name)}</strong>, target ${rupiah(found.target)}.`,
        `<strong>${escape(found.owner_name)}</strong> invited you to save for <strong>${escape(found.name)}</strong>, target ${rupiah(found.target)}.`)} ${people(found.members)}${t(" sudah ikut.", found.members === 1 ? " is in." : " are in.")}</p>
      <button class="btn primary block" type="button" id="join">${t("Gabung", "Join")}</button><a class="btn ghost block" href="#">${t("Nanti saja", "Not now")}</a>${note}`));
    document.getElementById("join").onclick = () => form({ title: t("Gabung", "Join"), action: t("Gabung", "Join"), fields: [nameField()],
      save: async ({ me: name }) => {
        const id = await cloud.query((db) => db.rpc("join_shared_wish", { code, my_name: name }));
        closeSheet(); location.replace("#" + id);
      } });
  }

  /* ---------- Routing and refresh ---------- */
  async function open(quiet = false) {
    clearTimeout(timer);
    const hash = location.hash.slice(1);
    if (!quiet) waiting(t("Memuat…", "Loading…"));
    try {
      if (!(await cloud.config()).enabled) {
        show(card(`${heading(t("Belum tersedia", "Not available yet"))}<p class="muted" style="margin:0">${t("Keinginan Bareng butuh penyimpanan online yang belum aktif di sini.", "Shared wishes need online storage, which is not switched on here.")}</p>
          <a class="btn secondary block" href="cek.html">${t("Catat keinginan sendiri", "Log your own want")}</a>`));
        return;
      }
      const active = await cloud.session();
      if (!active) return askSignIn();
      if (!cloud.linked()) { sessionStorage.setItem("antive-cloud-return", "bareng.html" + location.hash); location.replace("akun.html"); return; }
      me = active.user.id;
      const code = /^undangan=([a-z0-9]{32})$/i.exec(hash)?.[1];
      if (hash.startsWith("undangan=")) await invited(code || "");
      else if (/^[0-9a-f-]{36}$/.test(hash)) await detail(hash);
      else {
        await list();
        if (hash === "baru") {
          let draft = {};
          try { draft = JSON.parse(sessionStorage.getItem("antive-v2-share")) || {}; } catch { /* start empty */ }
          sessionStorage.removeItem("antive-v2-share");
          history.replaceState(null, "", "bareng.html");
          create(draft);
        }
      }
      // Others may be adding savings right now.
      if (!hash.startsWith("undangan=")) timer = setTimeout(poll, 20000);
    } catch (error) {
      if (quiet) timer = setTimeout(poll, 40000); else failed(error, () => open());
    }
  }
  function poll() {
    if (document.hidden || document.body.classList.contains("sheet-open")) { timer = setTimeout(poll, 20000); return; }
    open(true);
  }
  window.addEventListener("hashchange", () => { closeSheet(); open(); window.scrollTo(0, 0); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden && !document.body.classList.contains("sheet-open") && shown) open(true); });
  open();
})();
