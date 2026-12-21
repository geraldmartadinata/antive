(() => {
  "use strict";
  const {api,state,draft,saveDraft,numeric,rupiah,toast,day} = Antive;
  const $ = id => document.getElementById(id);
  const copy = (id,en) => window.AntivePrefs?.lang === "en" ? en : id;
  const next = $("next"), notice = $("parse-notice"), status = $("check-status");
  const payButtons = [...document.querySelectorAll("[data-pay]")];
  const paymentMethods=["cash","paylater","credit"];
  const financed=method=>method==="paylater" || method==="credit";
  let itemEdited=false, priceEdited=false, unresolvedPlan=false;
  const dialog = $("socratic-dialog");
  const dialogForm = $("socratic-form");
  const dialogQuestion = $("socratic-question");
  const dialogOptions = $("socratic-options");
  const dialogNext = $("socratic-next");
  const socratic = window.AntiveSocratic;
  const regretLab = window.AntiveRegretLab;
  let regret = null, labAnswers = null;
  const followupRules = window.AntiveContextFollowups;
  const dialogInstruction = $("socratic-instruction");
  const agreement = [
    ["Sangat tidak setuju", "Strongly disagree"],
    ["Tidak setuju", "Disagree"],
    ["Agak tidak setuju", "Somewhat disagree"],
    ["Agak setuju", "Somewhat agree"],
    ["Setuju", "Agree"],
    ["Sangat setuju", "Strongly agree"],
  ];
  const statements = {
    planned: ["Saya sudah merencanakan pembelian ini sebelum hari ini.",
      "I had planned this purchase before today."],
    urge: ["Dorongan saya untuk membeli barang ini sekarang terasa kuat.",
      "I feel a strong urge to buy this item now."],
    pressure: ["Promo atau tren membuat saya ingin membeli barang ini lebih cepat.",
      "A promotion or trend makes me want to buy this item sooner."],
    compared: ["Saya sudah membandingkan barang ini dengan pilihan lain.",
      "I have compared this item with other options."],
    considerTomorrow: ["Kalau penawaran ini masih sama besok, saya tetap akan mempertimbangkan barang ini.",
      "If this offer stayed the same tomorrow, I would still consider this item."],
  };
  const contextItems = {
    cash_gap: {
      prompt: ["Apakah kamu punya rencana menutup kekurangannya tanpa mengganggu tagihan atau kebutuhan pokok?",
        "Do you have a plan to cover the shortfall without affecting bills or essentials?"],
      yes: ["Ada rencana", "I have a plan"], no: ["Belum ada rencana", "I don’t have a plan yet"],
    },
    financing_detail: {
      prompt: ["Sudah mengecek total tagihan, tanggal pembayaran, dan apakah kebutuhan pokok tetap aman?",
        "Have you checked the total cost, payment dates and whether you can still cover essentials?"],
      yes: ["Sudah saya cek", "I’ve checked"], no: ["Belum saya cek", "I haven’t checked yet"],
    },
    replacement: {
      prompt: ["Apakah perangkat yang dipakai sekarang masih bisa menjalankan fungsi utama yang kamu butuhkan?",
        "Can your current device still do the main things you need it for?"],
      phone: ["Apakah ponsel yang dipakai sekarang masih bisa menjalankan fungsi utama yang kamu butuhkan?",
        "Can your current phone still do the main things you need it for?"],
      yes: ["Masih bisa", "It still can"],
      no: ["Tidak bisa atau belum punya", "It can’t, or I don’t have one"],
    },
    no_promo: {
      prompt: ["Tanpa promo atau tren itu, apakah kamu masih akan mempertimbangkan barang ini?",
        "Without that promotion or trend, would you still consider this item?"],
      yes: ["Masih saya pertimbangkan", "I’d still consider it"],
      no: ["Tidak akan saya pertimbangkan", "I wouldn’t consider it"],
    },
    near_term_use: {
      prompt: ["Apakah kamu sudah tahu kapan dan untuk apa barang ini pertama kali akan dipakai?",
        "Do you know when and what you’ll first use this item for?"],
      yes: ["Sudah tahu", "I know when and how"], no: ["Belum tahu", "I don’t know yet"],
    },
  };
  let reflection = null, followup = null, reflectionBudget = null, profileLoad = 0;

  function answerValue() {
    if (!reflection) return null;
    const raw = dialogOptions.querySelector("input:checked")?.value;
    return typeof raw==="string" && /^[0-5]$/.test(raw) ? Number(raw) : null;
  }

  function confirmedPurchase() {
    const basePayment=financed(pay) ? amount("payment") : null;
    const monthlyFee=financed(pay) ? amount("monthly-fee") : null;
    const term=termValue();
    return {basePayment,monthlyFee,payload:{
      item:$("item").value.trim(),price:amount("price"),pressure:$("promo").checked,urgent:$("urgent").checked,
      installment:financed(pay) ? {
        payment:basePayment===null ? null : basePayment+(monthlyFee??0),
        months:Number.isInteger(term) ? term : null, first_due:$("first").value||null, upfront:amount("upfront"),
      } : null,
    }};
  }

  function planFollowups(context) {
    const budget=reflectionBudget && reflectionBudget.profileId===state.profile ? reflectionBudget.budget : null;
    return followupRules?.plan({budget,purchase:confirmedPurchase().payload,paymentMethod:pay,context})||[];
  }

  function pendingAnswer() {
    const answer=answerValue(), phase=reflection && socratic.nextQuestion(reflection);
    if (answer===null || !phase) return null;
    const context={...reflection,[phase]:answer};
    const state=socratic.analyze(context);
    if (state.status==="invalid") return null;
    return {context,state,questions:state.status==="ready"&&!labAnswers ? planFollowups(context) : []};
  }

  function followupAnswer() {
    const raw=dialogOptions.querySelector("input:checked")?.value;
    return raw==="yes" ? true : raw==="no" ? false : null;
  }

  function regretAnswer() {
    const question=regretLab.next(regret,english() ? "en" : "id");
    const value=dialogOptions.querySelector("input:checked")?.value;
    return question && regretLab.answer(regret,question.purpose,value);
  }

  function updateDialogAction() {
    if (regret) {
      const answered=regretAnswer();
      dialogNext.disabled=!answered;
      dialogNext.textContent=answered && regretLab.finish(answered)
        ? copy("Lanjut ke indeks", "Continue to index") : copy("Lanjut", "Continue");
      return;
    }
    const answered=followup ? null : pendingAnswer();
    const complete=followup
      ? followupAnswer()!==null && followup.index===followup.questions.length-1
      : answered?.state.status==="ready" && answered.questions.length===0;
    dialogNext.disabled=followup ? followupAnswer()===null : !answered;
    dialogNext.textContent = complete
      ? copy("Lihat dampaknya", "See impact") : copy("Lanjut", "Continue");
  }

  function drawOptions(options) {
    dialogOptions.replaceChildren();
    for (const [value, [optionID, optionEN]] of options) {
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "radio";
      input.name = "socratic-answer";
      input.value = String(value);
      input.required = true;
      const text = document.createElement("span");
      text.textContent = copy(optionID, optionEN);
      label.append(input, text);
      dialogOptions.append(label);
    }
    updateDialogAction();
    if (dialog.open) dialogQuestion.focus({preventScroll:true});
  }

  function drawQuestion() {
    const phase = socratic.nextQuestion(reflection);
    if (!phase) return;
    const [id, en] = statements[phase];
    const index = socratic.order.indexOf(phase) + 1;
    $("socratic-step").textContent=(labAnswers
      ? copy("2/2 · Indeks impulsif · Pertanyaan ", "2/2 · Impulse index · Question ")
      : copy("Indeks impulsif · Pertanyaan ", "Impulse index · Question ")) + index;
    dialogQuestion.textContent = copy(id, en);
    dialogInstruction.textContent=copy("Pilih tingkat persetujuanmu. Indeks bukan peluang menyesal.",
      "Choose how much you agree. This index isn’t a probability of regret.");
    drawOptions(agreement.entries());
  }

  function drawFollowup() {
    const {kind}=followup.questions[followup.index];
    const prompt=contextItems[kind];
    const item=$("item").value;
    const isPhone=/\b(?:iphone(?=\b|\d)|(?:smartphone|handphone|phone|ponsel|hp|telepon genggam)\b)/i.test(item) && !/\b(?:laptop|macbook|chromebook|tablet|ipad)\b/i.test(item);
    const question=prompt.phone && isPhone ? prompt.phone : prompt.prompt;
    $("socratic-step").textContent=copy("Pertanyaan tambahan ", "Follow-up question ")+
      (followup.index+1)+copy(" dari ", " of ")+followup.questions.length;
    dialogQuestion.textContent=copy(...question);
    dialogInstruction.textContent=copy("Pilih jawaban yang paling sesuai.", "Choose the answer that fits best.");
    drawOptions([["yes",prompt.yes],["no",prompt.no]]);
  }

  function drawRegretQuestion() {
    const current=regretLab.next(regret,english() ? "en" : "id");
    if (!current) return;
    $("socratic-step").textContent=copy("1/2 · Refleksi barang · Pertanyaan ", "1/2 · Item reflection · Question ")+(regret.trace.length+1);
    dialogQuestion.textContent=current.question;
    dialogInstruction.textContent=copy("Pilihan pertanyaan memakai data simulasi, bukan prediksi perilaku.",
      "Question selection uses synthetic examples, not a prediction of your behavior.");
    drawOptions(current.choices.map(({id,label})=>[id,[label,label]]));
  }

  function currentShortfall(purchase) {
    const budget=reflectionBudget && reflectionBudget.profileId===state.profile ? reflectionBudget.budget : null;
    if (!valid(budget?.room,0)) return false;
    const plan=purchase.installment;
    let dueNow=purchase.price;
    if (plan) {
      if (!valid(plan.upfront,0)) return false;
      dueNow=plan.upfront;
      const payday=budget.next_income?.on;
      if ([budget.today,payday,plan.first_due].every(validDay) && payday>budget.today &&
          plan.first_due>=budget.today && plan.first_due<payday && valid(plan.payment,1)) dueNow+=plan.payment;
    }
    return Number.isSafeInteger(dueNow) && dueNow-budget.room>=Math.max(50000,Math.ceil(budget.room/2));
  }

  function openReflection() {
    if (dialog.open || step !== 2) return;
    if (typeof dialog.showModal !== "function" || !socratic) {
      toast(copy("Dialog refleksi tidak tersedia. Buka Antive di browser yang lebih baru.",
        "The reflection dialog is unavailable. Open Antive in a newer browser."));
      return;
    }
    reflection = followup = regret = labAnswers = null;
    if (regretLab) {
      try {
        const purchase=confirmedPurchase().payload;
        const session=regretLab.start({item:purchase.item,financing:financed(pay),
          promoCue:purchase.pressure,knownCurrentShortfall:currentShortfall(purchase)});
        if (regretLab.next(session)) regret=session;
      } catch { /* The established reflection remains usable if the lab is unavailable. */ }
    }
    dialog.toggleAttribute("data-regret-lab",Boolean(regret));
    if (regret) drawRegretQuestion();
    else {
      reflection=socratic.create();
      drawQuestion();
    }
    dialog.showModal();
    dialogQuestion.focus({preventScroll:true});
  }

  const validDay=value=>typeof value==="string" && /^\d{4}-\d{2}-\d{2}$/.test(value) &&
    Number.isFinite(Date.parse(value)) && new Date(Date.parse(value)).toISOString().slice(0,10)===value;
  const formatted = value => Number.isSafeInteger(value) ? numeric(value) : "";
  const maxIDR=1e12;
  const valid = (value,min) => Number.isSafeInteger(value) && value>=min && value<=maxIDR;
  const majorUnits={rb:1000,ribu:1000,k:1000,jt:1e6,juta:1e6,miliar:1e9,milyar:1e9};

  function parseIDR(raw, english=false) {
    const text=String(raw ?? "").trim().replace(/^rp\.?\s*/i,"").toLowerCase();
    if (/^\d{1,13}$/.test(text)) return Number(text);
    const scaled=text.match(/^(\d{1,13})(?:[.,](\d{1,2}))?\s*(ribu|rb|k|juta|jt|miliar|milyar)$/);
    if (scaled) {
      const [,whole,fraction="",unit]=scaled, places=10**fraction.length;
      return Number(whole)*majorUnits[unit]+(fraction ? Number(fraction)*(majorUnits[unit]/places) : 0);
    }
    // Both common full currency shapes are unambiguous when the cents marker is explicit.
    const idCents=text.match(/^(\d{1,3}(?:\.\d{3})+),00$/);
    if (idCents) return Number(idCents[1].replaceAll(".",""));
    const enCents=text.match(/^(\d{1,3}(?:,\d{3})+)\.00$/);
    if (enCents) return Number(enCents[1].replaceAll(",",""));
    const cents=english ? /^(\d{1,13})\.00$/ : /^(\d{1,13}),00$/;
    const zeroCents=text.match(cents);
    if (zeroCents) return Number(zeroCents[1]);
    const grouped=english ? /^\d{1,3}(?:,\d{3})+$/ : /^\d{1,3}(?:\.\d{3})+$/;
    if (grouped.test(text)) return Number(text.replaceAll(english ? "," : ".",""));
    return null;
  }

  const english=()=>window.AntivePrefs?.lang === "en";
  const amount = id => parseIDR($(id).value,english());
  const termValue = () => /^\d{1,2}$/.test(String($("months").value).trim()) ? Number($("months").value) : NaN;
  let step=1, pay=null, today=null, reading=false, readGeneration=0, draftQuote=null;

  if (window.AntivePrefs?.lang === "en") {
    const localized = {
      "#write-title label":"What are you considering buying?",
      "#write-hint":"Include the item, its cash price and how you plan to pay.",
      "#examples-title":"Use an example",
      "#examples button:first-child":"Shoes Rp500,000, cash",
      "#examples button:nth-child(2)":"Phone Rp4m, instalments",
      "#regret-demo-tumbler":"Tumbler Rp550,000, cash",
      "#confirm-title":"Check the purchase details",
      "#confirm .check-intro p":"We’ll use the amounts and payment method you confirm to calculate the impact.",
      "#pay-label":"Payment method",
      '[data-pay="cash"]':"Cash",
      '[data-pay="credit"]':"Credit",
      "#upfront-zero":"No upfront cost (Rp0)",
      "#plan-terms-hint":"Enter what you know. Blank fields are not treated as zero.",
      "#credit-single-hint":"Paying one credit statement in full? Enter the bill amount, a term of 1 month, and its due date.",
      "#plan legend":"Instalment details",
      "label[for=payment]":"Monthly payment",
      "label[for=months]":"Term (months)",
      "label[for=first]":"First payment date",
      "label[for=upfront]":"Upfront cost / deposit",
      "#fee-label":"Extra monthly fees",
      "#fee-optional":"Optional",
      "#fee-hint":"Only enter provider fees not already included in the payment. Leave blank if not known.",
      "#fx-apply":"Use estimate",
      "#fx-source":"View source",
      "#check-context summary span:first-child":"Purchase context",
      "#context-active":"Optional",
      "#profile-error [role=alert]":"The budget hasn’t loaded. Try again before calculating.",
      "#discard-sheet p":"The text and amounts on this page will not be saved.",
    };
    for (const [selector,text] of Object.entries(localized)) document.querySelectorAll(selector).forEach(n=>{ n.textContent=text; });
    $("text").placeholder="I want to buy shoes for Rp500,000 in cash";
    $("check-main").querySelector(".check-progress").setAttribute("aria-label","Purchase check steps");
  }

  const say = (node,text) => { if(node.textContent!==text) node.textContent=text; };
  const amountFormatHelp = () => copy("Isi rupiah utuh, misalnya 275.000 atau 275rb.","Enter whole rupiah, for example 275,000 or 275rb.");
  const amountRangeHelp = () => copy("Nominal tidak boleh melebihi Rp1 triliun.","The amount can’t exceed Rp1 trillion.");
  function moneyError(id,message) {
    const node=$(id+"-warn"), field=$(id);
    say(node,message); node.hidden=!message;
    if(message) field.setAttribute("aria-invalid","true");
    else field.removeAttribute("aria-invalid");
  }
  function amountError(id,min) {
    if (!$(id).value.trim() || valid(amount(id),min)) return "";
    if (amount(id)>maxIDR) return amountRangeHelp();
    if (min>0 && amount(id)===0) return copy("Isi nominal lebih dari nol.","Enter an amount greater than zero.");
    return amountFormatHelp();
  }
  function setNotice(message = "") {
    say(notice,message);
    notice.hidden=!message;
  }

  function check() {
    if (step===1) {
      const missing=$("text").value.trim().length<3;
      next.disabled=reading||missing;
      say(status,"");
      return;
    }
    const itemReady=Boolean($("item").value.trim()), priceReady=valid(amount("price"),0);
    moneyError("price",amountError("price",0));
    const missing=[];
    if(!itemReady) missing.push(copy("barang","item"));
    if(!priceReady) missing.push(copy("harga tunai","cash price"));
    if(!pay) missing.push(copy("cara bayar","payment method"));
    if(financed(pay)) {
      const payment=amount("payment"), fee=amount("monthly-fee");
      const paymentErr=amountError("payment",1), upfrontErr=amountError("upfront",0);
      const tooMuch=payment!==null&&fee!==null&&payment+fee>maxIDR;
      const feeErr=tooMuch ? copy("Total cicilan dan biaya tambahan melebihi Rp1 triliun.",
        "The instalment and extra fees together exceed Rp1 trillion.") : amountError("monthly-fee",0);
      moneyError("payment",paymentErr);
      moneyError("upfront",upfrontErr);
      moneyError("monthly-fee",feeErr);
      if(paymentErr) missing.push(copy("cicilan per bulan yang valid","valid monthly payment"));
      if(upfrontErr) missing.push(copy("biaya awal yang valid","valid upfront cost"));
      if(feeErr) missing.push(copy("biaya tambahan per bulan yang valid","valid extra monthly fees"));
      const summary=$("fee-summary");
      const hasTotal=valid(payment,1)&&valid(fee,0)&&!tooMuch;
      summary.hidden=!hasTotal;
      say(summary,hasTotal ? copy("Total per bulan: ","Monthly total: ")+rupiah(payment+fee) : "");
      const term=termValue(), date=$("first").value;
      const termInvalid=String($("months").value).trim()!=="" && (!Number.isInteger(term)||term<1||term>60);
      const dateInvalid=$("first").validity?.badInput || Boolean(date&&(!validDay(date)||today&&date<today));
      $("months").setAttribute("aria-invalid",String(termInvalid));
      $("first").setAttribute("aria-invalid",String(dateInvalid));
      if(termInvalid) missing.push(copy("tenor 1–60 bulan","term of 1–60 months"));
      if(dateInvalid) missing.push(copy("tanggal bayar pertama yang valid","valid first payment date"));
      const incomplete=!valid(payment,1)||!Number.isInteger(term)||termInvalid||!date||dateInvalid||!valid(amount("upfront"),0);
      const hint=$("plan-incomplete");
      hint.hidden=!incomplete;
      say(hint,incomplete ? copy("Rincian kosong tetap belum diketahui. Antive belum bisa menilai cicilan ini.",
        "Blank details stay unknown. Antive can’t assess this instalment yet.") : "");
    }
    const ctx=[$("promo").checked?copy("Promo","Promotion"):"",$("urgent").checked?copy("Mendesak","Urgent"):""].filter(Boolean);
    say($("context-active"),ctx.length ? ctx.join(" · ") : copy("Opsional","Optional"));
    say(status,missing.length ? copy("Lengkapi: ","Still needed: ")+missing.join(", ")+"."
      : !today ? copy("Menunggu anggaran.","Waiting for the budget.") : "");
    next.disabled=missing.length>0||!today;
  }

  function selectMethod(value) {
    pay=paymentMethods.includes(value) ? value : null;
    if(pay) unresolvedPlan=false;
    payButtons.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.pay===pay)));
    $("plan").hidden=!financed(pay);
    $("credit-single-hint").hidden=pay!=="credit";
    const hint=$("pay-choice-hint");
    hint.hidden=!unresolvedPlan;
    say(hint,unresolvedPlan ? copy("Pilih PayLater atau Kredit untuk cicilan ini. Rincian yang sudah terisi tetap ada.",
      "Choose PayLater or Credit for this instalment. Your entered details will be kept.") : "");
    check();
  }

  function show(value) {
    step=value;
    $("write").hidden=step!==1;
    $("confirm").hidden=step!==2;
    $("manual").hidden=step!==1;
    $("back").hidden=step!==2;
    const [s1,s2]=[$("s1"),$("s2")];
    s1.toggleAttribute("data-done",step===2);
    s1.toggleAttribute("aria-current",step===1);
    s2.toggleAttribute("aria-current",step===2);
    (step===1?s1:s2).setAttribute("aria-current","step");
    say(next,step===1 ? copy("Baca rencana","Read plan") : copy("Lihat dampaknya","See impact"));
    const back=document.querySelector(".workspace-back");
    if(back) {
      const title=step===1?copy("Kembali ke Beranda","Back to Home"):copy("Kembali ke tulisan","Back to your text");
      back.setAttribute("aria-label",title);
    }
    window.scrollTo(0,0);
    if(value===2) {
      const heading=$("confirm-title");
      heading.tabIndex=-1;
      heading.focus({preventScroll:true});
    } else $("text").focus({preventScroll:true});
    check();
  }

  function explain(purchase) {
    const details=$("how-read"), panel=$("model-note");
    details.open=false; panel.replaceChildren();
    details.hidden=!purchase || (!purchase.model&&!purchase.field_source);
    if(details.hidden) return;
    const add=(tag,value,parent=panel)=>{const el=document.createElement(tag);el.textContent=value;parent.append(el);return el;};
    const names={
      purchase:copy("rencana beli","purchase plan"),
      expense:copy("pengeluaran yang sudah terjadi","past expense"),
      clarify:copy("perlu penjelasan","needs clarification"),
    };
    if (purchase.model==="V4") add("p",copy("Model V4 membaca jenis transaksi: ","Model V4 reads the transaction type as: ")+(names[purchase.intent]||names.clarify)+".");
    if (purchase.field_source==="rules") add("p",copy("Usulan barang, harga, cara bayar dan cicilan berasal dari aturan teks, bukan keputusan model. Periksa sebelum menghitung.","Suggestions for the item, price, payment method and instalments come from text rules, not the model’s decision. Check them before calculating."));
    const shap=purchase.shap, contrast=shap?.contrast;
    if(!Array.isArray(contrast?.top_groups)||!contrast.top_groups.length) return;
    add("p",copy("SHAP membandingkan dua bacaan model, bukan mengukur impulsivitas.","SHAP compares two interpretations of the input. It does not measure impulsiveness."));
    const list=add("ul","");
    const groups={
      lexical:copy("Ejaan, kata, dan frasa","Spelling, words and phrases"),
      sequence:copy("Urutan isyarat bahasa","Sequence of language cues"),
      situation:copy("Konteks dan peristiwa","Situation and event"),
    };
    for(const group of contrast.top_groups.slice(0,3).filter(x=>Number.isFinite(x.phi))){
      const label=groups[group.group]||shap.groups?.[group.group]||group.group;
      const meaning=group.phi===0 ? copy("netral","neutral")
        : copy("mendukung ","supports ")+(names[group.phi>0?contrast.target:contrast.foil]||names.clarify);
      add("li",label+": "+meaning+".",list);
    }
    if(shap.decision?.final_differs) add("p",copy("Aturan konfirmasi mengubah hasil akhir dari bacaan awal model.","The confirmation rules changed the model’s initial interpretation."));
  }

  function quoteData(raw) {
    if (!raw || typeof raw!=="object" || !/^[A-Z]{3}$/.test(raw.currency) || raw.currency==="IDR") return null;
    const decimal=value=>typeof value==="number" || (typeof value==="string" && /^\d+(?:\.\d+)?$/.test(value)) ? Number(value) : NaN;
    const amount=decimal(raw.amount), rate=decimal(raw.rate_idr);
    const price=decimal(raw.idr), asOf=raw.as_of, stamp=Date.parse(asOf);
    if (!(Number.isFinite(amount)&&amount>0&&Number.isFinite(rate)&&rate>0&&valid(price,1)) ||
        typeof asOf!=="string" || !/^\d{4}-\d{2}-\d{2}$/.test(asOf) || !Number.isFinite(stamp) ||
        new Date(stamp).toISOString().slice(0,10)!==asOf) return null;
    let url=null;
    try {
      const ref=new URL(raw.source_url);
      if (ref.protocol==="https:" && ["www.ecb.europa.eu","data.ecb.europa.eu","ecb.europa.eu"].includes(ref.hostname) &&
          !ref.username&&!ref.password&&!ref.port) url=ref.href;
    } catch {}
    const source=typeof raw.source==="string" ? raw.source.trim().slice(0,100) : "";
    return {currency:raw.currency,amount,idr:price,rate_idr:rate,as_of:asOf,source,source_url:url,stale:raw.stale===true};
  }

  function renderQuote(raw) {
    draftQuote=quoteData(raw);
    $("fx-quote").hidden=!draftQuote;
    const link=$("fx-source");
    link.hidden=!(draftQuote?.source_url); link.removeAttribute("href");
    if (!draftQuote) return;
    const {currency,amount,idr,rate_idr:rate,as_of:asOf,source,source_url:url,stale}=draftQuote;
    const digits=value=>value.toLocaleString(english()?"en-US":"id-ID",{maximumFractionDigits:8});
    say($("fx-summary"), currency+" "+digits(amount)+" ≈ "+rupiah(idr));
    say($("fx-detail"), "1 "+currency+" ≈ Rp"+digits(rate)+" · "+day(asOf)+(source ? " · "+source : ""));
    say($("fx-advice"),stale
      ? copy("Ini kurs referensi lama, bukan kurs terkini. Isi harga rupiah dari penawaran yang sebenarnya.","This older reference rate is not current. Enter the rupiah price from the actual offer.")
      : copy("Ini estimasi dari kurs referensi, bukan kurs real-time dan belum termasuk biaya konversi. Pakai estimasi atau isi harga rupiah sendiri.","This estimate uses a reference rate, not a live rate, and excludes conversion fees. Use the estimate or enter your own rupiah price."));
    $("fx-apply").hidden=stale;
    if(url) link.href=url;
  }

  function fill(purchase={},fromText=false,displayDetails=null) {
    $("receipt-draft-status").hidden=true;
    itemEdited=priceEdited=false;
    $("item").value=purchase.item||"";
    renderQuote(purchase.fx_quote || displayDetails?.fxQuote);
    $("price").value=formatted(fromText&&draftQuote ? null : purchase.price);
    $("promo").checked=Boolean(purchase.pressure);
    $("urgent").checked=Boolean(purchase.urgent);
    $("check-context").open=false;
    const plan=purchase.installment;
    const base=displayDetails?.basePayment, fee=displayDetails?.monthlyFee;
    const restored=Boolean(plan) && (base===null||valid(base,1)) && (fee===null||valid(fee,0)) &&
      (base===null ? null : base+(fee??0))===(plan?.payment??null);
    $("payment").value=formatted(restored ? base : plan?.payment);
    $("monthly-fee").value=formatted(restored ? fee : null);
    $("months").value=plan?.months??"";
    $("first").value=plan?.first_due||"";
    $("upfront").value=formatted(plan?.upfront);
    const rawCosts=purchase.costs, cues=[];
    const recurring=rawCosts?.recurring_idr;
    const feeHelp=copy("Isi hanya biaya penyedia yang ditagih terpisah. Jangan masukkan lagi biaya yang sudah termasuk cicilan.",
      "Only enter separate provider fees. Don’t add fees already included in the instalment.");
    say($("fee-hint"), fromText && valid(recurring,1)
      ? copy("Biaya bulanan terbaca: ", "Monthly cost detected: ")+rupiah(recurring)+copy(". Tambahkan hanya kalau belum termasuk cicilan. ", ". Include it only if it is outside the instalment. ")+feeHelp
      : feeHelp);
    if (fromText && plan?.upfront==null && rawCosts) {
      if (valid(rawCosts.down_payment_idr,0)) cues.push(copy("DP terbaca: ","Deposit found: ")+rupiah(rawCosts.down_payment_idr));
      if (valid(rawCosts.one_off_fees_idr,0)) cues.push(copy("Biaya sekali bayar terbaca: ","One-off fees found: ")+rupiah(rawCosts.one_off_fees_idr));
    }
    $("upfront-cues").hidden=!cues.length;
    say($("upfront-cues"),cues.length ? cues.join(" · ")+copy(". Cek total biaya awal sebelum mengisi.",". Check the total upfront cost before entering it.") : "");
    const savedMethod=displayDetails?.paymentMethod;
    // Parsed or legacy generic instalments never choose a financing subtype.
    const method=plan&&financed(savedMethod) ? savedMethod :
      !plan&&purchase.payment_method==="cash" ? "cash" : null;
    unresolvedPlan=Boolean(plan || purchase.payment_method==="installment") && !method;
    selectMethod(method);
    explain(fromText ? purchase : null);
  }

  async function loadProfile() {
    const request=++profileLoad, profileId=state.profile;
    const current=()=>request===profileLoad && profileId===state.profile;
    try {
      const profile=await api.profile();
      const budget=profile.budget;
      if (!current()) return;
      today=budget.today;
      reflectionBudget={profileId,budget:{room:budget.room,today,next_income:{on:budget.next_income?.on}}};
      $("first").min=today;
      say($("date-hint"),copy("Pilih tanggal pada atau setelah ","Choose a date on or after ")+day(today)+".");
      $("profile-error").hidden=true;
      check();
    } catch {
      if (!current()) return;
      reflectionBudget=null;
      $("profile-error").hidden=false;
    }
  }

  $("retry-profile").onclick=loadProfile;
  $("upfront-zero").onclick=()=>{ $("upfront").value=formatted(0); check(); };
  $("text").addEventListener("input",()=>{if(!reading) setNotice();check();});
  for(const id of ["item","price","payment","upfront","monthly-fee","months","first","promo","urgent"]) {
    $(id).addEventListener("input",check);
  }
  $("fx-apply").onclick=()=>{
    if (!draftQuote || draftQuote.stale) return;
    $("price").value=formatted(draftQuote.idr);
    priceEdited=true;
    $("price").focus();
    check();
  };
  payButtons.forEach(b=>b.addEventListener("click",()=>selectMethod(b.dataset.pay)));
  document.querySelectorAll("#examples button").forEach(b=>b.addEventListener("click",()=>{
    cancelRead();
    $("text").value=english() && b.dataset.exampleEn ? b.dataset.exampleEn : b.dataset.example;
    setNotice(); check(); $("text").focus();
  }));

  // OCR only transfers a verified local final total into the unsaved review form.
  const receiptDock=$("receipt-dock"), receiptStatus=$("receipt-draft-status");
  let receiptAttempt=0, receiptAccepted=0, priceAtScan="", itemAtScan="";
  receiptDock.addEventListener("antive:receipt-start",event=>{
    const r=event.detail;
    if (r?.source==="receipt_ocr"&&Number.isSafeInteger(r.attempt)&&r.attempt>receiptAttempt) {
      receiptAttempt=r.attempt;
      priceAtScan=$("price").value;
      itemAtScan=$("item").value;
      cancelRead();
    }
  });
  receiptDock.addEventListener("antive:receipt-draft",event=>{
    const r=event.detail;
    if (!r || r.source!=="receipt_ocr" || r.attempt!==receiptAttempt || r.attempt<=receiptAccepted ||
        !valid(r.amount_idr,1) || r.amount_idr>1e9 || r.kind!=="total" || r.auto!==true || r.verified_final!==true) return;
    receiptAccepted=r.attempt;
    if (dialog.open) return;
    cancelRead();
    const price=$("price"), item=$("item");
    const preservePrice=priceEdited || Boolean(price.value.trim()) || price.value!==priceAtScan;
    const preserveItem=itemEdited || Boolean(item.value.trim()) || item.value!==itemAtScan;
    const raw=typeof r.item==="string" && !/[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(r.item) ? r.item : "";
    const name=raw.trim().replace(/\s+/gu," ").normalize("NFC");
    const applyName=!preserveItem && /^[\p{L}\p{N}][\p{L}\p{N} '’()\-+]{1,71}$/u.test(name);
    if (applyName) item.value=name;
    if (!preservePrice) {
      price.value=formatted(r.amount_idr);
      renderQuote(null);
    }
    const message=preservePrice
      ? copy("Isian harga tidak diubah. Periksa nama dan cara bayar.","Your price field was left unchanged. Review the item and payment method.")
      : copy("Total dari screenshot terisi di draf. Periksa nama, harga, dan cara bayar sebelum lanjut.","The screenshot total is in your draft. Review or edit the item, price and payment method before continuing.");
    if (step===1 && preservePrice && !applyName) { setNotice(message); return; }
    setNotice();
    show(2);
    say(receiptStatus,message);
    receiptStatus.hidden=false;
    (item.value.trim() ? price : item).focus();
  });
  $("item").addEventListener("input",()=>{itemEdited=true;});
  $("price").addEventListener("input",()=>{priceEdited=true;receiptStatus.hidden=true;});

  $("manual").onclick=()=>{cancelRead();fill();setNotice();show(2);};
  $("back").onclick=()=>{setNotice();show(1);};

  function setReadMessage(message) {
    say($("read-caption"),message);
    say($("read-announcement"),message);
  }

  function setReading(active) {
    reading=active;
    $("read-overlay").hidden=!active;
    $("text").readOnly=active;
    if(active) $("text").setAttribute("aria-busy","true");
    else { $("text").removeAttribute("aria-busy"); setReadMessage(""); }
    check();
  }

  // Manual entry and example buttons stay usable even on a slow first load.
  function cancelRead() {
    if(reading) { ++readGeneration; setReading(false); }
  }

  async function readText() {
    const text=$("text").value.trim(), generation=++readGeneration;
    const current=()=>generation===readGeneration && step===1 && text===$("text").value.trim();
    const started=copy("Membaca rencana…","Reading your plan…");
    setReading(true);
    setReadMessage(started);
    const firstLoadHint=setTimeout(()=>{
      if(current()&&reading)
        setReadMessage(copy("Masih membaca…","Still reading…"));
    },2300);
    try {
      const data=await api.preview(text);
      const purchase={...data.draft};
      const intent=purchase.intent || data.intent;
      for (const key of ["language","fx_quote","fx_status","fx_reason","costs"]) {
        if (purchase[key]==null && data[key]!=null) purchase[key]=data[key];
      }
      if(!current()) return;
      const quote=quoteData(purchase.fx_quote);
      // A legacy response may not declare FX support. Never treat a foreign quote as raw rupiah.
      const foreignText=/(?:[$€£¥￥]\s*\d|\b(?:usd|gbp|eur|jpy|cny|rmb|aud|sgd|cad|myr|hkd|sar|aed|krw|thb|inr)\b\s*\d|\d[\d.,]*\s*(?:usd|gbp|eur|jpy|cny|rmb|aud|sgd|cad|myr|hkd|sar|aed|krw|thb|inr|dollars?|euros?|pounds?|yen|yuan)\b)/iu.test(text);
      const fxNeedsRupiah=!quote&&(foreignText||Boolean(purchase.fx_status)&&
        !["none","not_present","not_applicable","no_foreign_amount"].includes(purchase.fx_status));
      if(fxNeedsRupiah) {
        purchase.price=null;
        purchase.costs=null;
        if(purchase.installment) purchase.installment={...purchase.installment,payment:null,upfront:null};
      }
      const hasSignal=purchase.installment||purchase.payment_method||valid(purchase.price,0)||quote||fxNeedsRupiah||intent==="expense";
      const manualHelp=copy("Periksa barang, harga, dan cara bayarnya. Kalau ada yang belum terbaca, isi secara manual.","Check the item, price and payment method. You can fill in anything we could not read.");
      if(!hasSignal) {
        setNotice(purchase.model ? copy("Belum cukup untuk menghitung. Tambahkan harga barang dan cara bayar, atau pilih Isi manual.","There isn’t enough information yet. Add the price and payment method, or choose Enter manually.") : manualHelp);
        $("text").focus();
        return;
      }
      fill(purchase,true);
      if(fxNeedsRupiah) setNotice(copy("Kurs referensi tidak tersedia untuk harga ini. Masukkan harga yang sudah kamu konversi ke rupiah.","A reference rate is unavailable for this price. Enter the amount converted into rupiah."));
      else if(intent==="expense") setNotice(copy("Sepertinya transaksi ini sudah dibayar. Lanjutkan hanya jika kamu ingin menyimulasikan pembelian.","This looks like an expense you already paid. Continue only if you want to simulate a purchase."));
      else if(!purchase.model&&purchase.language!=="en"&&!quote) setNotice(manualHelp);
      else if(purchase.confirm_price) setNotice(copy("Periksa harga setelah potongan.","Check the price after the discount."));
      else if(intent==="clarify"&&purchase.question) setNotice(copy(purchase.question,"Check whether this is a purchase plan or an expense you already paid."));
      else setNotice();
      show(2);
    } catch(error) {
      if(current()) setNotice(error.status===422
        ? copy("Coba tulis barang dan harga tanpa data pribadi, atau pilih Isi manual.","Try entering the item and price without personal data, or choose Enter manually.")
        : copy("Pembacaan otomatis belum tersedia. Isi harga dan cara bayar secara manual.","Automatic reading is unavailable. Enter the price and payment method manually."));
    } finally {
      clearTimeout(firstLoadHint);
      if(generation===readGeneration) setReading(false);
    }
  }

  function finishReflection() {
    const context = reflection;
    if (!context || socratic.analyze(context).status !== "ready") return;
    check();
    if (next.disabled || step !== 2) { dialog.close(); return; }
    const extra=followup ? followupRules.clean(followup.value) : null;
    if (followup && (!extra || followup.index!==followup.questions.length)) return;
    const {basePayment,monthlyFee,payload}=confirmedPurchase();
    try {
      saveDraft(payload,{basePayment,monthlyFee,paymentMethod:pay,fxQuote:draftQuote,
        socratic_context:context, ...(labAnswers ? {regret_lab:labAnswers} : {}),
        ...(extra ? {context_followup:extra} : {})});
      dialog.close();
      location.href="hasil.html";
    } catch(error) {
      dialog.close();
      toast(error.message);
    }
  }

  $("socratic-close").setAttribute("aria-label",copy("Tutup refleksi","Close reflection"));
  $("socratic-close").onclick=()=>dialog.close();
  dialog.addEventListener("cancel",event=>{event.preventDefault(); dialog.close();});
  dialog.addEventListener("close",()=>{
    if (dialog.open) return;
    reflection=followup=regret=labAnswers=null;
    next.focus({preventScroll:true});
  });
  dialogOptions.addEventListener("change",updateDialogAction);
  dialogForm.addEventListener("submit",event=>{
    event.preventDefault();
    if (!dialog.open) return;
    if (regret) {
      const answered=regretAnswer();
      if (!answered) return;
      regret=answered;
      const result=regretLab.finish(regret);
      if (result) {
        labAnswers=result;
        regret=null;
        reflection=socratic.create();
        dialog.toggleAttribute("data-regret-lab",false);
        drawQuestion();
      } else drawRegretQuestion();
      return;
    }
    if (!reflection) return;
    if (followup) {
      const answer=followupAnswer(), question=followup.questions[followup.index];
      if (answer===null || !question) return;
      followup.value[question.field]={kind:question.kind,answer};
      followup.index++;
      if (followup.index===followup.questions.length) { finishReflection(); return; }
      drawFollowup();
      return;
    }
    const answered=pendingAnswer();
    if (!answered) return;
    reflection=answered.context;
    if (answered.state.status!=="ready") { drawQuestion(); return; }
    if (answered.questions.length===0) { finishReflection(); return; }
    followup={questions:answered.questions,index:0,value:{version:followupRules.version,budget:null,purchase:null}};
    drawFollowup();
  });

  next.onclick=async()=>{
    if(next.disabled) return;
    if(step===1){ await readText();return; }
    openReflection();
  };


  const previous=draft();
  if(new URLSearchParams(location.search).get("edit")==="1"&&previous){
    fill({...previous.purchase,payment_method:previous.purchase.installment?"installment":"cash"},false,previous.displayDetails);
    itemEdited=Boolean($("item").value.trim());
    priceEdited=Boolean($("price").value.trim());
    show(2);
  }
  if(state.profile) loadProfile();
  check();
  say(next,step===1 ? copy("Baca rencana","Read plan") : copy("Lihat dampaknya","See impact"));

  document.querySelector(".app").addEventListener("click",event=>{
    const link=event.target.closest(".workspace-back, .workspace-rail a[href], .rail a[href], .tabbar a[href], [data-close-flow]");
    if(!link||event.button>0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey) return;
    if(link.matches('.tabbar [aria-current="page"]')) {event.preventDefault();return;}
    if(step===2&&link.matches(".workspace-back")) {event.preventDefault();$("back").click();return;}
    if(step===2||$("text").value.trim()) {
      event.preventDefault();
      $("discard-continue").href=link.href;
      link.focus();
      Antive.sheet("discard-sheet");
    }
  });
})();
