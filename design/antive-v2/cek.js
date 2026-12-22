(() => {
  "use strict";
  const {api,state,draft,saveDraft,numeric,rupiah,toast,day} = Antive;
  const $ = id => document.getElementById(id);
  const copy = (id,en) => window.AntivePrefs?.lang === "en" ? en : id;
  const next = $("next"), notice = $("parse-notice"), status = $("check-status");
  const payButtons = [...document.querySelectorAll("[data-pay]")];
  const financed = method => ["paylater","credit","installment"].includes(method);
  let priceEdited=false;
  const dialog = $("socratic-dialog");
  const dialogForm = $("socratic-form");
  const dialogQuestion = $("socratic-question");
  const dialogOptions = $("socratic-options");
  const dialogNext = $("socratic-next");
  const socratic = window.AntiveSocratic;
  const regretLab = window.AntiveRegretLab;
  let regret = null;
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
    const hasInstallment = financed(pay);
    const credit = pay === "credit";
    const basePayment=hasInstallment ? amount("payment") : null;
    const monthlyFee=hasInstallment&&!credit&&$("monthly-fee").value.trim() ? amount("monthly-fee") : null;
    return {basePayment,monthlyFee,payload:{
      item:$("item").value.trim(),price:amount("price"),pressure:$("promo").checked,urgent:$("urgent").checked,
      payment_method:pay,cash_buffer:amount("cash-buffer")??0,
      installment:hasInstallment ? {payment:basePayment+(monthlyFee??0),months:credit?1:termValue(),first_due:$("first").value,upfront:credit?0:amount("upfront")} : null,
    }};
  }

  function planFollowups(context) {
    const budget=reflectionBudget && reflectionBudget.profileId===state.profile ? reflectionBudget.budget : null;
    return followupRules.plan({budget,purchase:confirmedPurchase().payload,paymentMethod:pay,context});
  }

  function pendingAnswer() {
    const answer=answerValue(), phase=reflection && socratic.nextQuestion(reflection);
    if (answer===null || !phase) return null;
    const context={...reflection,[phase]:answer};
    const state=socratic.analyze(context);
    if (state.status==="invalid") return null;
    return {context,state,questions:state.status==="ready" ? planFollowups(context) : []};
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
        ? copy("Lihat dampaknya", "See impact") : copy("Lanjut", "Continue");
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
    $("socratic-step").textContent = copy("Refleksi belanja · Pertanyaan ", "Purchase reflection · Question ") + index;
    dialogQuestion.textContent = copy(id, en);
    dialogInstruction.textContent=copy("Pilih seberapa setuju kamu.", "Choose how much you agree.");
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
    $("socratic-step").textContent=copy("Regret Lab · Pertanyaan ", "Regret Lab · Question ")+(regret.trace.length+1);
    dialogQuestion.textContent=current.question;
    dialogInstruction.textContent="";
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
      const date=value=>typeof value==="string" && /^\d{4}-\d{2}-\d{2}$/.test(value) &&
        Number.isFinite(Date.parse(value)) && new Date(Date.parse(value)).toISOString().slice(0,10)===value;
      const payday=budget.next_income?.on;
      if ([budget.today,payday,plan.first_due].every(date) && payday>budget.today &&
          plan.first_due>=budget.today && plan.first_due<payday && valid(plan.payment,1)) dueNow+=plan.payment;
    }
    return Number.isSafeInteger(dueNow) && dueNow-budget.room>=Math.max(50000,Math.ceil(budget.room/2));
  }

  function openReflection() {
    if (dialog.open || step !== 2) return;
    if (typeof dialog.showModal !== "function" || (!regretLab && (!socratic || !followupRules))) {
      toast(copy("Dialog refleksi tidak tersedia. Buka Antive di browser yang lebih baru.",
        "The reflection dialog is unavailable. Open Antive in a newer browser."));
      return;
    }
    reflection = followup = regret = null;
    if (regretLab) {
      try {
        const purchase=confirmedPurchase().payload;
        const session=regretLab.start({item:purchase.item,financing:financed(pay),
          promoCue:purchase.pressure,knownCurrentShortfall:currentShortfall(purchase)});
        if (regretLab.next(session)) regret=session;
      } catch { /* The established reflection remains usable if the lab is unavailable. */ }
    }
    dialog.toggleAttribute("data-regret-lab",Boolean(regret));
    dialogInstruction.hidden=Boolean(regret);
    if (regret) drawRegretQuestion();
    else if (socratic && followupRules) {
      reflection=socratic.create();
      drawQuestion();
    } else {
      toast(copy("Refleksi belum tersedia. Coba muat ulang halaman.", "Reflection isn’t available. Try reloading the page."));
      return;
    }
    dialog.showModal();
    dialogQuestion.focus({preventScroll:true});
  }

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
      '[data-pay="cash"] .check-method-name':"Cash",
      '[data-pay="credit"] .check-method-name':"Credit",
      '[data-pay="installment"] .check-method-name':"Instalments",
      '[data-pay="cash"] small':"Pay in full now",
      '[data-pay="paylater"] small':"1–12 month term",
      '[data-pay="credit"] small':"Pay one statement",
      '[data-pay="installment"] small':"Monthly payments",
      "#plan legend":"Instalment details",
      "#credit-single-hint":"Pay one statement in full by the date from your card issuer.",
      "label[for=cash-buffer]":"Additional cash reserve",
      "#buffer-hint":"Optional. Enter the balance you want to keep for unexpected expenses.",
      "label[for=payment]":"Monthly payment",
      "label[for=months]":"Term (months)",
      "label[for=first]":"First payment date",
      "label[for=upfront]":"Upfront cost / deposit",
      "#fee-label":"Extra monthly fees",
      "#fee-optional":"Optional",
      "#fee-hint":"Enter only costs not included in the instalment, such as a subscription or monthly service fee. Leave blank to exclude them.",
      "#fx-apply":"Use estimate",
      "#fx-source":"View source",
      "#check-context summary span:first-child":"Purchase context",
      "#context-active":"Optional",
      "#profile-error [role=alert]":"The budget hasn’t loaded. Try again before calculating.",
      "#discard-sheet p":"The text and amounts on this page will not be saved.",
    };
    for (const [selector,text] of Object.entries(localized)) document.querySelectorAll(selector).forEach(n=>{ n.textContent=text; });
    $("text").placeholder="I want to buy shoes for Rp500,000 in cash";
    $("upfront").placeholder="0 if there is no upfront cost";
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
  // An already-paid purchase is shown above the form, because the regular notice sits below it.
  function setNotice(message = "", paid = false) {
    say(notice,message);
    notice.hidden=!message;
    $("paid-notice").hidden=!paid;
    if(!paid) return;
    $("paid-title").textContent=copy("Sepertinya ini sudah kamu beli","It looks like you already bought this");
    $("paid-text").textContent=copy("Kalau benar, catat saja sebagai pengeluaran di Riwayat. Lanjutkan di bawah hanya kalau kamu ingin menyimulasikan pembelian.",
      "If so, record it as an expense in History. Continue below only if you want to simulate a purchase.");
    $("paid-link").textContent=copy("Buka Riwayat","Open History");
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
    if($("cash-buffer").value.trim()&&!valid(amount("cash-buffer"),0)) missing.push(copy("cadangan saldo","cash reserve"));
    if(financed(pay)) {
      const credit = pay==="credit";
      const payment=amount("payment"), fee=credit?null:amount("monthly-fee"), hasFee=!credit&&Boolean($("monthly-fee").value.trim());
      const validPayment=valid(payment,1), validFee=!hasFee||valid(fee,0);
      const tooMuch=validPayment&&validFee&&payment+(fee??0)>maxIDR;
      moneyError("payment",amountError("payment",1));
      moneyError("upfront",amountError("upfront",0));
      moneyError("monthly-fee",tooMuch ? copy("Total cicilan dan biaya tambahan melebihi Rp1 triliun.","The instalment and extra fees together exceed Rp1 trillion.") : amountError("monthly-fee",0));
      if(!validPayment) missing.push(credit?copy("jumlah tagihan penuh","full statement amount"):copy("cicilan per bulan","monthly payment"));
      const summary=$("fee-summary"), hasTotal=hasFee&&validPayment&&validFee&&!tooMuch;
      summary.hidden=!hasTotal;
      say(summary,hasTotal ? copy("Total per bulan: ","Monthly total: ")+rupiah(payment+fee) : "");
      if(!validFee||tooMuch) missing.push(copy("biaya tambahan per bulan","extra monthly fees"));
      const term=termValue();
      if(!credit) {
        const min=pay==="paylater"?1:2, max=pay==="paylater"?12:60;
        if(!Number.isInteger(term)||term<min||term>max) missing.push(copy("tenor","term")+" "+min+"–"+max);
      }
      const date=$("first").value;
      if(!date||today&&date<=today) missing.push(copy("tanggal bayar pertama","first payment date"));
      if(!credit&&!valid(amount("upfront"),0)) missing.push(copy("biaya awal (isi 0 jika tidak ada)","upfront cost (enter 0 if none)"));
    }
    const ctx=[$("promo").checked?copy("Promo","Promotion"):"",$("urgent").checked?copy("Mendesak","Urgent"):""].filter(Boolean);
    say($("context-active"),ctx.length ? ctx.join(" · ") : copy("Opsional","Optional"));
    say(status,missing.length ? copy("Lengkapi: ","Still needed: ")+missing.join(", ")+"."
      : !today ? copy("Menunggu anggaran.","Waiting for the budget.") : "");
    next.disabled=missing.length>0||!today;
  }

  function selectMethod(value) {
    pay=value;
    const credit=pay==="credit";
    payButtons.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.pay===pay)));
    $("plan").hidden=!financed(pay);
    $("credit-single-hint").hidden=!credit;
    for(const id of ["months-field","upfront-field","fee-field"]) $(id).hidden=credit;
    $("months").placeholder=pay==="paylater"?"1–12":"2–60";
    document.querySelector("label[for=payment]").textContent=credit
      ? copy("Jumlah tagihan penuh","Full statement amount") : copy("Cicilan per bulan","Monthly payment");
    document.querySelector("label[for=first]").textContent=credit
      ? copy("Jatuh tempo tagihan","Statement due date") : copy("Tanggal bayar pertama","First payment date");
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
      if (ref.protocol==="https:" && ["www.ecb.europa.eu","data.ecb.europa.eu","ecb.europa.eu","www.bi.go.id"].includes(ref.hostname) &&
          !ref.username&&!ref.password&&!ref.port) url=ref.href;
    } catch {}
    const source=typeof raw.source==="string" ? raw.source.trim().slice(0,100) : "";
    return {currency:raw.currency,amount,idr:price,rate_idr:rate,as_of:asOf,source,source_url:url,stale:raw.stale===true};
  }

  function receiptMyrQuote(sen) {
    if(!Number.isSafeInteger(sen)||sen<1||sen>1e9)return null;
    const rateHundredths=442593;
    return quoteData({currency:"MYR",amount:sen/100,idr:Math.round(sen*rateHundredths/10000),
      rate_idr:rateHundredths/100,as_of:"2026-12-18",
      source:copy("Kurs jual Bank Indonesia","Bank Indonesia sell rate"),
      source_url:"https://www.bi.go.id/id/statistik/informasi-kurs/transaksi-bi/default.aspx"});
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
      : copy("Estimasi memakai kurs pada tanggal di atas. Biaya konversi belum dihitung. Kamu bisa memakai estimasi ini atau memasukkan harga rupiah sendiri.",
        "The estimate uses the dated reference rate above and excludes conversion fees. Use it or enter your own rupiah amount."));
    $("fx-apply").hidden=stale;
    if(url) link.href=url;
  }

  function fill(purchase={},fromText=false,displayDetails=null) {
    $("receipt-draft-status").hidden=true;
    priceEdited=false;
    $("item").value=purchase.item||"";
    renderQuote(purchase.fx_quote || displayDetails?.fxQuote);
    $("price").value=formatted(fromText&&draftQuote ? null : purchase.price);
    $("cash-buffer").value=formatted(purchase.cash_buffer);
    $("promo").checked=Boolean(purchase.pressure);
    $("urgent").checked=Boolean(purchase.urgent);
    $("check-context").open=false;
    const plan=purchase.installment;
    const base=displayDetails?.basePayment, fee=displayDetails?.monthlyFee;
    const restored=valid(base,1) && (fee===null||valid(fee,0)) && base+(fee??0)===plan?.payment;
    $("payment").value=formatted(restored ? base : plan?.payment);
    $("monthly-fee").value=formatted(restored ? fee : null);
    $("months").value=plan?.months??"";
    $("first").value=plan?.first_due||"";
    $("upfront").value=formatted(plan?.upfront);
    const rawCosts=purchase.costs, cues=[];
    const recurring=rawCosts?.recurring_idr;
    const feeHelp=copy("Isi hanya biaya yang belum masuk cicilan, misalnya langganan atau biaya admin bulanan. Kosong berarti tidak dihitung.",
      "Enter only costs not included in the instalment, such as a subscription or monthly service fee. Leave blank to exclude them.");
    say($("fee-hint"), fromText && valid(recurring,1)
      ? copy("Biaya bulanan terbaca: ", "Monthly cost detected: ")+rupiah(recurring)+copy(". Tambahkan hanya kalau belum termasuk cicilan. ", ". Include it only if it is outside the instalment. ")+feeHelp
      : feeHelp);
    if (fromText && plan?.upfront==null && rawCosts) {
      if (valid(rawCosts.down_payment_idr,0)) cues.push(copy("DP terbaca: ","Deposit found: ")+rupiah(rawCosts.down_payment_idr));
      if (valid(rawCosts.one_off_fees_idr,0)) cues.push(copy("Biaya sekali bayar terbaca: ","One-off fees found: ")+rupiah(rawCosts.one_off_fees_idr));
    }
    $("upfront-cues").hidden=!cues.length;
    say($("upfront-cues"),cues.length ? cues.join(" · ")+copy(". Cek total biaya awal sebelum mengisi.",". Check the total upfront cost before entering it.") : "");
    const previousMethod=displayDetails?.paymentMethod??(!fromText?purchase.payment_method:null);
    const method=plan && financed(previousMethod) ? previousMethod
      : !plan && purchase.payment_method==="cash" ? "cash" : null;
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
      const tomorrow = new Date(Date.parse(today) + 86400000).toISOString().slice(0,10);
      $("first").min=tomorrow;
      say($("date-hint"),copy("Pilih tanggal mulai ","Choose a date from ")+day(tomorrow)+".");
      $("profile-error").hidden=true;
      check();
    } catch {
      if (!current()) return;
      reflectionBudget=null;
      $("profile-error").hidden=false;
    }
  }

  $("retry-profile").onclick=loadProfile;
  $("text").addEventListener("input",()=>{if(!reading) setNotice();check();});
  for(const id of ["item","price","payment","upfront","monthly-fee","months","first","promo","urgent","cash-buffer"]) {
    $(id).addEventListener("input",check);
  }
  $("fx-apply").onclick=()=>{
    if (!draftQuote || draftQuote.stale) return;
    $("price").value=formatted(draftQuote.idr);
    priceEdited=true;
    $("price").focus();
    check();
  };
  payButtons.forEach(b=>b.addEventListener("click",()=>{
    if (pay && (pay==="credit")!==(b.dataset.pay==="credit")) {
      for (const id of ["payment","months","first","upfront","monthly-fee"]) $(id).value="";
    }
    selectMethod(b.dataset.pay);
  }));
  document.querySelectorAll("#examples button").forEach(b=>b.addEventListener("click",()=>{
    cancelRead();
    $("text").value=english() && b.dataset.exampleEn ? b.dataset.exampleEn : b.dataset.example;
    setNotice(); check(); $("text").focus();
  }));

  // The OCR result fills an unsaved review form.
  const receiptDock=$("receipt-dock"), receiptStatus=$("receipt-draft-status");
  let receiptAttempt=0, receiptAccepted=0, priceAtScan="";
  receiptDock.addEventListener("antive:receipt-start",event=>{
    const r=event.detail;
    if (r?.source==="receipt_ocr"&&Number.isSafeInteger(r.attempt)&&r.attempt>receiptAttempt) {
      receiptAttempt=r.attempt;
      priceAtScan=$("price").value;
      cancelRead();
    }
  });
  receiptDock.addEventListener("antive:receipt-draft",event=>{
    const r=event.detail;
    if (!r || r.source!=="receipt_ocr" || r.attempt!==receiptAttempt || r.attempt<=receiptAccepted) return;
    if (r.user_confirmed!==true || !["total","subtotal","price"].includes(r.kind)) return;
    const quote=receiptMyrQuote(r.myr_sen);
    if(!quote&&(!valid(r.amount_idr,1)||r.amount_idr>1e9))return;
    receiptAccepted=r.attempt;
    if (dialog.open) return;
    cancelRead();
    const preservePrice=step===2 && $("price").value.trim() && (priceEdited || $("price").value!==priceAtScan);
    if (step===1) fill();
    const name=typeof r.item==="string" ? r.item.trim() : "";
    const safeName=name.replace(/(?<=\d)\.(?=\d)/g,"");
    if (name.length<=72 && /^[\p{L}\p{N}][\p{L}\p{N}\s'’()\-+]{1,71}$/u.test(safeName) && !$("item").value.trim()) $("item").value=name;
    if (!preservePrice) $("price").value=quote?"":formatted(r.amount_idr);
    if(quote||!preservePrice)renderQuote(quote);
    setNotice();
    show(2);
    const receiptMessage=preservePrice
      ? copy("Harga yang kamu ubah tetap dipakai. Periksa nama dan cara bayar.","Your edited price was kept. Review the item and payment method.")
      : quote
        ? copy("Periksa estimasi ringgit ke rupiah sebelum mengisi harga tunai.","Check the ringgit-to-rupiah estimate before filling the cash price.")
        : copy("Nominal dari gambar masuk ke draf. Periksa nama, harga, dan cara bayar sebelum lanjut.","The amount from the image is in your draft. Review the item, price and payment method before continuing.");
    say(receiptStatus,receiptMessage);
    receiptStatus.hidden=false;
    (quote ? $("fx-apply") : $("item").value.trim() ? $("price") : $("item")).focus();
  });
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
      const foreignText=/(?:[$€£¥￥]\s*\d|\b(?:usd|gbp|eur|jpy|cny|rmb|aud|sgd|cad|myr|rm|hkd|sar|aed|krw|thb|inr|ringgit)\s*\d|\d[\d.,]*\s*(?:usd|gbp|eur|jpy|cny|rmb|aud|sgd|cad|myr|rm|hkd|sar|aed|krw|thb|inr|dollars?|euros?|pounds?|yen|yuan|ringgit)\b)/iu.test(text);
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
      else if(intent==="expense") setNotice("",true);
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

  function finishReflection(labResult=null) {
    const context = reflection;
    if (!labResult && (!context || socratic.analyze(context).status !== "ready")) return;
    check();
    if (next.disabled || step !== 2) { dialog.close(); return; }
    const extra=followup ? followupRules.clean(followup.value) : null;
    if (followup && (!extra || followup.index!==followup.questions.length)) return;
    const {basePayment,monthlyFee,payload}=confirmedPurchase();
    try {
      const answers=labResult ? {regret_lab:labResult} : {socratic_context:context,
        ...(extra ? {context_followup:extra} : {})};
      saveDraft(payload,{basePayment,monthlyFee,fxQuote:draftQuote,paymentMethod:pay,...answers});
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
    reflection=followup=regret=null;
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
      if (result) finishReflection(result);
      else drawRegretQuestion();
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
    fill({...previous.purchase,payment_method:previous.purchase.payment_method??(previous.purchase.installment?"installment":"cash")},false,previous.displayDetails);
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
