(() => {
  "use strict";
  const maximum=1e12, version=1, gapFloor=50_000;
  const fieldKinds=Object.freeze({
    budget:Object.freeze(["cash_gap","financing_detail"]),
    purchase:Object.freeze(["no_promo","replacement","near_term_use"]),
  });
  const plansByKind=Object.freeze(Object.fromEntries(
    Object.entries(fieldKinds).flatMap(([field,kinds])=>kinds.map(kind=>[kind,field]))
  ));
  const amount=(value,min=0)=>Number.isSafeInteger(value) && value>=min && value<=maximum;
  const date=value=>typeof value==="string" && /^[1-9]\d{3}-\d{2}-\d{2}$/.test(value) &&
    Number.isFinite(Date.parse(value)) && new Date(Date.parse(value)).toISOString().slice(0,10)===value;
  const significantGap=(value,room)=>amount(room) && Number.isSafeInteger(value) &&
    value-room>=Math.max(gapFloor,Math.ceil(room/2));
  const namedDevice=item=>typeof item==="string" &&
    /\b(?:iphone(?=\b|\d)|(?:smartphone|handphone|phone|ponsel|hp|telepon genggam|laptop|macbook|chromebook|tablet|ipad)\b)/i.test(item) &&
    !/\b(?:case|casing|pelindung|protector|cover|charger|kabel|cable|aksesori|accessor(?:y|ies)|stand|printer|scanner|cartridge|monitor)\b/i.test(item);

  function financingPrompt(plan,budget) {
    const due=plan?.first_due, today=budget?.today, income=budget?.next_income?.on;
    const upfront=plan?.upfront, periodic=plan?.payment;
    const knownDate=date(due) && (!date(today) || due>=today);
    const knownCash=amount(upfront), knownPayment=amount(periodic,1);
    const complete=knownDate && knownCash && knownPayment &&
      Number.isInteger(plan?.months) && plan.months>=1 && plan.months<=60;
    if (!complete) return true;
    // The upfront amount is due now. Only add a known first instalment if
    // it occurs strictly before the loaded next payday; do not guess beyond it.
    const samePeriod=date(today) && date(income) && income>today && due>=today && due<income;
    return significantGap(upfront+(samePeriod ? periodic : 0),budget?.room);
  }

  function plan({budget,purchase,paymentMethod,context}={}) {
    const assessed=window.AntiveSocratic?.analyze(context);
    if (!purchase || assessed?.status!=="ready") return [];
    const {band}=assessed;
    const kind=paymentMethod==="cash" && amount(purchase.price) && significantGap(purchase.price,budget?.room)
      ? "cash_gap" : ["paylater","credit"].includes(paymentMethod) && financingPrompt(purchase.installment,budget)
        ? "financing_detail" : null;
    const device=namedDevice(purchase.item);
    const affordableCash=paymentMethod==="cash" && amount(purchase.price) &&
      amount(budget?.room) && purchase.price<=budget.room;
    const mixed=affordableCash && (context.urge>=4 || context.planned<=1);
    const checkDevice=kind==="cash_gap" && device;
    const followup=checkDevice ? "replacement" : band==="light" && !mixed ? null
      : context.pressure>=4 ? "no_promo" : device ? "replacement" : "near_term_use";
    return [kind,followup].filter(Boolean).map(key=>({field:plansByKind[key],kind:key}));
  }

  function clean(value) {
    if (!value || typeof value!=="object" || Array.isArray(value) || value.version!==version ||
      Reflect.ownKeys(value).length!==3 ||
      ["version","budget","purchase"].some(key=>!Object.hasOwn(value,key))) return null;
    const result={version,budget:null,purchase:null};
    for (const [field,kinds] of Object.entries(fieldKinds)) {
      const answer=value[field];
      if (answer===null) continue;
      if (!answer || typeof answer!=="object" || Array.isArray(answer) ||
          Reflect.ownKeys(answer).length!==2 || !Object.hasOwn(answer,"kind") || !Object.hasOwn(answer,"answer") ||
          !kinds.includes(answer.kind) || typeof answer.answer!=="boolean") return null;
      result[field]={kind:answer.kind,answer:answer.answer};
    }
    return result.budget || result.purchase ? result : null;
  }

  window.AntiveContextFollowups=Object.freeze({version,plan,clean});
})();
