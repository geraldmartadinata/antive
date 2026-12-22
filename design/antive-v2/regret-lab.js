(() => {
  "use strict";
  // Authored counts for a synthetic reflection exercise, not observations or
  // a calibrated prediction. Rows represent practical / pressure / mixed patterns.
  const VERSION=3, MIN=2, ROUTED_MAX=5, MIN_GAIN=.065;
  const impulseQuestions=["planning","urge"];
  const MAX=ROUTED_MAX+impulseQuestions.length;
  const cats=["phone","shoe","tumbler","generic"];
  const bank={
    replacement:{a:["needed_now","has_spare","not_replacement"],n:[[46,20,34],[6,18,76],[18,30,52]],r:"replacement"},
    device_condition:{cat:"phone",a:["works","limited","failed","first_device"],n:[[8,34,36,22],[78,14,4,4],[41,34,12,13]],r:"device"},
    productivity:{cat:"phone",a:["essential_tasks","clear_upgrade","preference"],n:[[57,36,7],[6,24,70],[20,48,32]],r:"device",after:"device_condition"},
    first_use:{a:["scheduled","general","none_yet"],n:[[76,20,4],[13,32,55],[32,46,22]],r:"use"},
    trend_survives:{cat:"shoe",a:["same_choice","consider_other","no_longer"],n:[[76,19,5],[15,34,51],[36,46,18]],r:"pressure",group:"external"},
    existing_alternative:{cat:"tumbler",a:["adequate","not_fit","none"],n:[[11,49,40],[77,15,8],[43,35,22]],r:"use"},
    identity:{cat:"tumbler",a:["function","both","mostly_look"],n:[[72,23,5],[8,29,63],[30,48,22]],r:"use",after:"existing_alternative"},
    need:{a:["essential","planned_use","discretionary"],n:[[48,45,7],[5,20,75],[19,48,33]],r:"use"},
    planning:{a:["prior_plan","new_today","changed_plan"],n:[[72,9,19],[12,72,16],[35,38,27]],r:"planning"},
    urge:{a:["quiet","some","strong"],n:[[55,36,9],[8,31,61],[28,49,23]],r:"urge"},
    promo_persists:{a:["same_choice","consider_other","no_longer"],n:[[76,19,5],[14,35,51],[36,46,18]],r:"pressure",group:"external",promo:true},
    deadline:{a:["documented","uncertain","none"],n:[[26,8,66],[15,64,21],[23,34,43]],r:"deadline",promo:true},
    alternatives:{a:["compared","one_seen","none"],n:[[70,24,6],[19,29,52],[36,41,23]],r:"alternatives"},
    funding:{a:["confirmed","check_again","not_ready"],n:[[58,35,7],[18,41,41],[32,44,24]],r:"budget",guard:"funding"},
    payment:{a:["reviewed","partly","not_yet"],n:[[57,35,8],[16,35,49],[33,44,23]],r:"budget",guard:"payment"},
  };
  const primary={phone:["device_condition","productivity"],
    shoe:["first_use","trend_survives"],tumbler:["existing_alternative","identity"],generic:[]};
  const all=Object.keys(bank);
  const norm=v=>{const s=v.reduce((a,b)=>a+b,0);return v.map(value=>value/s);};
  const H=v=>v.reduce((s,p)=>p ? s-p*Math.log2(p) : s,0);
  const likelihood=Object.fromEntries(all.map(id=>[id,bank[id].n.map(row=>norm(row.map(n=>n+1)))]));
  const owns=(obj,key)=>Object.hasOwn(obj,key);
  const obj=v=>v!==null && typeof v==="object" && !Array.isArray(v);
  const exact=(v,keys)=>obj(v) && Reflect.ownKeys(v).length===keys.length && keys.every(k=>owns(v,k));
  function scoreFor(answers) {
    let posterior=[1/3,1/3,1/3];
    for (const [id,value] of Object.entries(answers)) {
      const col=bank[id].a.indexOf(value);
      posterior=norm(posterior.map((p,row)=>p*likelihood[id][row][col]));
    }
    return posterior;
  }
  function expectedGain(p,id) {
    const cond=likelihood[id], rows=bank[id].a.length;
    let remaining=0;
    for(let outcome=0;outcome<rows;outcome++){
      const joint=p.map((prob,k)=>prob*cond[k][outcome]);
      const chance=joint.reduce((a,b)=>a+b,0);
      remaining+=chance*H(norm(joint));
    }
    return Math.max(0,H(p)-remaining);
  }

  function rawCategory(item) {
    const phone=/(?:\biphone(?:\b|(?=\d))|\b(?:smartphone|handphone|phone|ponsel|hp|samsung\s+galaxy|telepon genggam)\b)/i.test(item);
    const shoe=/\b(?:sepatu|sneakers?|shoes?|running\s+trainer|adizero)\b/i.test(item);
    const tumbler=/\b(?:tumbler|botol minum|water bottle|travel mug|quencher)\b/i.test(item);
    const accessories=/\b(?:case|casing|pelindung|protector|cover|charger|kabel|cable|printer|scanner|cartridge|monitor)\b/i.test(item);
    const bundled=/\b(?:iphone(?=\b|\d)|(?:phone|ponsel|hp)\b)[^.!?]*?\b(?:plus|dengan|beserta|termasuk|with|including|bonus)\s+(?:case|casing|pelindung|protector|cover|charger|kabel|cable)\b/i.test(item);
    const blockedAccessory=phone&&accessories&&!bundled;
    const found=[phone&&!blockedAccessory?"phone":null,shoe?"shoe":null,tumbler?"tumbler":null].filter(Boolean);
    return {category:found.length===1 ? found[0] : "generic",mixed:found.length>1,blockedAccessory};
  }
  function start(options={}) {
    if (!obj(options)) options={};
    const item=typeof options.item==="string" ? options.item.trim().slice(0,100) : "";
    let classification=null;
    try { classification=window.AntiveCatalog?.classify(item)||null; } catch { /* conservative fallback */ }
    const commercial=rawCategory(item);
    const explicitCategory=classification?.category;
    // An unverified brand spelling does not erase a separately explicit category noun.
    const ambiguous=Array.isArray(classification?.ambiguity)&&classification.ambiguity.some(flag=>
      flag!=="unverified_brand_spelling" || commercial.category==="generic");
    const support=cats.includes(explicitCategory)&&explicitCategory!=="generic";
    const category=ambiguous||commercial.mixed ? "generic" : classification
      ? support&&!(commercial.blockedAccessory&&explicitCategory==="phone") ? explicitCategory : "generic"
      : commercial.category;
    const brand=category==="tumbler" && (classification
      ? classification.brand==="Stanley" : /\bStanley\b/i.test(item));
    return {version:VERSION,category,
      // Facts are for in-session eligibility, not persisted or used as evidence of impulse.
      facts:{brand,promo:options.promoCue===true,financing:options.financing===true,
        gap:options.knownCurrentShortfall===true,variant:item.split(/\s+/u).length%2},
      answers:{},trace:[]};
  }

  function eligible(state,id) {
    const q=bank[id], a=state.answers;
    if(owns(a,id) || (q.cat && state.category!==q.cat) || (q.after && !owns(a,q.after))) return false;
    if(q.promo && (!state.facts.promo || id==="promo_persists"&&a.deadline==="none")) return false;
    if(q.guard==="payment"&&!state.facts.financing || q.guard==="funding"&&!state.facts.gap) return false;
    if(q.group && state.trace.some(key=>bank[key].group===q.group)) return false;
    // Keep related follow-up purposeful. No prior answer is treated as a verified external fact.
    if(id==="identity" && a.existing_alternative==="none" && !state.facts.brand) return false;
    if(id==="need" && owns(a,"first_use") || id==="first_use" && owns(a,"need")) return false;
    // The phone questions already cover a broken or missing device.
    if(id==="replacement" && state.category==="phone") return false;
    if(["existing_alternative","need"].includes(id) && a.replacement==="needed_now") return false;
    return true;
  }
  function rank(state) {
    if(!obj(state)||!cats.includes(state.category)||!obj(state.facts)||!obj(state.answers)||
      !Array.isArray(state.trace)||state.trace.length>=MAX||
      state.trace.some(id=>!owns(bank,id))||Object.entries(state.answers).some(([id,value])=>
        !owns(bank,id)||!bank[id].a.includes(value))) return [];
    const p=scoreFor(state.answers);
    let ids=all.filter(id=>eligible(state,id));
    // No outcome score can skip a known operational gap or a chosen instalment schedule.
    // When one is eligible, audit it before remaining purely creative questions.
    const guards=ids.filter(id=>bank[id].guard);
    const impulse=ids.filter(id=>impulseQuestions.includes(id));
    if(ids.includes("replacement")) ids=["replacement"];
    else if(state.trace.length>=ROUTED_MAX) ids=impulse;
    else if(guards.length) ids=guards;
    else {
      const grounded=ids.filter(id=>primary[state.category].includes(id));
      if(grounded.length) ids=grounded;
      else if(ids.includes("deadline")) ids=["deadline"];
      else if(impulse.length) ids=impulse;
    }
    return ids.map(purpose=>({purpose,gain:expectedGain(p,purpose)}))
      .sort((x,y)=>y.gain-x.gain || all.indexOf(x.purpose)-all.indexOf(y.purpose));
  }
  function best(state) {
    const first=rank(state)[0];
    if(!first) return null;
    const q=bank[first.purpose];
    const core=primary[state.category].includes(first.purpose) || impulseQuestions.includes(first.purpose) ||
      first.purpose==="replacement" ||
      (first.purpose==="deadline"&&state.facts.promo);
    if(state.trace.length>=MIN && first.gain<MIN_GAIN && !q.guard&&!core) return null;
    return first;
  }

  const words={
    phone:[["ponsel ini","ponsel yang sekarang"],["this phone","your current phone"]],
    shoe:[["sepatu ini","sepatu yang sekarang"],["these shoes","your current shoes"]],
    tumbler:[["tumbler ini","botol minum yang sekarang"],["this tumbler","your current bottle"]],
    generic:[["barang ini","barang yang sekarang"],["this purchase","what you already have"]],
  };
  const options={
    needed_now:["Ya, dan saya tidak punya pengganti yang bisa dipakai","Yes, and I have nothing else I can use"],
    has_spare:["Ya, tapi masih ada yang bisa dipakai","Yes, but I still have one I can use"],
    not_replacement:["Bukan","No"],
    works:["Masih cukup untuk kebutuhan utama","It still meets my main needs"],
    limited:["Masih bisa dipakai, tapi ada fungsi penting yang terganggu","It works, but an important function is limited"],
    failed:["Sudah tidak berfungsi untuk kebutuhan utama","It no longer meets my main needs"],
    first_device:["Belum punya ponsel","I don’t currently have a phone"],
    essential_tasks:["Untuk pekerjaan, kuliah, atau tugas penting yang terhambat","For blocked work, study or another important task"],
    clear_upgrade:["Ada fungsi yang berguna, tapi tugas utama masih bisa dilakukan","The upgrade would help, but I can still do the main tasks"],
    preference:["Lebih karena preferensi atau ingin model baru","Mainly personal preference or a newer model"],
    scheduled:["Sudah ada kegiatan atau waktu pemakaian","I have a specific activity or time in mind"],
    general:["Ada kegunaan, belum ada jadwal","I have a use in mind but no date"],
    none_yet:["Belum tahu akan dipakai untuk apa","I don’t have a use in mind yet"],
    same_choice:["Tetap saya pilih","I’d still choose it"],
    consider_other:["Saya akan membandingkan opsi lain","I’d compare alternatives"],
    no_longer:["Tidak lagi jadi pilihan","It would no longer be my choice"],
    adequate:["Fungsinya masih cukup","It still does what I need"],
    not_fit:["Ada kebutuhan yang belum terpenuhi","It doesn’t meet one of my needs"],
    none:["Tidak ada","None"],
    function:["Terutama fungsi","Mainly function"],
    both:["Fungsi dan tampilan sama penting","Function and appearance matter equally"],
    mostly_look:["Terutama tampilan atau merek","Mainly the look or brand"],
    essential:["Untuk kebutuhan penting yang belum terpenuhi","An important unmet need"],
    planned_use:["Untuk pemakaian yang sudah direncanakan","A use I have planned"],
    discretionary:["Untuk kesenangan atau preferensi pribadi","Enjoyment or personal preference"],
    prior_plan:["Sudah saya rencanakan sebelum hari ini","I’d already planned to buy it before today"],
    new_today:["Baru kepikiran hari ini","I only thought of buying it today"],
    changed_plan:["Awalnya mau beli yang lain, lalu berubah pikiran","I was planning to buy something else, then changed my mind"],
    quiet:["Tidak terlalu ingin","Not especially"],
    some:["Cukup ingin","Somewhat"],
    strong:["Sangat ingin","Very much"],
    documented:["Ada dan saya sudah cek syarat atau tanggalnya","Yes, I’ve checked the terms or date"],
    uncertain:["Ada klaim batas waktu, belum saya cek","There’s a deadline claim I haven’t checked"],
    compared:["Sudah membandingkan fungsi dan biaya","I compared function and cost"],
    one_seen:["Baru melihat satu pilihan lain","I’ve only looked at one alternative"],
    confirmed:["Sudah ada dana terpisah yang cukup","I have separate funds set aside"],
    check_again:["Masih perlu cek sumber dananya","I still need to check the funding"],
    not_ready:["Belum ada dana tanpa mengganggu kebutuhan lain","I don’t have separate funds available"],
    reviewed:["Sudah mengecek total, biaya, dan tanggal pertama","I checked the total, fees and first due date"],
    partly:["Baru mengecek sebagian","I checked some of those details"],
    not_yet:["Belum mengecek","I haven’t checked yet"],
  };
  const rationale={
    replacement:["Membedakan kebutuhan mendesak, seperti barang yang rusak, dari keinginan sesaat.","Separates an urgent need, such as something that broke, from a passing want."],
    device:["Memeriksa kondisi atau fungsi perangkat tanpa menyimpulkan bahwa penggantian wajib.","Checks the device’s current condition or function without assuming replacement is necessary."],
    use:["Memilah kegunaan nyata, pilihan yang sudah ada, dan preferensi.","Separates specific uses, existing options and preferences."],
    pressure:["Memeriksa apakah dorongan berubah jika tekanan berkurang.","Checks whether the decision changes when pressure is reduced."],
    planning:["Memeriksa apakah pembelian sudah direncanakan, baru terpikir, atau berawal dari perubahan rencana.","Checks whether the purchase was planned, just considered, or a change of plans."],
    urge:["Menanyakan seberapa ingin kamu beli sekarang.","Asks how much you want to buy right now."],
    deadline:["Memisahkan batas waktu yang kamu cek dari klaim yang belum pasti.","Separates a deadline you checked from an unverified claim."],
    alternatives:["Memeriksa apakah fungsi dan biaya opsi lain sudah dibandingkan.","Checks whether you compared the function and cost of alternatives."],
    budget:["Memeriksa kesiapan pembayaran, terpisah dari alasan dan dorongan membeli.","Checks payment readiness separately from reasons and urges."],
  };
  function phrase(id,state,en) {
    const [item,owned]=words[state.category][en?1:0], a=state.answers;
    const flip=(state.facts.variant+state.trace.length)%2===1;
    const q=(id,enText)=>en?enText:id;
    switch(id){
      case "replacement": return q("Apakah "+item+" untuk mengganti yang rusak atau hilang?", "Are you buying "+(state.category==="generic" ? "this item" : item)+" to replace something broken or lost?");
      case "device_condition": return flip
        ? q("Bagaimana kondisi ponsel yang kamu pakai sekarang untuk tugas utama?", "How does your current phone handle your main tasks?")
        : q("Apakah ponsel yang kamu pakai masih bisa menjalankan fungsi utama?", "Can your current phone still handle its main functions?");
      case "productivity": {
        const missing=["limited","failed","first_device"].includes(a.device_condition);
        return missing
          ? q("Kalau memilih "+item+", apakah ada tugas kerja atau kuliah yang terbantu secara langsung?", "Would "+item+" directly help with work or study tasks you need to do?")
          : q("Kalau "+owned+" masih berfungsi, apa fungsi tambahan yang ingin kamu dapat dari pilihan ini?", "If "+owned+" still works, what would this choice help you do that it cannot?");
      }
      case "first_use": return state.category==="shoe"
        ? q("Kegiatan apa yang sudah kamu rencanakan untuk pemakaian pertama "+item+"?", "What activity, if any, have you planned for your first use of "+item+"?")
        : flip ? q("Kapan kamu membayangkan mulai memakai "+item+"?", "When do you expect to start using "+item+"?")
          : q("Sudah ada waktu dan kegunaan pertama yang jelas untuk "+item+"?", "Do you already have a time and purpose in mind for "+item+"?");
      case "trend_survives": return flip
        ? q("Jika modelnya tidak sedang ramai, apakah "+item+" tetap akan kamu pilih?", "If the style weren’t trending, would you still choose "+item+"?")
        : q("Kalau kamu hanya membandingkan kecocokan dan kenyamanan, apakah "+item+" tetap pilihanmu?", "If you compared only fit and comfort, would you still choose "+item+"?");
      case "existing_alternative": return q("Apakah "+owned+" sudah cukup untuk kebutuhan yang ingin dijawab oleh "+item+"?", "Does "+owned+" already meet the need you have in mind for "+item+"?");
      case "identity": return state.facts.brand
        ? q("Kalau fungsinya setara dengan tumbler merek lain, apa yang membuat pilihan ini lebih cocok buatmu?", "If another tumbler worked just as well, what makes this choice a better fit for you?")
        : q("Untuk "+item+", mana yang paling kamu cari: fungsi, tampilan, atau keduanya?", "For "+item+", what matters most to you: function, appearance or both?");
      case "need": return q("Kebutuhan seperti apa yang ingin kamu penuhi dengan "+item+"?", "What kind of need are you hoping to meet with "+item+"?");
      case "planning": return q("Mana yang paling menggambarkan rencanamu untuk beli "+item+"?", "Which best describes your plans for buying "+(state.category==="generic" ? "this item" : item)+"?");
      case "urge": return q("Seberapa ingin kamu beli "+item+" sekarang?", "How much do you want to buy "+(state.category==="generic" ? "this item" : item)+" right now?");
      case "promo_persists": return q("Kalau promo tidak berlaku, apakah "+item+" masih jadi pilihanmu?", "Without a promotion, would you still choose "+item+"?");
      case "deadline": return q("Untuk keputusan tentang "+item+", adakah batas promo yang waktu berakhir atau syaratnya sudah kamu cek?", "For "+item+", is there a promotion deadline whose terms or ending time you’ve checked?");
      case "alternatives": return q("Seberapa jauh kamu sudah membandingkan "+item+" dengan pilihan yang memenuhi kebutuhan yang sama?", "How far have you compared "+item+" with options that meet the same need?");
      case "funding": return q("Untuk menutup selisih pembayaran "+item+", adakah dana terpisah tanpa mengambil dari tagihan atau kebutuhan pokok?", "Can you cover the payment gap for "+item+" without using money needed for bills or essentials?");
      case "payment": return q("Sebelum memilih cicilan "+item+", sudah cek total pembayaran, biaya tambahan, dan tanggal bayar pertama?", "Before choosing instalments for "+item+", have you checked the total, extra fees and first due date?");
      default: return "";
    }
  }
  const choiceLabel=(id,key,i)=>key==="none"&&id==="deadline"
    ? ["Tidak ada batas promo","No promotional deadline"][i] : options[key][i];
  function next(state,lang="id") {
    const candidate=best(state);
    if(!candidate) return null;
    const id=candidate.purpose, en=lang==="en"||lang==="en-US", i=en?1:0;
    return {purpose:id,question:phrase(id,state,en),
      choices:bank[id].a.map(key=>({id:key,label:choiceLabel(id,key,i)})),
      reason:rationale[bank[id].r][i]};
  }
  function answer(state,purpose,value) {
    if(best(state)?.purpose!==purpose || !bank[purpose]?.a.includes(value)) return null;
    return {...state,answers:{...state.answers,[purpose]:value},trace:[...state.trace,purpose]};
  }
  function clean(value) {
    if(!exact(value,["version","category","answers","trace"]) || ![1,2,VERSION].includes(value.version) ||
      !cats.includes(value.category) || !obj(value.answers) || !Array.isArray(value.trace) ||
      value.trace.length<MIN || value.trace.length>MAX ||
      Reflect.ownKeys(value.answers).length!==value.trace.length ||
      new Set(value.trace).size!==value.trace.length) return null;
    const a={};
    for(const id of value.trace){
      if(!owns(bank,id) || !owns(value.answers,id)) return null;
      const q=bank[id], response=value.answers[id];
      if(!q.a.includes(response) || q.cat&&q.cat!==value.category || q.after&&!owns(a,q.after) ||
        q.group&&Object.keys(a).some(k=>bank[k].group===q.group) ||
        id==="need"&&owns(a,"first_use") || id==="first_use"&&owns(a,"need")) return null;
      a[id]=response;
    }
    return {version:value.version,category:value.category,answers:a,trace:[...value.trace]};
  }
  function finish(state) {
    if(!state || best(state)) return null;
    return clean({version:VERSION,category:state.category,answers:state.answers,trace:state.trace});
  }
  function trace(value,lang="id") {
    const valid=clean(value), i=lang==="en"||lang==="en-US"?1:0;
    return valid ? valid.trace.map(purpose=>({purpose,reason:rationale[bank[purpose].r][i]})) : [];
  }

  // How impulsive each answer is, from 0 (not at all) to 2 (clearly). An impulse buy is a strong
  // urge together with little planning or thought, so no single answer decides the index.
  // Weights are a reasoned choice, not learned from users: docs/indeks-sinyal-impulsif.md.
  // Funding and payment answers are about affordability and stay in the budget result.
  const impulseParts=[
    {key:"urge",weight:3,levels:{urge:{quiet:0,some:1,strong:2}}},
    {key:"planning",weight:2,levels:{planning:{prior_plan:0,changed_plan:1,new_today:2}}},
    {key:"thought",weight:1,levels:{
      device_condition:{failed:0,limited:0,first_device:0,works:2},
      productivity:{essential_tasks:0,clear_upgrade:1,preference:2},
      first_use:{scheduled:0,general:1,none_yet:2},
      need:{essential:0,planned_use:0,discretionary:2},
      existing_alternative:{not_fit:0,none:0,adequate:2},
      identity:{function:0,both:1,mostly_look:2},
      alternatives:{compared:0,one_seen:1,none:2}}},
    {key:"pressure",weight:1,levels:{
      trend_survives:{same_choice:0,consider_other:1,no_longer:2},
      promo_persists:{same_choice:0,consider_other:1,no_longer:2},
      deadline:{none:0,documented:1,uncertain:2}}},
  ];
  // Needing a replacement now explains both the urge and the missing plan, so neither adds points.
  // Promo pressure and thin comparison still count: a replacement can also be overbought.
  const urgentNeed=a=>a.replacement==="needed_now" ||
    ["failed","limited","first_device"].includes(a.device_condition)&&a.productivity==="essential_tasks";
  // Each part averages the questions that were asked. Parts that were never asked are left out,
  // so a skipped question neither raises nor lowers the index.
  function impulseBreakdown(value,lang="id") {
    const valid=clean(value), i=lang==="en"||lang==="en-US"?1:0;
    if(!valid || valid.version!==VERSION || impulseQuestions.some(id=>!owns(valid.answers,id))) return null;
    const urgent=urgentNeed(valid.answers);
    const asked=impulseParts.flatMap(({key,weight,levels})=>{
      const ids=valid.trace.filter(id=>owns(levels,id));
      if(!ids.length) return [];
      const excused=urgent&&impulseQuestions.includes(key);
      const level=excused?0:ids.reduce((sum,id)=>sum+levels[id][valid.answers[id]],0)/(2*ids.length);
      return [{key,weight,level,excused,answers:ids.map(id=>choiceLabel(id,valid.answers[id],i))}];
    });
    const total=asked.reduce((sum,part)=>sum+part.weight,0);
    // Whole points that add up to 100, so the parts on screen always add up to the index.
    const parts=asked.map(({key,weight,level,excused,answers})=>{
      const maximum=Math.round(100*weight/total);
      return {key,excused,answers,points:Math.round(maximum*level),maximum};
    });
    return {index:parts.reduce((sum,part)=>sum+part.points,0),urgent,parts};
  }
  function impulseIndex(value) {
    const valid=clean(value);
    if(valid?.version===VERSION) return impulseBreakdown(valid)?.index??null;
    // Saved checks keep the index they were shown with.
    const urge=({quiet:0,some:50,strong:100})[valid?.answers.urge];
    if (urge===undefined) return null;
    if (valid.version===2) return urge;
    const planning=({prior_plan:0,changed_plan:1,new_today:2})[valid.answers.planning];
    return planning===undefined?null:Math.round(planning*20+urge*.6);
  }
  function features(value,headroom=null) {
    const valid=clean(value);
    if(!valid) return null;
    const a=valid.answers;
    const replacements=["limited","failed"].includes(a.device_condition)&&a.productivity==="essential_tasks";
    return {planned:a.planning==="prior_plan"?true:a.planning==="new_today"?false:null,
      urge:({quiet:0,some:2,strong:5})[a.urge]??null,
      promoActive:a.deadline==="documented"?true:a.deadline==="none"?false:null,
      deadlineContext:a.deadline??null,
      compared:a.alternatives==="compared"?true:owns(a,"alternatives")?false:null,
      need:replacements||a.replacement==="needed_now"?"essential_replacement":a.need==="planned_use"||a.first_use==="scheduled"?"planned_use":
        a.need==="discretionary"?"discretionary":null,
      headroom:["clear","tight","short"].includes(headroom)?headroom:null};
  }

  window.AntiveRegretLab=Object.freeze({version:VERSION,start,next,answer,finish,clean,trace,impulseIndex,impulseBreakdown,urgentNeed,features,rank});
})();
