(() => {
  "use strict";
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const desktop = matchMedia("(min-width: 900px) and (hover: hover) and (pointer: fine)");
  const stagedEntry = () => desktop.matches && document.documentElement.dataset.layout !== "phone";
  const release = () => document.documentElement.classList.remove("entry-pending");
  const canReveal = typeof IntersectionObserver === "function" &&
    typeof MutationObserver === "function" && typeof Element.prototype.animate === "function";
  const start = () => {
    try {
      startReveal(motion);
    } finally {
      release();
    }
    startExamples();
  };
  if (document.readyState === "loading") {
    if (canReveal && !motion.matches && stagedEntry()) document.documentElement.classList.add("entry-pending");
    document.addEventListener("DOMContentLoaded", start, {once:true});
  } else {
    start();
  }

  function startReveal(motion) {
    const root = document.querySelector("main") ||
      (document.body.hasAttribute("data-onboarding") && document.querySelector(".app"));
    if (!root || typeof IntersectionObserver !== "function" ||
        typeof MutationObserver !== "function" || !Element.prototype.animate) return;

    // Reveal content groups, not their icons or controls separately. Fixed
    // navigation, the result island and live feedback never get this animation.
    const bodyHomeSelector = "body[data-tab=beranda] main > section:first-child:not(.card)";
    const unit = [
      ".card", ".option", ".empty", ".ledger-review-head", ".history-heading",
      ".history-sections .chips", ".section-head", "main > p.muted",
      bodyHomeSelector,
      "section.stack > h2.h-section", ".check-progress", ".check-intro",
      ".check-step > .motion-field", ".check-examples", ".check-step > .check-fields",
      ".check-step > .pay-field", ".check-step > .check-plan", ".check-step > .check-extras",
      ".check-step > .check-fx", ".check-actions > .check-controls",
      "body[data-tab=cek] main > .steps", "#write > .field", "#write > div:has(> #examples)",
      "#confirm > .field", "body.flow main > .result-progress",
      ".intro-wordmark", ".intro .poem", ".intro .promises",
      ".intro .grow > h1", ".intro .grow > p.muted", ".intro .grow > .stack",
      ".intro .choice", ".intro .grow > .field", ".intro .grow > .well"
    ].join(",");
    const skipped = '[role="alert"], [role="status"], [aria-live], .action-bar, .sheet';
    const played = new WeakSet(), observed = new WeakSet(), outside = new WeakSet(), active = new Map();
    const usable = target => target.isConnected && !played.has(target) &&
      !target.closest("[hidden], [inert]");
    const finishObservation = target => {
      played.add(target);
      io.unobserve(target);
      observed.delete(target);
      outside.delete(target);
    };
    const play = (targets, stagger, lead, compact = false) => {
      let order = 0;
      for (const target of targets) {
        if (!usable(target)) continue;
        finishObservation(target);
        if (motion.matches || document.hidden || target.contains(document.activeElement)) continue;
        const delay = compact ? 0 : lead + Math.min(order++, 4) * stagger;
        const frames = compact ? [{translate:"0 6px"}, {translate:"0 0"}]
          : [{opacity:0, translate:"0 10px"}, {opacity:1, translate:"0 0"}];
        const effect = target.animate(frames, {duration:compact ? 160 : 320, delay,
          fill:compact ? "none" : "backwards", easing:"cubic-bezier(.23,1,.32,1)"});
        active.set(target, effect);
        effect.onfinish = effect.oncancel = () => active.delete(target);
      }
    };
    const io = new IntersectionObserver(entries => {
      if (stagedEntry()) {
        play(entries.filter(entry => entry.isIntersecting).map(entry => entry.target), 50, 0);
        return;
      }
      for (const {target, isIntersecting} of entries) {
        if (!usable(target)) continue;
        if (!isIntersecting) {
          outside.add(target);
        } else if (outside.has(target)) {
          // Mobile motion is a small lift only for a card genuinely entered
          // from offscreen. It never delays or dims a first visible card.
          play([target], 0, 0, true);
        } else {
          finishObservation(target);
        }
      }
    }, {threshold:0});

    const observe = target => {
      if (observed.has(target) || played.has(target) || target.closest(skipped) ||
          target.parentElement?.closest(unit) || (!stagedEntry() && target.matches(".intro-wordmark"))) return;
      observed.add(target);
      io.observe(target);
    };
    const forget = target => {
      if (target.isConnected) return; // An in-place move is not a new reveal.
      if (observed.delete(target)) io.unobserve(target);
      outside.delete(target);
      active.get(target)?.cancel();
    };
    const visit = (node, each) => {
      if (node.nodeType !== 1) return; // Ignore typewriter text-node churn.
      if (node.matches(unit)) each(node);
      node.querySelectorAll(unit).forEach(each);
    };

    // IntersectionObserver callbacks may land after the first paint. Measure
    // only newly discovered groups before releasing the start mask (or before
    // the browser paints an asynchronously rendered group), not on scroll.
    const prepare = targets => {
      if (!stagedEntry()) {
        for (const target of targets) observe(target);
        return;
      }
      const viewport = document.documentElement;
      const visible = [];
      for (const target of targets) {
        observe(target);
        if (document.hidden || !observed.has(target) || !usable(target)) continue;
        const rect = target.getBoundingClientRect();
        if (rect.width && rect.height && rect.top < viewport.clientHeight &&
            rect.bottom > 0 && rect.left < viewport.clientWidth && rect.right > 0) visible.push(target);
      }
      play(visible, 100, 45);
    };
    const changes = new MutationObserver(records => {
      const incoming = new Set();
      for (const rec of records) {
        if (rec.type === "attributes") {
          if (!rec.target.hidden) visit(rec.target, node => incoming.add(node));
          continue;
        }
        rec.removedNodes.forEach(node => visit(node, forget));
        rec.addedNodes.forEach(node => visit(node, node => incoming.add(node)));
      }
      if (incoming.size) prepare(incoming);
    });
    changes.observe(root, stagedEntry()
      ? {childList:true, subtree:true, attributes:true, attributeFilter:["hidden"]}
      : {childList:true, subtree:true});
    prepare(root.querySelectorAll(unit));

    // Cancel before a focused control can become invisible. OS motion
    // preference changes also cancel effects that are still in their delay.
    const revealForInteraction = event => {
      for (const [target, effect] of active) if (target.contains(event.target)) effect.cancel();
    };
    root.addEventListener("focusin", revealForInteraction);
    root.addEventListener("pointerdown", revealForInteraction, {passive:true});
    const cancelAnimations = () => { for (const effect of active.values()) effect.cancel(); };
    motion.addEventListener("change", () => { if (motion.matches) cancelAnimations(); });
    desktop.addEventListener("change", () => { if (!stagedEntry()) cancelAnimations(); });
  }

  function startExamples() {
    const typeMs = 1500, holdMs = 2000, eraseMs = 500, blankMs = 250;
    const holdEnd = typeMs + holdMs, eraseEnd = holdEnd + eraseMs;
    const loopMs = eraseEnd + blankMs;
    const purchaseExamples = [
      ["Mau beli sepatu Rp500 ribu, bayar tunai", "I want to buy shoes for Rp500,000 in cash"],
      ["Mau beli HP Rp4 juta, cicil Rp500 ribu x 8 bulan", "I want to buy a phone for Rp4 million in 8 monthly payments of Rp500,000"],
      ["Mau beli ransel 450 ribu setelah gajian", "I want to buy a backpack for Rp450,000 after payday"],
      ["Headphone diskon jadi 650 ribu, mau beli", "I want to buy headphones for Rp650,000 on sale"],
      ["Kipas rusak, perlu beli pengganti 385 ribu", "I need to buy a replacement fan for Rp385,000"],
      ["Mending laptop bekas 3 juta atau baru 5 juta?", "A used laptop for Rp3m or a new one for Rp5m?"],
      ["Kemarin sudah bayar servis motor 180 ribu", "Yesterday I paid for a motorcycle service for Rp180,000"],
    ];

    function nextExample(seen, recent) {
      // Only examples that actually appeared count as seen or recently shown.
      const weights = purchaseExamples.flatMap((_, index) => {
        if (recent.includes(index)) return [];
        const weight = seen.size === 0 ? (index < 2 ? 6 : 1) : (seen.has(index) ? 1 : 4);
        return [[index, weight]];
      });
      let ticket = Math.random() * weights.reduce((total, [,weight]) => total + weight, 0);
      for (const [index, weight] of weights) {
        ticket -= weight;
        if (ticket < 0) return index;
      }
      return weights.at(-1)[0];
    }

    for (const wrapper of document.querySelectorAll(".motion-field")) {
      const field = wrapper.querySelector("textarea");
      const hint = wrapper.querySelector(".motion-example");
      if (!field || !hint || !field.placeholder) continue;
      const purchaseCarousel = field.id === "text" && document.body.dataset.tab === "cek";
      const language = document.documentElement.lang.startsWith("en") ? 1 : 0;
      // Reuse the vetted bilingual search examples without adding new controls.
      // Start with the budget prompt instead of showing FOMO on every fresh load.
      const guidePrompts = field.id === "guide-query"
        ? Array.from(document.querySelectorAll("#guide-examples button[data-query]"),
            button => language ? button.dataset.queryEn : button.dataset.query).filter(Boolean)
        : [];
      const guideStart = Math.max(0, guidePrompts.indexOf(field.placeholder));
      const carousel = purchaseCarousel || guidePrompts.length > 1;
      const segmenter = typeof Intl.Segmenter === "function"
        ? new Intl.Segmenter(document.documentElement.lang, {granularity:"grapheme"}) : null;
      const split = text => segmenter ? Array.from(segmenter.segment(text), cell => cell.segment) : Array.from(text);
      const choices = purchaseCarousel
        ? purchaseExamples.map(pair => split(pair[language] + "…"))
        : guidePrompts.map(split);
      const seen = new Set(), recent = [];
      let characters = split(field.placeholder), index = 0, guideIndex = guideStart, recorded = false, cycle = 0;

      const choose = () => {
        index = purchaseCarousel ? nextExample(seen, recent) : guideIndex;
        characters = choices[index];
        recorded = false;
      };
      let frame = 0, started = 0, suspended = false, shown = false;
      const eligible = () => !motion.matches && document.visibilityState === "visible" &&
        !shown && !suspended && document.activeElement !== field && field.value === "" && !field.closest("[hidden], [inert]");

      const reset = () => {
        if (frame) cancelAnimationFrame(frame);
        frame = 0;
        wrapper.removeAttribute("data-example");
        hint.hidden = true;
        hint.removeAttribute("data-caret");
        hint.textContent = "";
      };

      const step = now => {
        // One example, then the plain placeholder: text that keeps moving would need a pause button.
        if (now - started >= loopMs) shown = true;
        if (!eligible()) { reset(); return; }
        const elapsed = carousel ? Math.max(0, now - started) % loopMs : (now - started + loopMs) % loopMs;
        if (carousel) {
          const reached = Math.floor(Math.max(0, now - started) / loopMs);
          if (reached !== cycle) { cycle = reached; choose(); }
        }
        const caret = elapsed < typeMs ? "solid" : elapsed < eraseEnd ? "blink" : null;
        if (caret && hint.getAttribute("data-caret") !== caret) hint.setAttribute("data-caret", caret);
        else if (!caret) hint.removeAttribute("data-caret");
        const size = characters.length;
        const visible = elapsed < typeMs ? Math.floor(size * elapsed / typeMs)
          : elapsed < holdEnd ? size
          : elapsed < eraseEnd ? size - Math.floor(size * (elapsed - holdEnd) / eraseMs) : 0;
        if (carousel && !recorded && visible) {
          if (purchaseCarousel) {
            seen.add(index);
            recent.push(index);
            if (recent.length > 2) recent.shift();
          } else {
            guideIndex = (index + 1) % choices.length;
          }
          recorded = true;
        }
        const next = characters.slice(0, visible).join("");
        if (hint.textContent !== next) hint.textContent = next;
        frame = requestAnimationFrame(step);
      };

      const start = () => {
        if (frame || !eligible()) return;
        if (carousel) { cycle = 0; choose(); }
        started = performance.now();
        hint.hidden = false;
        wrapper.setAttribute("data-example", "");
        frame = requestAnimationFrame(step);
      };
      const stopForEditing = () => {
        suspended = true;
        wrapper.setAttribute("data-editing", "");
        reset();
      };
      field.addEventListener("pointerdown", stopForEditing, {passive:true});
      field.addEventListener("focus", stopForEditing);
      field.addEventListener("input", stopForEditing);
      field.addEventListener("blur", () => {
        suspended = false;
        wrapper.removeAttribute("data-editing");
        start();
      });
      document.addEventListener("visibilitychange", () => { if (document.hidden) reset(); else start(); });
      motion.addEventListener("change", () => { if (motion.matches) reset(); else start(); });
      start();
    }
  }
})();
