// Translate only the AI fields used by the existing Cek and Hasil screens.
window.AntiveAI = (() => {
  async function post(path, body) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(typeof error.detail === "string" ? error.detail : "Periksa kembali isian dan coba lagi.");
    }
    return response.json();
  }

  const profilePath = () => "/profiles/" + encodeURIComponent(Antive.state.profile);

  async function read(text) {
    const { draft, intent } = await post(profilePath() + "/parse", { text });
    if (intent === "clarify" && draft.question) Antive.toast(draft.question);
    if (intent === "expense") Antive.toast("Ini tampaknya sudah dibayar. Cek ini tidak mencatat pengeluaran.");
    if (draft.confirm_price) Antive.toast("Periksa harga setelah potongan.");
    const plan = draft.installment;
    return {
      item: draft.item, price: draft.price, promo: draft.pressure, urgent: draft.urgent,
      pay: plan ? "plan" : "cash", payment: plan?.payment, months: plan?.months,
      firstDue: plan?.first_due ?? "", upfront: plan?.upfront,
    };
  }

  async function guidance(draft) {
    const { signals } = await post(profilePath() + "/checks/evaluate", {
      item: draft.item, price: draft.price, pressure: draft.promo, urgent: draft.urgent,
      installment: draft.pay === "plan" ? {
        payment: draft.payment, months: draft.months, first_due: draft.firstDue || null, upfront: draft.upfront,
      } : null,
    });
    return post("/guidance", signals);
  }

  return { read, guidance };
})();
