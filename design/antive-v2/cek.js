(() => {
  const { api, state, draft, saveDraft, numeric, toast } = Antive;
  const byId = (id) => document.getElementById(id);
  const next = byId("next");
  const notice = byId("parse-notice");
  const decimal = (value) => String(value ?? "").replace(/\D/g, "");
  const format = (value) => Number.isSafeInteger(value) ? numeric(value) : "";
  const fieldAmount = (id) => {
    const digits = decimal(byId(id).value);
    return digits ? Number(digits) : null;
  };
  const maxPrice = 1e12;
  let step = 1;
  let pay = "cash";
  let today = null;
  let reading = false;

  function setNotice(message) {
    notice.textContent = message || "";
    notice.hidden = !message;
  }

  const validAmount = (value, min) => Number.isSafeInteger(value) && value >= min && value <= maxPrice;

  function check() {
    if (step === 1) {
      next.disabled = reading || byId("text").value.trim().length < 3;
      return;
    }
    const item = byId("item").value.trim();
    const price = fieldAmount("price");
    const priceReady = validAmount(price, 0);
    byId("price-warn").hidden = priceReady;
    byId("price").classList.toggle("missing", !priceReady);
    const missing = [];
    if (pay === "plan") {
      if (!validAmount(fieldAmount("payment"), 1)) missing.push("cicilan per bulan");
      const months = Number(byId("months").value);
      if (!Number.isInteger(months) || months < 1 || months > 60) missing.push("jumlah bulan (1–60)");
      const date = byId("first").value;
      if (!date || (today && date <= today)) missing.push("tanggal pertama setelah hari ini");
      if (!validAmount(fieldAmount("upfront"), 0)) missing.push("biaya awal (isi 0 bila tidak ada)");
    }
    byId("plan-warn").hidden = !missing.length;
    byId("plan-warn-text").textContent = missing.length ? "Periksa " + missing.join(", ") + "." : "";
    next.disabled = !item || !priceReady || Boolean(missing.length) || !today;
  }

  function setPay(value) {
    pay = value;
    document.querySelectorAll("[data-pay]").forEach((button) =>
      button.setAttribute("aria-pressed", String(button.dataset.pay === value)));
    byId("plan").hidden = value !== "plan";
    check();
  }

  function show(value) {
    step = value;
    byId("write").hidden = step !== 1;
    byId("confirm").hidden = step !== 2;
    byId("back").hidden = step !== 2;
    byId("s1").className = step === 1 ? "step current" : "step done";
    byId("s2").className = step === 2 ? "step current" : "step";
    byId("s1").setAttribute("aria-current", step === 1 ? "step" : "false");
    byId("s2").setAttribute("aria-current", step === 2 ? "step" : "false");
    next.textContent = step === 1 ? "Lanjut" : "Lihat dampaknya";
    window.scrollTo(0, 0);
    byId(step === 1 ? "text" : "item").focus({ preventScroll: true });
    check();
  }

  function fill(purchase = {}) {
    byId("item").value = purchase.item || "";
    byId("price").value = format(purchase.price);
    byId("promo").checked = Boolean(purchase.pressure);
    byId("urgent").checked = Boolean(purchase.urgent);
    const terms = purchase.installment;
    byId("payment").value = format(terms?.payment);
    byId("months").value = terms?.months ?? "";
    byId("first").value = terms?.first_due || "";
    byId("upfront").value = format(terms?.upfront);
    document.querySelector('[data-read="item"]').hidden = !purchase.item;
    document.querySelector('[data-read="price"]').hidden = purchase.price == null;
    setPay(terms ? "plan" : "cash");
  }

  async function loadProfile() {
    const error = byId("profile-error");
    try {
      const profile = await api.profile();
      today = profile.budget.today;
      byId("first").min = new Date(Date.parse(today) + 86400000).toISOString().slice(0, 10);
      error.hidden = true;
      check();
    } catch {
      error.hidden = false;
    }
  }

  byId("retry-profile").onclick = loadProfile;
  byId("text").addEventListener("input", check);
  byId("item").addEventListener("input", check);
  for (const id of ["price", "payment", "upfront"]) {
    byId(id).addEventListener("input", () => {
      byId(id).value = format(fieldAmount(id));
      check();
    });
  }
  byId("first").addEventListener("input", check);
  byId("months").addEventListener("input", () => {
    byId("months").value = decimal(byId("months").value).slice(0, 2);
    check();
  });

  document.querySelectorAll("[data-pay]").forEach((button) =>
    button.addEventListener("click", () => setPay(button.dataset.pay)));
  document.querySelectorAll("#examples button").forEach((button) =>
    button.addEventListener("click", () => {
      byId("text").value = "Mau beli " + button.textContent.trim();
      check();
      byId("text").focus();
    }));

  byId("manual").onclick = () => {
    setNotice("");
    fill();
    show(2);
  };
  byId("back").onclick = () => { setNotice(""); show(1); };

  next.onclick = async () => {
    if (step === 1) {
      const text = byId("text").value;
      reading = true;
      check();
      setNotice("Membaca rencana belanja…");
      try {
        const { intent, draft: purchase } = await api.preview(text);
        if (step !== 1 || text !== byId("text").value) return;
        fill(purchase);
        if (intent === "expense") {
          setNotice("Teks ini tampaknya pengeluaran yang sudah dibayar. Catat pengeluaran tersebut dari Riwayat, atau ubah isian untuk cek rencana baru.");
        } else {
          setNotice(purchase.question || (purchase.confirm_price ? "Periksa harga setelah potongan." : ""));
        }
        show(2);
      } catch (error) {
        if (step === 1 && text === byId("text").value) {
          setNotice(error.status === 422
            ? "Coba tulis barang dan harga tanpa data pribadi. Anda juga bisa isi manual."
            : "Pembacaan otomatis belum tersedia. Coba lagi atau pilih Isi manual.");
        }
      } finally {
        reading = false;
        if (step === 1 && text !== byId("text").value) setNotice("");
        check();
      }
      return;
    }

    const purchase = {
      item: byId("item").value.trim(), price: fieldAmount("price"),
      pressure: byId("promo").checked, urgent: byId("urgent").checked,
      installment: pay === "plan" ? {
        payment: fieldAmount("payment"), months: Number(byId("months").value),
        first_due: byId("first").value, upfront: fieldAmount("upfront"),
      } : null,
    };
    try {
      saveDraft(purchase);
      location.href = "hasil.html";
    } catch (error) { toast(error.message); }
  };

  const previous = draft();
  if (new URLSearchParams(location.search).get("edit") === "1" && previous) {
    fill(previous.purchase);
    show(2);
  }
  if (state.profile) loadProfile();
  check();

  // Leaving mid-check loses typed input, so confirm first (error prevention).
  document.querySelector('.topbar a[aria-label^="Tutup"]')?.addEventListener("click", (event) => {
    if (step === 2 || byId("text").value.trim()) {
      event.preventDefault();
      Antive.sheet("discard-sheet");
    }
  });
})();
