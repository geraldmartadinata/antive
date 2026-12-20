(() => {
  "use strict";
  const query = document.getElementById("guide-query");
  const choices = document.getElementById("guide-examples");
  if (!query || !choices) return;

  const en = document.documentElement.lang.startsWith("en");
  if (en) {
    query.placeholder = query.dataset.placeholderEn;
    for (const element of document.querySelectorAll("[data-guide-en]")) {
      element.textContent = element.dataset.guideEn;
    }
    for (const label of document.querySelectorAll("#guide-examples-label, label[for=guide-query]")) {
      label.textContent = label.dataset.en;
    }
    for (const button of choices.querySelectorAll("button[data-en]")) {
      button.textContent = button.dataset.en;
    }
  }
  choices.addEventListener("click", event => {
    const button = event.target.closest("button[data-query]");
    if (!button || !choices.contains(button)) return;
    const sample = en ? button.dataset.queryEn : button.dataset.query;
    query.value = sample;
    query.focus();
    query.setSelectionRange(sample.length, sample.length);
    query.dispatchEvent(new Event("input", {bubbles: true}));
  });

  const form = document.getElementById("guide-form");
  const box = document.getElementById("guide-answer");
  const button = form?.querySelector("button[type=submit]");
  if (!form || !box || !button) return;
  const t = (id, english) => en ? english : id;

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const value = query.value.trim();
    if (!value || value.length > 500 || button.disabled) return;
    button.disabled = true;
    box.setAttribute("aria-busy", "true");
    box.textContent = t("Mencari rujukan…", "Finding references…");
    try {
      const response = await fetch("/api/ai/search", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({text: value}),
        signal: AbortSignal.timeout(8000),
      });
      if (!response.ok) throw new Error("guidance unavailable");
      const result = await response.json();
      box.replaceChildren();
      const message = document.createElement("p");
      const answered = result.status === "answered" && typeof result.answer === "string" && !!result.answer.trim();
      message.lang = answered && result.language === "en" ? "en" : answered ? "id" : document.documentElement.lang;
      message.textContent = answered ? result.answer : t(
        "Belum ada rujukan yang cukup untuk pertanyaan ini. Coba salah satu contoh di atas.",
        "I couldn’t find a reliable reference for that question. Try one of the examples above."
      );
      box.append(message);
      if (!answered) return;
      for (const ref of (Array.isArray(result.citations) ? result.citations.slice(0,3) : [])) {
        if (!ref || typeof ref.url !== "string" || typeof ref.title !== "string") continue;
        let url;
        try { url = new URL(ref.url); } catch { continue; }
        if (url.protocol !== "https:") continue;
        const link = document.createElement("a");
        link.href = url.href;
        link.textContent = ref.title;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.className = "journal-link";
        box.append(link);
      }
    } catch {
      box.textContent = t("Panduan belum tersedia. Coba lagi.", "Guidance is unavailable. Try again.");
    } finally {
      box.removeAttribute("aria-busy");
      button.disabled = false;
    }
  });
})();
