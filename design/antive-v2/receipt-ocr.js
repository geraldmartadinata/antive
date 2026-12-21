(function (root) {
  "use strict";

  const LIMIT = 1000000000;
  const MAX_BYTES = 12 * 1024 * 1024;
  const MAX_UPLOAD_BYTES = 4 * 1024 * 1024;
  const MAX_PIXELS = 18 * 1024 * 1024;
  const MAX_SIDE = 2400;
  const MIN_LINE_CONFIDENCE = 72;
  const AUTO_LINE_CONFIDENCE = 86;
  const KINDS = ["total", "subtotal", "price"];
  // Ordered, anchored meanings. The word Total cannot absorb another label.
  const LABELS = [
    ["protection", /^(?:total\s+)?(?:biaya\s+)?proteksi\s+produk\b/i],
    ["discount_shipping", /^(?:(?:sub[ -]?total|total)\s+)?(?:diskon|potongan)\s+(?:pengiriman|ongkos\s+kirim|ongkir)\b/i],
    ["discount_promo", /^(?:total\s+)?(?:diskon|potongan)\s+(?:produk|barang|toko|pesanan)\b/i],
    ["discount_all", /^(?:total\s+)?(?:diskon|potongan)(?=\s*(?:[:：]|\+|−|-|rp\b|rp(?=\d)|idr\b|$))/i],
    ["voucher", /^(?:total\s+)?(?:voucher\s+diskon|voucher|kupon)(?:\s+(?:toko|shopee|promo))?(?:\s+digunakan)?\b/i],
    ["coins", /^(?:penggunaan\s+koin(?:\s+shopee)?|penukaran\s+koin(?:\s+shopee)?|koin(?:\s+shopee)?(?:\s+(?:digunakan|dipakai))?|shopee\s+coins)\b/i],
    ["shipping", /^(?:(?:sub[ -]?total|total)\s+pengiriman|(?:total\s+)?(?:biaya\s+pengiriman|ongkos\s+kirim|ongkir|shipping(?:\s+(?:fee|charge))?))\b/i],
    ["service", /^(?:total\s+)?(?:biaya\s+(?:layanan|admin|jasa\s+aplikasi)|service\s+fee)\b/i],
    ["handling", /^(?:total\s+)?(?:biaya\s+penanganan|handling(?:\s+fee)?)\b/i],
    ["packing", /^(?:total\s+)?(?:biaya\s+(?:kemasan|packing)|packaging(?:\s+fee)?)\b/i],
    ["tax", /^(?:total\s+)?(?:pajak|ppn|tax)\b/i],
    ["tender", /^(?:uang\s+diterima|tunai(?:\s+diterima)?|bayar\s+tunai|uang\s+bayar|bayar|cash\s+tendered|cash\s+received|cash|tendered)\b/i],
    ["change", /^(?:uang\s+kembali(?:an)?|kembali(?:an)?|change(?:\s+given)?)\b/i],
    ["paid_total", /^(?:total\s+dibayar|paid\s+total|net\s+paid)\b/i],
    ["subtotal", /^(?:sub[ -]?total(?:\s+(?:produk|barang|pesanan|belanja))?|items?\s+subtotal|total\s+(?:belanja|(?:harga\s+)?(?:barang|produk)))\b/i],
    ["final", /^(?:grand\s+total|net\s+total|amount\s+due|total\s+amount|jumlah\s+(?:pembayaran|tagihan|yang\s+harus\s+dibayar)|total\s+(?:checkout|pembayaran|bayar(?:nya)?|tagihan|yang\s+harus\s+dibayar)|yang\s+harus\s+dibayar)\b/i],
    ["order_total", /^(?:order\s+total|checkout\s+total|total\s+(?:pesanan|harga))\b/i],
    ["bare_total", /^total\b/i],
    ["price", /^(?:harga(?:\s+(?:barang|produk|satuan|jual))?|unit\s+price|price)\b/i],
  ];
  const FOREIGN_PRICE = /\b(?:USD|SGD|AUD|CAD|EUR|MYR|RM|JPY|KRW|GBP|CNY|CNH|RMB|HKD|THB|TWD|PHP|VND|INR|NZD|CHF|SAR|AED|KWD|MOP|BND|MMK|LAK|MXN|BRL|RUB|ZAR|dolar|dollar|yuan|baht)(?:\b|(?=\d))|[€£¥$₱₩₹₽]/iu;
  const IDR_LITERAL = /(?<![\p{L}\p{N}])(?:rp\.?|idr)\s*[-+−]?\s*\d(?:[\d., ]*\d)?(?:\s*(?:ribu|rb|k|juta|jt)\b)?/giu;
  const IDR_MARK = /\b(?:rp\.?|idr|rupiah)(?=\b|\s*[-+−]?\s*\d)/iu;
  const MYR_MARK = /\b(?:myr|rm|ringgit)(?=\b|\s*\d)/giu;
  const NON_PRICE = /\b(?:cashback|hemat|diskon|potongan|voucher|kupon|koin|ongkir|pengiriman|fee|biaya|saldo)\b/iu;
  const PAY_GUARDS = /\b(?:shopee\s*pay|spaylater|pay\s*later|saldo|cicilan|angsuran|installments?|per\s+(?:bulan|bln|month)|uang\s+muka|deposit|minimum\s+payment|payment\s+method|card\s+payment|card\s+tender|metode\s+pembayaran|sudah\s+dibayar|terbayar|kembalian|refund|sisa\s+tagihan)\b|[x×]\s*\d{1,2}\s*(?:bln|bulan|months?)\b/iu;
  const ADD_ROWS = new Set(["protection","shipping","service","handling","packing","tax"]);
  const SUB_ROWS = new Set(["discount_shipping","discount_promo","discount_all","voucher","coins"]);
  const FINAL_ROWS = new Set(["final","order_total","bare_total","paid_total"]);

  const isAmount = v => Number.isSafeInteger(v) && v > 0 && v <= LIMIT;
  const clean = s => String(s || "").normalize("NFKC").replace(/\s+/gu, " ").trim();
  const finite = (v) => typeof v === "number" && Number.isFinite(v);
  const box = v => v && [v.x0, v.x1, v.y0, v.y1].every(finite) && v.x1 > v.x0 && v.y1 > v.y0
    ? {x0:v.x0, y0:v.y0, x1:v.x1, y1:v.y1} : null;

  function parseAmount(s, allowZero=false) {
    const v = clean(s).replace(/^(?:rp\.?|idr)\s*/i, "");
    const local=/^(?:\d{1,3}(?:[. ]\d{3})+|\d{1,10})(?:,00)?$/.test(v);
    const english=/^(?:\d{1,3}(?:,\d{3})+|\d{1,10})(?:\.00)?$/.test(v);
    if(!local&&!english)return null;
    const amount=Number(local ? v.replace(/,00$/,"").replace(/[. ]/g,"") : v.replace(/\.00$/,"").replace(/,/g,""));
    return isAmount(amount) || (allowZero && amount===0) ? amount : null;
  }

  function parseMoney(s, allowZero=false) {
    const raw = clean(s).replace(/^[|:：]\s*/,"");
    const m = /^([+\-−])?\s*(rp\.?|idr)\s*([+\-−])?\s*(\d[\d., ]*)$/i.exec(raw);
    if (!m || (m[1] && m[3])) return null;
    const amount = parseAmount(m[4],allowZero);
    if (amount===null) return null;
    const sign = m[1] || m[3] || null;
    return {amount, sign, literal:(sign||"")+m[2]+m[4]};
  }

  function parseGrouped(s,allowZero=false) {
    const v=clean(s).replace(/^[|:：]\s*/,"");
    if(!/^[+\-−]?\s*(?:0|\d{1,3}(?:\.\d{3})+)(?:,00)?$/u.test(v))return null;
    const sign=v.match(/^[+\-−]/u)?.[0]||null;
    const amount=parseAmount(v.replace(/^[+\-−]/u,""),allowZero);
    return amount===null?null:{amount,sign,literal:v,currencyFromHeader:true};
  }

  function heading(text,currencyScope=false) {
    const s = clean(text).replace(/^[•●|]\s*/u,"");
    if (!s || s.length>132 || FOREIGN_PRICE.test(s)) return null;
    const h = LABELS.find(([,regex]) => regex.test(s));
    if (!h) return null;
    const [role,regex] = h;
    const label = s.match(regex)[0];
    let remaining=s.slice(label.length).trim();
    if(/^[|:：]+$/u.test(remaining)) remaining="";
    // An info chip following an exactly understood adjustment often OCRs as
    // &, (i), or O. Strip only this isolated visual token, not an arbitrary word.
    if (ADD_ROWS.has(role) || SUB_ROWS.has(role)) remaining=remaining.replace(/^(?:[&©®ⓘ]|[oO]|[(]\s*[iI!]\s*[)]|[?])(?=\s+[+\-−]?\s*(?:rp|idr))\s*/iu,"");
    if(role==="service") remaining=remaining.replace(/^@(?=\s+[+\-−]?\s*(?:rp|idr))\s*/iu,"");
    // Sticky cart footers may put the action label on the same OCR line.
    // Remove only this enumerated terminal control after an explicit amount.
    if (FINAL_ROWS.has(role)) remaining=remaining.replace(/\s+(?:buat\s+pesanan|place\s+order|checkout|pesan\s+sekarang)\s*$/iu,"");
    if (FINAL_ROWS.has(role)) remaining=remaining.replace(/\s*[›»>]\s*$/u,"");
    if (PAY_GUARDS.test(remaining)) return null;
    // Reject any undocumented word/suffix before the amount. Thus "Total
    // Proteksi ..." or "Total [unknown fee]" cannot become a payable total.
    if (remaining && !(currencyScope&&parseGrouped(remaining,true)) && !/^[|:：+\-−]*(?:\s*)(?:rp\.?(?:\s*[-+−]?\s*\d|$)|idr(?:\s*[-+−]?\s*\d|$))/i.test(remaining)) return null;
    return {role,label,remaining};
  }

  function classifyText(line,currencyScope=false) {
    const h=heading(line,currencyScope);
    if (!h || !h.remaining) return null;
    const adjustment = ADD_ROWS.has(h.role) || SUB_ROWS.has(h.role);
    const zero=adjustment||h.role==="change";
    const value=parseMoney(h.remaining,zero)||(currencyScope?parseGrouped(h.remaining,zero):null);
    const kind = FINAL_ROWS.has(h.role) ? "total" : h.role;
    if (!value) return {ambiguous:true,kind,role:h.role};
    const {amount, sign, literal} = value;
    if (!adjustment && sign && sign!=="+") return {ambiguous:true,kind,role:h.role};
    if (amount && ((ADD_ROWS.has(h.role) && (sign==="-" || sign==="−")) || (SUB_ROWS.has(h.role) && sign==="+"))) {
      return {ambiguous:true,kind,role:h.role};
    }
    return {kind,role:h.role,label:h.label,amount,literal,currencyFromHeader:value.currencyFromHeader===true};
  }

  function linesFrom(data) {
    if (Array.isArray(data?.lines)) {
      return data.lines.slice(0, 110).flatMap((line, block) => {
        const text = clean(line.text), bbox = box(line.bbox), confidence = line.confidence;
        if (!text || !bbox || !finite(confidence)) return [];
        return [{text, bbox, confidence, block, paragraph:0, words:text.split(" ").slice(0,18)
          .map(word=>({text:word,confidence}))}];
      });
    }
    const blocks = Array.isArray(data?.blocks) ? data.blocks : [];
    const lines = blocks.flatMap((b,block) => (b.paragraphs || []).flatMap((p,paragraph) => (p.lines || []).map(l => ({
      text:l.text, confidence:l.confidence, bbox:box(l.bbox), block, paragraph, words:Array.isArray(l.words)?l.words.slice(0,18):null
    }))));
    if (lines.length) return lines.slice(0, 110);
    return String(data?.text || "").split(/\r?\n/).slice(0, 110).map(text => ({text,confidence:data?.confidence,bbox:null}));
  }

  function reconcile(found, unclear, final) {
    const map = found.get("subtotal");
    if (!map || map.size!==1 || unclear.has("subtotal")) return null;
    const base = [...map.values()][0].amount;
    const adds = [...ADD_ROWS].flatMap(role=>Array.from(found.get(role)?.values()||[],v=>v.amount));
    const subs = [...SUB_ROWS].flatMap(role=>Array.from(found.get(role)?.values()||[],v=>v.amount));
    if (!adds.length && !subs.length) return null;
    if ([...ADD_ROWS,...SUB_ROWS].some(key=>unclear.has(key)|| (found.get(key)?.size||0)>1)) return null;
    // A discount total can already include the other discount lines. Do not
    // double-count or claim corroboration when their relationship is unknown.
    if (found.has("discount_all") && ["discount_shipping","discount_promo","voucher","coins"].some(role=>found.has(role))) return null;
    const calculated = base + adds.reduce((a,b)=>a+b,0) - subs.reduce((a,b)=>a+b,0);
    if (!isAmount(calculated)) return null;
    return {matched:calculated===final, subtotal:base, additions:adds.reduce((a,b)=>a+b,0),
      deductions:subs.reduce((a,b)=>a+b,0), calculated};
  }

  function settlement(found,unclear,total) {
    const tender=found.get("tender"), change=found.get("change");
    if(unclear.has("tender")||unclear.has("change")||tender?.size!==1||change?.size!==1)return null;
    const cash=[...tender.values()][0], returned=[...change.values()][0];
    if(!cash.bbox||!returned.bbox||cash.confidence<82||returned.confidence<82||!total?.bbox ||
      cash.bbox.y0<total.bbox.y0||returned.bbox.y0<cash.bbox.y0||cash.amount<returned.amount)return null;
    return {matched:cash.amount-returned.amount===total.amount,confidence:Math.min(cash.confidence,returned.confidence)};
  }

  const overlapX=(a,b)=>Math.min(a.x1,b.x1)-Math.max(a.x0,b.x0);
  const joinedBox=(a,b)=>({x0:Math.min(a.x0,b.x0),x1:Math.max(a.x1,b.x1),y0:Math.min(a.y0,b.y0),y1:Math.max(a.y1,b.y1)});
  function rowsOverlap(a,b) {
    const ah=a.y1-a.y0,bh=b.y1-b.y0;
    return b.x0>=a.x1 && Math.min(a.y1,b.y1)-Math.max(a.y0,b.y0)>=.65*Math.min(ah,bh) &&
      Math.abs((a.y0+a.y1-b.y0-b.y1)/2)<=.45*Math.max(ah,bh);
  }
  function follows(a,b,allowParagraph=false) {
    const g=b.bbox.y0-a.bbox.y1;
    const h=Math.max(a.bbox.y1-a.bbox.y0,b.bbox.y1-b.bbox.y0);
    const exactAlignment=Math.abs(a.bbox.x0-b.bbox.x0)<=Math.max(7,h*.4);
    const cross=allowParagraph&&b.paragraph===a.paragraph+1&&a.confidence>=92&&b.confidence>=92&&exactAlignment;
    return Number.isInteger(a.block)&&a.block===b.block&&(a.paragraph===b.paragraph||cross)&&
      g>=0&&g<=Math.max(9,h*(cross?1.45:1.15))&&overlapX(a.bbox,b.bbox)>=.44*Math.min(a.bbox.x1-a.bbox.x0,b.bbox.x1-b.bbox.x0);
  }

  function measuredMoneyConfidence(entry) {
    const words=Array.isArray(entry.amountWords)?entry.amountWords:entry.words;
    if(!Array.isArray(words)||!words.length)return entry.confidence;
    const numbers=words.filter(w=>/^[+\-−]?(?:(?:rp\.?|idr))?\s*\d[\d.,]*$/iu.test(clean(w?.text)));
    if(!numbers.length)return entry.confidence;
    const values=numbers.map(w=>w.confidence);
    return values.every(v=>finite(v)&&v>=0&&v<=100)?Math.min(entry.confidence,...values):0;
  }

  function extractCandidates(data) {
    const all=Array.isArray(data)?data.slice(0,110):linesFrom(data);
    const usable=all.filter(l=>l&&finite(l.confidence)&&l.confidence>=MIN_LINE_CONFIDENCE&&l.confidence<=100);
    const foreignScope=usable.some(l=>FOREIGN_PRICE.test(clean(l.text)));
    const currencyScope=!foreignScope && usable.some(l=>l.confidence>=86 && /^(?:mata\s+uang|currency)\s*[:：]?\s*(?:idr|rupiah)\s*$/iu.test(clean(l.text)));
    const mixedPayable=usable.some(l=>FOREIGN_PRICE.test(clean(l.text)) &&
      LABELS.some(([role,re])=>FINAL_ROWS.has(role)&&re.test(clean(l.text))));
    const entries=usable.map(l=>({...l,geometry:l.geometry||"printed_line"}));
    const amounts=usable.filter(l=>box(l.bbox) && (parseMoney(l.text,true) || currencyScope&&parseGrouped(l.text,true)));
    const labels=usable.filter(l=>heading(l.text,currencyScope)?.remaining===""&&box(l.bbox));
    const joined=new Set();
    for(const label of labels) {
      const neighbours=amounts.filter(a=>rowsOverlap(label.bbox,a.bbox));
      if(neighbours.length!==1 || labels.filter(l=>rowsOverlap(l.bbox,neighbours[0].bbox)).length!==1)continue;
      const n=neighbours[0];joined.add(label);joined.add(n);
      entries.push({text:clean(label.text)+" "+clean(n.text),confidence:Math.min(label.confidence,n.confidence),
        bbox:joinedBox(label.bbox,n.bbox),geometry:"aligned_columns",amountWords:n.words});
    }
    const adjacent=(l,a)=>follows(l,a,heading(l.text,currencyScope)?.role==="final");
    for(const label of labels) {
      if(joined.has(label)||label.confidence<88)continue;
      const close=amounts.filter(a=>!joined.has(a)&&a.confidence>=88&&adjacent(label,a));
      if(close.length!==1||labels.filter(l=>!joined.has(l)&&adjacent(l,close[0])).length!==1)continue;
      const n=close[0];
      // Never jump an intervening receipt line or across product rows.
      if(usable.some(l=>l!==label&&l!==n&&l.bbox&&l.bbox.y0>=label.bbox.y1&&l.bbox.y1<=n.bbox.y0&&overlapX(l.bbox,label.bbox)>0))continue;
      joined.add(label);joined.add(n);
      entries.push({text:clean(label.text)+" "+clean(n.text),confidence:Math.min(label.confidence,n.confidence)-2,
        bbox:joinedBox(label.bbox,n.bbox),geometry:"adjacent_lines",amountWords:n.words});
    }
    const found=new Map(),unclear=new Set();
    for(const entry of entries) {
      const hit=classifyText(entry.text,currencyScope);
      if(!hit)continue;
      const confidence=measuredMoneyConfidence(entry);
      if(hit.ambiguous||confidence<MIN_LINE_CONFIDENCE){unclear.add(hit.role);continue;}
      if(!found.has(hit.role))found.set(hit.role,new Map());
      const arr=found.get(hit.role);
      const value={...hit,evidence:hit.label+" "+hit.literal,bbox:box(entry.bbox),confidence,geometry:entry.geometry};
      const prior=arr.get(hit.amount);
      if(!prior || (!prior.bbox&&value.bbox) || (value.confidence>prior.confidence && Boolean(prior.bbox)===Boolean(value.bbox)))arr.set(hit.amount,value);
    }
    for(const [role,map] of found)if(map.size>1)unclear.add(role);
    const distinctRoles=["final","order_total","bare_total"];
    const payables=distinctRoles.flatMap(role=>Array.from(found.get(role)?.values()||[]));
    const paid=Array.from(found.get("paid_total")?.values()||[]);
    const numericCompetition=new Set(payables.map(l=>l.amount));
    if((mixedPayable&&payables.length)||distinctRoles.some(k=>unclear.has(k))||numericCompetition.size>1) {
      return {state:"ambiguous",candidates:payables,auto:null};
    }
    // "Total dibayar" can be cash handed to a cashier, so it is not allowed
    // to compete with a clear printed final. Without another printed final it
    // still needs corroboration; tender and change never stand in for a total.
    const total=payables[0] || (paid.length===1&&!unclear.has("paid_total")?paid[0]:null);
    const candidates=[total,...(!unclear.has("subtotal")?Array.from(found.get("subtotal")?.values()||[]):[]),
      ...(!unclear.has("price")?Array.from(found.get("price")?.values()||[]):[])].filter(Boolean);
    if(!candidates.length)return {state:unclear.size?"ambiguous":"no_match",candidates:[],auto:null};
    const arithmetic=total?reconcile(found,unclear,total.amount):null;
    const cash=settlement(found,unclear,total);
    const corroborated=arithmetic?.matched===true||cash?.matched===true;
    const verification=Boolean(total?.bbox)&&total.confidence>=AUTO_LINE_CONFIDENCE&&
      (total.role==="final" || (total.role==="order_total"||total.role==="paid_total")&&corroborated ||
       total.role==="bare_total"&&cash?.matched===true) &&
      (!total.currencyFromHeader||corroborated);
    return {state:"candidates",candidates,arithmetic,settlement:cash,auto:verification?total:null};
  }

  const PRIVATE_HEADING = /\b(?:official|store|seller|merchant|toko|penjual|pembeli|buyer|customer|courier|kurir|account|akun|address|alamat|jalan|jln|blok|dusun|desa|kelurahan|kecamatan|kabupaten|provinsi|kode\s+pos|nomor|no\s+resi|order\s+id|order\s+number|username|pengiriman|delivery|shipping|penerima|recipient|telepon|phone\s+number|invoice|faktur|nota|total|subtotal|tagihan|voucher|cicilan|saldo|nama\s+penerima)\b|[@#€£¥$]|\d{5,}/iu;
  const PRODUCT_RE = [
    /^afnan\s+supremacy\s+(?:collector['’]?s?\s+edition|not\s+only\s+intense|silver|in\s+oud)(?:\s+\d{1,4}\s?ml)?$/iu,
    /^(?:apple\s+)?iphone\s+\d{1,2}(?:\s+(?:pro(?:\s+max)?|plus|mini|air))?(?:\s+\d{2,4}\s?(?:GB|TB))?$/iu,
    /^samsung\s+galaxy\s+[a-z]\d{1,3}(?:\s+(?:ultra|plus|fe))?(?:\s+\d{2,4}\s?(?:GB|TB))?$/iu,
    /^(?:apple\s+)?macbook\s+(?:air|pro)\s+m[1-6](?:\s+(?:pro|max))?$/iu,
  ];

  const EXPLICIT_TITLE=/^(?:nama\s+(?:produk|barang|item)|(?:item|product)\s+name|detail\s+(?:barang|produk)|item\s+pesanan|produk\s+dalam\s+pesanan|pembelian)\s*[:：]\s*/iu;
  const PRODUCT_CATEGORIES=[
    ["phone",/^(?:(?:apple\s+)?iphone|samsung\s+galaxy|ponsel|smartphone)\b/iu],
    ["drinkware",/^(?:tumbler|botol\s+minum|water\s+bottle)\b|\b(?:stanley\s+quencher|quencher\s+.+tumbler)\b/iu],
    ["watch",/^jam(?:\s+tangan)?\s+\p{L}/iu],
    ["fragrance",/^(?:parfum|minyak\s+wangi|wangian|eau\s+de\s+(?:parfum|toilette))\b/iu],
    ["beauty",/^(?:sabun|serum|sampo|shampoo|lipstik)\b/iu],
    ["electronics",/^(?:kamera|monitor|adaptor|adapter|charger|kabel|casing|baterai|pengisi\s+daya|earphone|headphone|(?:apple\s+)?airpods|power\s*bank|laptop|(?:apple\s+)?macbook|\d{1,3}w\s+(?:usb|charger))\b/iu],
    ["clothing",/^(?:sepatu|sandal|kaus|kaos|jaket|tas|dompet|sneakers?|(?:adidas\s+)?(?:adizero|ultraboost|duramo))\b/iu],
    ["home",/^(?:kursi|sapu|botol|panci|talenan|rak|gelas)\b/iu],
    ["grocery",/^(?:beras|tepung|teh|madu|biskuit|kopi|minyak\s+jagung|bubuk)\b/iu],
  ];
  const QTY=/^(?:(?:qty|(?:q|o)uantity|kuantitas|jumlah\s+unit)\s*[:：]?\s*\d{1,2}|\d{1,2}\s+unit|[x×]\s*\d{1,2})$/iu;
  const MANY=/^(?:total\s+)?(?:[2-9]\d?|1\d{1,2})\s+(?:produk|barang|items?)\s*(?:berbeda|dipilih|dipesan)?$/iu;
  function categoryFor(name) {
    return PRODUCT_CATEGORIES.find(([,re])=>re.test(name))?.[0]||null;
  }
  function titleText(words,allowWeak=false) {
    if(!Array.isArray(words)||words.length<2||words.length>18)return null;
    if(words.some(w=>typeof w?.text!=="string"||/[\p{Cc}\p{Cf}\p{Cs}]/u.test(w.text)))return null;
    let tokens=words.map(w=>({text:clean(w.text),confidence:w.confidence,bbox:box(w.bbox)})).filter(w=>w.text);
    const mark=tokens[0]?.bbox, first=tokens[1]?.bbox;
    if(mark && first && /^[@•]$/u.test(tokens[0].text) &&
      first.x0-mark.x1>first.y1-first.y0 && mark.y0>=first.y1)tokens=tokens.slice(1);
    const clipped=/[.…]+$/u.test(clean(tokens.map(w=>w.text).join(" ")));
    const suffix=tokens.findIndex((w,i)=>i>0&&/^(?:rp(?:\.|\d|$)|idr(?:\d|$))/iu.test(w.text)&&parseMoney(tokens.slice(i).map(x=>x.text).join(" ")));
    const hadPrice=suffix>0;
    if(hadPrice)tokens=tokens.slice(0,suffix);
    tokens=tokens.filter(w=>!/^(?:[.…]+|[x×]\d{1,2})$/iu.test(w.text));
    const full=clean(tokens.map(w=>w.text).join(" ")).replace(/[.…]+$/u,"").trim();
    const explicit=full.match(EXPLICIT_TITLE);
    const name=(explicit?full.slice(explicit[0].length):full).trim();
    // The visible edition identifies the product family even if Shopee clips the size.
    if(clipped && !/^afnan\s+supremacy\s+collector['’]s\s+edition$/iu.test(name))return null;
    const safeName=name.replace(/(?<=\d)\.(?=\d)/g,"");
    if(name.length<4||name.length>72||PRIVATE_HEADING.test(name)||
       !/^[\p{L}\p{N}][\p{L}\p{N}\s'’()\-+]{3,71}$/u.test(safeName))return null;
    // Never turn a damaged/fused price into a model or title suffix.
    if(/(?:\b(?:rp|idr)\s*\d|\d{1,3}(?:[. ]\d{3})+$|\b\d{4,}$)/iu.test(name))return null;
    const known=PRODUCT_RE.some(r=>r.test(name));
    const category=categoryFor(name);
    if(!known&&!category)return null;
    if(tokens.some(w=>!finite(w.confidence)||w.confidence>100||w.confidence<(allowWeak?40:45)))return null;
    const weak=tokens.filter(w=>w.confidence<80).length;
    if(weak>(allowWeak?2:1))return null;
    const useful=tokens.filter(w=>w.bbox);
    const subset=useful.length===tokens.length?useful.reduce((a,w)=>a?joinedBox(a,w.bbox):w.bbox,null):null;
    return {name,strong:weak===0,explicit:Boolean(explicit),known,category,hadPrice,
      confidence:Math.min(...tokens.map(w=>w.confidence)),bbox:subset};
  }

  function titleEvidence(data,bounds) {
    if(!finite(bounds?.width)||!finite(bounds?.height)||bounds.width<=0||bounds.height<=0)return null;
    const lines=linesFrom(data).filter(l=>l.bbox&&finite(l.confidence)&&l.confidence<=100);
    if(lines.some(l=>l.confidence>=80&&MANY.test(clean(l.text))))return null;
    const sorted=lines.slice().sort((a,b)=>a.bbox.y0-b.bbox.y0||a.bbox.x0-b.bbox.x0);
    const payment=sorted.filter(l=>{
      const t=heading(l.text);
      return l.confidence>=MIN_LINE_CONFIDENCE&&t&&["subtotal","shipping","order_total","final","bare_total","paid_total"].includes(t.role);
    });
    if(!payment.length)return null;
    const firstSubtotal=payment.find(l=>heading(l.text)?.role==="subtotal");
    const lastPayable=payment[payment.length-1];
    const explicitHeaders=sorted.filter(l=>l.confidence>=85&&EXPLICIT_TITLE.test(clean(l.text))&&clean(l.text).replace(EXPLICIT_TITLE,"")==="");
    const aliasLabels=sorted.filter(l=>l.confidence>=79&&EXPLICIT_TITLE.test(clean(l.text))&&clean(l.text).replace(EXPLICIT_TITLE,"").length>2);
    // A label printed on one line and a value directly below constitute one
    // candidate, not permission to look in another address/payment column.
    const linked=new Map();
    for(const header of explicitHeaders) {
      const candidates=sorted.filter(l=>l!==header&&l.confidence>=85&&follows(header,l));
      if(candidates.length===1&&explicitHeaders.filter(h=>follows(h,candidates[0])).length===1)linked.set(candidates[0],header);
    }
    const qty=sorted.filter(l=>l.confidence>=72&&QTY.test(clean(l.text)));
    const rows=[], possibleBasket=new Set();
    for(const l of sorted) {
      const h=linked.get(l);
      const parsed=titleText(l.words,true);
      if(!parsed||l.confidence<74)continue;
      const b=parsed.bbox||l.bbox;
      const beforeBreakdown=firstSubtotal?b.y1+3<=firstSubtotal.bbox.y0:b.y1+3<=lastPayable.bbox.y0;
      const contextQty=qty.some(q=>{
        const gap=q.bbox.y0-b.y1, height=b.y1-b.y0;
        return gap>=-.3*height && gap<=Math.max(14,1.5*height) &&
          (overlapX(q.bbox,b)>=0 || Math.abs(q.bbox.x0-b.x0)<=bounds.width*.1);
      });
      const explicit=parsed.explicit||Boolean(h);
      const backed=explicit||contextQty||parsed.known&&beforeBreakdown||parsed.hadPrice&&beforeBreakdown;
      const inside=b.x0>=0&&b.y0>=0&&b.x1<=bounds.width&&b.y1<=bounds.height*.82&&b.x1-b.x0>=bounds.width*.08;
      if(!inside)continue;
      // A second readable product-like row near this checkout is a reason to
      // withhold the entire basket title, even when that row would not on its
      // own be strong enough to populate an editable item field.
      if(beforeBreakdown||explicit||contextQty||parsed.hadPrice) {
        possibleBasket.add(parsed.name.toLocaleLowerCase("id-ID"));
      }
      if(!backed)continue;
      rows.push({...parsed,explicit,bbox:b,confidence:Math.min(parsed.confidence,l.confidence,h?.confidence||100),
        canSuggest:l.confidence>=80&&(parsed.strong||parsed.confidence>=45)});
    }
    const everyName=new Set(rows.map(r=>r.name.toLocaleLowerCase("id-ID")));
    // Even if an OCR title is unreadable, two independent item labels are
    // proof that one product name should not represent the whole basket.
    const aliasGroup=new Set(aliasLabels.map(l=>clean(l.text).replace(EXPLICIT_TITLE,"").toLocaleLowerCase("id-ID")));
    if(everyName.size!==1||possibleBasket.size>1||aliasGroup.size>1||qty.length>1)return null;
    return rows.find(r=>r.canSuggest&&r.strong)||rows.find(r=>r.canSuggest)||null;
  }

  function extractItemName(data,bounds,verification) {
    const candidate=titleEvidence(data,bounds);
    if(!candidate)return null;
    if(candidate.strong)return candidate.name;
    for(const line of linesFrom(verification)) {
      if(!finite(line.confidence)||line.confidence<85||line.confidence>100)continue;
      const reread=titleText(line.words);
      if(reread?.strong && reread.name.toLocaleLowerCase("id-ID")===candidate.name.toLocaleLowerCase("id-ID")) {
        return candidate.name;
      }
    }
    return null;
  }

  function parseMyr(value) {
    const match=/^(?:(?:rm|myr)\s*)?(\d{1,3}(?:,\d{3})+|\d{1,8})(?:\.(\d{1,2}))?$/iu.exec(clean(value));
    if(!match)return null;
    const sen=Number(match[1].replaceAll(",",""))*100+Number((match[2]||"").padEnd(2,"0"));
    return isAmount(sen)?sen:null;
  }

  function myrTotals(lines) {
    if(!lines.some(line=>clean(line.text).replace(MYR_MARK,"")!==clean(line.text))||
       lines.some(line=>FOREIGN_PRICE.test(clean(line.text).replace(MYR_MARK,""))))return [];
    const totals=new Map();
    for(const line of lines) {
      const text=clean(line.text);
      if(IDR_MARK.test(text)||PAY_GUARDS.test(text))continue;
      const labeled=LABELS.find(([role,expression])=>FINAL_ROWS.has(role)&&expression.test(text));
      if(!labeled)continue;
      const [,pattern]=labeled;
      const tail=text.replace(pattern,"").replace(/^\s*[:：]\s*/u,"").trim();
      let sen=parseMyr(tail), bbox=line.bbox;
      if(sen===null&&!tail&&line.bbox) {
        const matches=lines.filter(candidate=>candidate.bbox&&rowsOverlap(line.bbox,candidate.bbox)&&parseMyr(candidate.text)!==null);
        if(matches.length===1){sen=parseMyr(matches[0].text);bbox=joinedBox(line.bbox,matches[0].bbox);}
      }
      if(sen!==null)totals.set(sen,{currency:"MYR",amount:sen,kind:"total",bbox});
    }
    if(totals.size)return [...totals.values()].slice(0,4);
    for(const line of lines) {
      const text=clean(line.text);
      if(IDR_MARK.test(text)||PAY_GUARDS.test(text)||NON_PRICE.test(text)||PRIVATE_HEADING.test(text))continue;
      for(const match of text.matchAll(/\b(?:rm|myr)\s*\d[\d,.]*\d|\b(?:rm|myr)\s*\d\b/giu)){
        const sen=parseMyr(match[0]);
        if(sen!==null)totals.set(sen,{currency:"MYR",amount:sen,kind:"price",bbox:line.bbox});
      }
    }
    return [...totals.values()].slice(0,4);
  }

  function reviewImage(data, alternate=null) {
    const lines=Array.isArray(data)?data:linesFrom(data);
    const readable=lines.filter(line=>finite(line.confidence)&&line.confidence>=MIN_LINE_CONFIDENCE);
    const extraLines=Array.isArray(alternate)?alternate:linesFrom(alternate);
    const extra=extraLines.filter(line=>finite(line.confidence)&&line.confidence>=MIN_LINE_CONFIDENCE);
    const currencyLines=[...readable,...extra];
    const myr=myrTotals(currencyLines);
    const hasMyr=currencyLines.some(line=>clean(line.text).replace(MYR_MARK,"")!==clean(line.text));
    const receipt=extractCandidates(readable);
    const foreign=currencyLines.some(line=>FOREIGN_PRICE.test(line.text));
    const rupiah=readable.some(line=>line.confidence>=86&&IDR_MARK.test(line.text));
    let currencyUnknown=false;
    const candidates=new Map();
    const add=entry=>{
      const prior=candidates.get(entry.amount);
      if(!prior || entry.kind==="total" && (prior.kind!=="total" || !prior.bbox && entry.bbox)) {
        candidates.set(entry.amount,entry);
      }
    };
    if(receipt.auto)add(receipt.auto);
    receipt.candidates.forEach(add);
    const names=new Set();
    for(const line of readable) {
      const text=clean(line.text);
      const title=titleText(line.words);
      if(title?.strong&&line.confidence>=80)names.add(title.name);
      if(FOREIGN_PRICE.test(text)||PAY_GUARDS.test(text))continue;
      const labeled=LABELS.find(([,expression])=>expression.test(text));
      if(labeled&&FINAL_ROWS.has(labeled[0])) {
        if(foreign)continue;
        const [,pattern]=labeled;
        const printed=text.replace(pattern,"").replace(/^\s*[:：]\s*/u,"").trim();
        const missingSeparator=/^(?:rp\.?|idr)\s*(\d{4,7}(?:\.\d{3})+)(?:,00)?$/iu.exec(printed);
        // A lost grouping dot can be suggested for review after an explicit currency marker.
        const amount=parseAmount(printed)??(missingSeparator?parseAmount(missingSeparator[1].replaceAll(".","")):null);
        if(amount===null){
          if(!rupiah&&parseMyr(printed)!==null)currencyUnknown=true;
          continue;
        }
        if(rupiah)add({kind:"total",amount,bbox:line.bbox});
        else currencyUnknown=true;
        continue;
      }
      if((labeled&&labeled[0]!=="price")||NON_PRICE.test(text)||PRIVATE_HEADING.test(text))continue;
      for(const match of text.matchAll(IDR_LITERAL)) {
        const compact=/^(?:rp\.?|idr)\s*(\d{1,4}(?:[.,]\d{1,2})?)\s*(ribu|rb|k|juta|jt)$/iu.exec(match[0]);
        if(compact) {
          const multiplier=/^(?:juta|jt)$/iu.test(compact[2])?1000000:1000;
          const amount=Math.round(Number(compact[1].replace(",","."))*multiplier);
          if(isAmount(amount))add({kind:"price",amount,bbox:line.bbox});
          continue;
        }
        const price=parseMoney(match[0]);
        if(price&&!price.sign)add({kind:"price",amount:price.amount,bbox:line.bbox});
      }
    }
    if(rupiah&&!foreign) {
      const labeledTotals=readable.filter(line=>{
        const label=heading(line.text);
        return line.bbox&&label?.remaining===""&&FINAL_ROWS.has(label.role);
      });
      const printedAmounts=readable.filter(line=>line.bbox&&parseAmount(line.text)!==null);
      for(const label of labeledTotals) {
        const fits=printedAmounts.filter(line=>rowsOverlap(label.bbox,line.bbox));
        if(fits.length!==1 || labeledTotals.filter(line=>rowsOverlap(line.bbox,fits[0].bbox)).length!==1)continue;
        add({kind:"total",amount:parseAmount(fits[0].text),bbox:joinedBox(label.bbox,fits[0].bbox)});
      }
    }
    const countLabel=/^(?:(?:number\s+of|total)\s+(?:items?|produk|barang)|jumlah\s+(?:produk|barang))\s*[:：]?\s*(?:[2-9]|[1-9]\d{1,2})\s*$/iu;
    const multiple=names.size>1||readable.some(line=>MANY.test(clean(line.text))||countLabel.test(clean(line.text)));
    const conflict=receipt.state==="ambiguous" || data?.price_reason==="ambiguous_total";
    let auto=multiple||myr.length||conflict?null:receipt.auto;
    const draftTotal=data?.draft?.price;
    if(isAmount(draftTotal) && !foreign && !conflict) {
      if(auto?.amount!==draftTotal)auto=null;
      add({kind:"total",amount:draftTotal});
    }
    const choices=[...myr,...candidates.values()];
    const totals=choices.filter(entry=>entry.kind==="total");
    const options=(totals.length?totals:choices).slice(0,8);
    return {auto,options,multiple,foreign,hasMyr,currencyUnknown,conflict,
      item:!multiple&&names.size===1?[...names][0]:null};
  }

  function serverReview(report) {
    const outcome = reviewImage(report);
    return {outcome, item:outcome.multiple ? null : report.draft?.item || outcome.item};
  }

  const COPY = {
    id:{title:"Pemindai Struk Antive", formats:"Struk, invoice, checkout, atau promo", lede:"Pratinjau foto sebelum mengirimkannya ke Antive Engine.",
      engine:"Antive Engine",pick:"Pilih gambar", previewTitle:"Pratinjau foto nota", previewLoading:"Membuka gambar…", previewFail:"Gambar belum bisa dibuka.", filehint:"PNG, JPG, atau WebP · Maks. 12 MB",
      consent:"Jika kamu setuju, Antive akan mengirim foto ini ke server untuk membaca nama barang dan nominalnya.",
      approve:"Setuju dan unggah foto",
      close:"Tutup pemindai", closeImage:"Tutup gambar", work:"Gambar sedang diproses",
      file:"Gunakan file PNG, JPG, atau WebP yang valid, maksimal 12 MB.",
      big:"Gambar terlalu besar. Coba potong ke ringkasan pembayaran.",
      fail:"Gambar belum bisa dibaca. Tutup pemindai untuk mengisi harga secara manual.",
      conflict:"Ada nominal total yang bertentangan. Tutup pemindai dan masukkan total yang benar secara manual.",
      empty:"Harga belum terbaca. Coba potong gambar ke bagian barang dan harga, atau isi manual.",
      foreign:"Gambar memuat mata uang lain. Masukkan harga dalam rupiah secara manual.",
      unknownCurrency:"Nominal terbaca tanpa mata uang yang pasti. Masukkan harga rupiah secara manual.",
      myrFound:"Nominal ringgit terbaca. Pilih total untuk melihat estimasi rupiahnya.",
      estimateMyr:"Lihat estimasi rupiah",
      found:"Pilih nominal rupiah yang sesuai, lalu periksa nama dan harga di draf.",
      multiple:"Beberapa barang terbaca. Pilih total keranjang atau gunakan harga yang sesuai lalu isi nama barang.",
      useAmount:"Pakai nominal", useBasket:"Pakai total keranjang", basket:"Keranjang belanja",
      snapshot:"Bagian gambar yang dibaca",
      total:"Total pembayaran", subtotal:"Subtotal barang", price:"Harga tertera",
    },
    en:{title:"Antive Receipt Reader", formats:"Receipts, invoices, checkout, or promotions", lede:"Preview your photo before sending it to Antive Engine.",
      engine:"Antive Engine",pick:"Choose image", previewTitle:"Receipt photo preview", previewLoading:"Opening image…", previewFail:"The image couldn’t be opened.", filehint:"PNG, JPG, or WebP · Up to 12 MB",
      consent:"If you agree, Antive will send this photo to its server to read the item name and amount.",
      approve:"Agree and upload photo",
      close:"Close scanner", closeImage:"Close image", work:"Processing image",
      file:"Choose a valid PNG, JPG, or WebP up to 12 MB.",
      big:"The image is too large. Try cropping to the checkout summary.",
      fail:"The image couldn’t be read. Close the scanner to enter the price manually.",
      conflict:"There are conflicting totals. Close the scanner and enter the right total manually.",
      empty:"The price couldn’t be read. Try cropping to the item and price, or enter it manually.",
      foreign:"This image shows a different currency. Enter the price in rupiah manually.",
      unknownCurrency:"The amount is visible, but the currency is unclear. Enter the amount in rupiah manually.",
      myrFound:"Antive read a ringgit amount. Choose a total to see the rupiah estimate.",
      estimateMyr:"View rupiah estimate",
      found:"Select the amount in rupiah, then review the item and price in your draft.",
      multiple:"Several items were found. Use the basket total, or select a price and enter the item name.",
      useAmount:"Use amount", useBasket:"Use basket total", basket:"Shopping basket",
      snapshot:"Area read from the image",
      total:"Payment total", subtotal:"Items subtotal", price:"Listed price",
    },
  };

  const samples = [1, 2];

  const source = typeof document === "undefined" ? null : document.currentScript?.src;
  const assets = source ? new URL("ocr/", source) : null;
  const money = n => "Rp" + Number(n).toLocaleString("id-ID");

  async function uploadImage(canvas, signal) {
    let blob = await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",.9));
    if (blob?.size > MAX_UPLOAD_BYTES) blob = await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",.72));
    if (!blob || blob.size > MAX_UPLOAD_BYTES) throw new Error("pixels");
    const response = await fetch("/api/ocr/parse", {
      method:"POST", body:blob, headers:{"X-Antive-OCR-Consent":"1"},
      credentials:"same-origin", mode:"same-origin", redirect:"error", cache:"no-store", signal,
    });
    if (!response.ok) throw new Error(response.status === 413 ? "pixels" : "engine");
    return response.json();
  }

  async function validRaster(file) {
    if (!file || !file.size || file.size > MAX_BYTES) return false;
    if (!["image/png", "image/jpeg", "image/webp", ""].includes(file.type)) return false;
    const signature = new Uint8Array(await file.slice(0, 12).arrayBuffer());
    const at = (...bytes) => bytes.every((v,i) => signature[i] === v);
    return at(137,80,78,71,13,10,26,10) || at(255,216,255) ||
      (at(82,73,70,70) && signature[8]===87 && signature[9]===69 && signature[10]===66 && signature[11]===80);
  }

  async function screenshotCanvas(file) {
    let image;
    let url;
    try {
      if (typeof root.createImageBitmap === "function") {
        image = await root.createImageBitmap(file);
      } else {
        url = URL.createObjectURL(file);
        image = new Image();
        image.src = url;
        await image.decode();
      }
      if (!image.width || !image.height || image.width*image.height > MAX_PIXELS) throw new Error("pixels");
      const scale = Math.min(1, MAX_SIDE/Math.max(image.width,image.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.max(1, Math.round(image.width*scale));
      canvas.height = Math.max(1, Math.round(image.height*scale));
      const ctx = canvas.getContext("2d", {alpha:false});
      if (!ctx) throw new Error("canvas");
      ctx.fillStyle = "white";
      ctx.fillRect(0,0,canvas.width,canvas.height);
      ctx.drawImage(image,0,0,canvas.width,canvas.height);
      return canvas;
    } finally {
      if (image?.close) image.close();
      if (url) URL.revokeObjectURL(url);
    }
  }

  function trimSearchFrame(canvas) {
    const probe=document.createElement("canvas");
    probe.width=40;
    probe.height=120;
    const context=probe.getContext("2d",{willReadFrequently:true});
    if(!context)return canvas;
    context.drawImage(canvas,0,0,probe.width,probe.height);
    const pixels=context.getImageData(0,0,probe.width,probe.height).data;
    const light=(x,y)=>{
      const i=(y*probe.width+x)*4;
      return Math.min(pixels[i],pixels[i+1],pixels[i+2])>=180;
    };
    const lightRow=y=>Array.from({length:24},(_,i)=>Number(light(i+8,y))).reduce((a,b)=>a+b,0)>=17;
    if(lightRow(2)||lightRow(116))return canvas;
    let start=-1,last=-1,top=0,bottom=0;
    for(let y=0;y<probe.height;y++) {
      if(lightRow(y)) {
        if(start<0||y-last>6)start=y;
        last=y;
        if(bottom-top<y-start){top=start;bottom=y;}
      }
    }
    if(top<4||bottom>111||bottom-top<48)return canvas;
    const paperColumn=x=>{
      let count=0;
      for(let y=top+3;y<bottom-3;y++)count+=Number(light(x,y));
      return count>(bottom-top-6)*.62;
    };
    let left=0,right=probe.width-1;
    while(left<10&&!paperColumn(left))left++;
    while(right>probe.width-11&&!paperColumn(right))right--;
    const x=Math.floor(Math.max(0,left-1)*canvas.width/probe.width);
    const y=Math.floor(Math.max(0,top-2)*canvas.height/probe.height);
    const width=Math.ceil(Math.min(probe.width,right+2)*canvas.width/probe.width)-x;
    const height=Math.ceil(Math.min(probe.height,bottom+3)*canvas.height/probe.height)-y;
    const crop=document.createElement("canvas");
    crop.width=width;
    crop.height=height;
    const target=crop.getContext("2d",{alpha:false});
    if(!target)return canvas;
    target.drawImage(canvas,x,y,width,height,0,0,width,height);
    canvas.width=canvas.height=0;
    return crop;
  }

  function render(dock) {
    if(dock.dataset.ocrMounted) return;
    dock.dataset.ocrMounted="yes";
    dock.classList.add("antive-ocr");
    const lang=(root.AntivePrefs?.lang || document.documentElement.lang)==="en"?"en":"id";
    const c=COPY[lang];
    const ringgit=new Intl.NumberFormat(lang==="en"?"en-MY":"id-ID",{style:"currency",currency:"MYR"});
    let active=null, serial=0, attempts=0, image=null, closeTimer=null, queued=null, previewJob=null;
    const make=(tag,text,props={})=>{
      const e=document.createElement(tag);
      e.textContent=text;
      Object.assign(e,props);
      return e;
    };
    function loadingOverlay(label) {
      const veil=make("div","",{className:"ocr-loading",hidden:true});
      const strokes=make("span","",{className:"result-loading-ledger"});
      strokes.append(make("span",""),make("span",""),make("span",""));
      veil.setAttribute("aria-hidden","true");
      veil.append(strokes,make("span",label));
      return veil;
    }
    function setLoading(veil,announcement,visible) {
      veil.hidden=!visible;
      announcement.classList.toggle("sr-only",visible);
    }
    const trigger=make("button","",{type:"button",className:"ocr-action ocr-trigger"});
    const scannerIcon=make("span","image",{className:"icon ocr-trigger-icon"});
    scannerIcon.setAttribute("aria-hidden","true");
    const triggerText=make("span","",{className:"ocr-trigger-text"});
    triggerText.append(make("strong",c.title),make("small",c.formats));
    trigger.append(scannerIcon,triggerText);
    trigger.setAttribute("aria-label",c.title);
    trigger.setAttribute("aria-haspopup","dialog");
    const panel=make("dialog","",{className:"ocr-dialog"});
    const name=(dock.id||"receipt-ocr")+"-title";
    const desc=(dock.id||"receipt-ocr")+"-help";
    panel.setAttribute("aria-labelledby",name);
    panel.setAttribute("aria-describedby",desc);
    const card=make("div","",{className:"ocr-glass"});
    const top=make("div","",{className:"ocr-titlebar"});
    const title=make("h3",c.title,{id:name});
    const x=make("button","×",{type:"button",className:"ocr-close"});
    x.setAttribute("aria-label",c.close);
    top.append(title,x);
    const subtitle=make("p",c.lede,{id:desc,className:"ocr-lede"});
    const input=make("input","",{type:"file",className:"ocr-file",accept:"image/png,image/jpeg,image/webp"});
    const pick=make("button",c.pick,{type:"button",className:"ocr-action"});
    const sampleList=make("div","",{className:"ocr-samples"});
    const preview=make("dialog","",{className:"ocr-dialog ocr-sample-dialog",id:(dock.id||"receipt-ocr")+"-sample-preview"});
    const previewCard=make("div","",{className:"ocr-sample-card"});
    const previewClose=make("button","×",{type:"button",className:"ocr-close"});
    previewClose.setAttribute("aria-label",c.closeImage);
    const previewStatus=make("p","",{className:"ocr-status"});
    previewStatus.setAttribute("role","status");
    previewStatus.setAttribute("aria-atomic","true");
    const previewLoading=loadingOverlay(c.previewLoading);
    const consent=make("p",c.consent,{className:"ocr-lede",hidden:true});
    const approve=make("button",c.approve,{type:"button",className:"ocr-action",hidden:true});
    previewCard.append(previewClose,previewStatus,consent,approve,previewLoading);
    preview.append(previewCard);
    const demoButtons=samples.map(number=>{
      const row=make("div","",{className:"ocr-sample-row"});
      const label=(lang==="en"?"Sample ":"Sampel ")+number;
      const use=make("button",label,{type:"button",className:"ocr-demo"});
      use.setAttribute("aria-haspopup","dialog");
      use.onclick=()=>void openPreview(label,use,signal=>loadDemo(number,signal));
      row.append(use);
      sampleList.append(row);
      return use;
    });
    const hint=make("p",c.filehint,{className:"ocr-meta"});
    const attribution=make("p",c.engine,{className:"ocr-engine"});
    const status=make("p","",{className:"ocr-status"});
    status.setAttribute("role","status");
    status.setAttribute("aria-atomic","true");
    const scanLoading=loadingOverlay(c.work);
    const section=make("div","",{className:"ocr-results",hidden:true});
    const choices=make("ul","",{className:"ocr-options"});
    const view=make("details","",{className:"ocr-preview",hidden:true});
    const summary=make("summary",c.snapshot);
    const markup=make("div","",{className:"ocr-highlight",ariaHidden:"true"});
    view.append(summary,markup);
    section.append(choices,view);
    const controls=make("div","",{className:"ocr-controls"});
    controls.append(pick,input);
    card.append(top,subtitle,controls,sampleList,hint,status,section,attribution,scanLoading);
    panel.append(card);
    dock.append(trigger,panel,preview);
    const announce=msg=>{status.textContent=msg||"";};
    function clearPreview() {
      const job=previewJob;
      previewJob=null;
      job?.controller.abort();
      const canvas=previewCard.querySelector("canvas");
      if(canvas){canvas.width=0;canvas.height=0;canvas.remove();}
      previewStatus.textContent="";
      setLoading(previewLoading,previewStatus,false);
      consent.hidden=true;
      approve.hidden=true;
      return job;
    }
    async function loadDemo(number,signal) {
      if(!assets || assets.origin!==root.location.origin)throw new Error("origin");
      const options={credentials:"same-origin",mode:"same-origin",redirect:"error",signal};
      const local=await fetch("/api/ocr/samples/"+number,options);
      const response=local.ok?local:await fetch(new URL("demo/sampel-"+number+".jpg",assets),options);
      if(!response.ok)throw new Error("demo");
      const blob=await response.blob();
      if(!await validRaster(blob))throw new Error("file");
      return blob;
    }
    async function openPreview(label,opener,load) {
      if(!panel.open || closeTimer!==null || active || preview.open)return;
      const job={controller:new AbortController(),opener};
      previewJob=job;
      preview.setAttribute("aria-label",label);
      setLoading(previewLoading,previewStatus,true);
      preview.showModal();
      previewClose.focus();
      previewStatus.textContent=c.previewLoading;
      let canvas=null;
      try {
        const blob=await load(job.controller.signal);
        if(!await validRaster(blob))throw new Error("file");
        if(!preview.open || previewJob!==job)return;
        canvas=await screenshotCanvas(blob);
        if(!preview.open || previewJob!==job)return;
        canvas.setAttribute("role","img");
        canvas.setAttribute("aria-label",label);
        previewStatus.textContent="";
        previewCard.insertBefore(canvas,consent);
        job.blob=blob;
        consent.hidden=false;
        approve.hidden=false;
      } catch {
        if(preview.open && previewJob===job)previewStatus.textContent=c.previewFail;
      } finally {
        if(previewJob===job)setLoading(previewLoading,previewStatus,false);
        if(canvas && !canvas.isConnected){canvas.width=0;canvas.height=0;}
      }
    }
    approve.onclick=()=>{
      const blob=previewJob?.blob;
      if(!blob||!preview.open)return;
      preview.close();
      void scan(blob);
    };
    previewClose.onclick=()=>preview.close();
    preview.addEventListener("click",event=>{if(event.target===preview)preview.close();});
    preview.addEventListener("close",()=>{
      if(!preview.open)clearPreview()?.opener.focus({preventScroll:true});
    });
    function stopWork() {
      serial++;
      active?.controller.abort();
      active=null;
      if(!scanLoading.hidden){
        announce("");
        setLoading(scanLoading,status,false);
      }
    }
    function clearView() {
      input.value="";
      if(image){image.width=0;image.height=0;image=null;}
      markup.replaceChildren();
      section.hidden=true;
      view.hidden=true;
      view.open=false;
      choices.replaceChildren();
      pick.disabled=false;
      demoButtons.forEach(button=>{button.disabled=false;});
      announce("");
    }
    function emit(p) {
      dock.dispatchEvent(new CustomEvent("antive:receipt-draft",{bubbles:true,detail:p}));
    }
    function closeScan(payload=null) {
      if(closeTimer!==null) {
        if(!payload) queued=null; // Escape/X may still veto a queued fill.
        return;
      }
      if(!panel.open) return;
      queued=payload;
      stopWork();
      panel.classList.add("ocr-exiting");
      const reduced=root.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
      closeTimer=setTimeout(()=>{
        closeTimer=null;
        const accepted=queued;
        queued=null;
        panel.close();
        panel.classList.remove("ocr-exiting");
        clearView();
        // Restore the previous focus before the receipt event advances Cek.
        // Cek owns its confirmation-page focus after the numeric-only event.
        if(trigger.offsetParent!==null) trigger.focus();
        if(accepted) emit(accepted);
      },reduced?0:170);
    }
    trigger.onclick=()=>{
      if(panel.open || closeTimer!==null) return;
      clearView();
      if(typeof panel.showModal!=="function"){
        // The primary price input remains available if <dialog> is unsupported.
        trigger.title=c.fail;
        return;
      }
      panel.showModal();
      x.focus();
    };
    x.onclick=()=>closeScan();
    panel.addEventListener("cancel",event=>{event.preventDefault();closeScan();});
    panel.addEventListener("click",event=>{if(event.target===panel)closeScan();});
    pick.onclick=()=>input.click();

    function show(outcome,canvas,job,item=null) {
      const options=outcome.auto
        ? outcome.options.filter(entry=>entry.kind==="total"&&entry.amount===outcome.auto.amount)
        : outcome.options;
      if(!options.length) {
        announce(outcome.conflict?c.conflict:outcome.foreign?c.foreign:outcome.currencyUnknown?c.unknownCurrency:c.empty);
        return;
      }
      announce(options.some(entry=>entry.currency==="MYR")?c.myrFound:outcome.multiple?c.multiple:c.found);
      section.hidden=false;
      for(const entry of options) {
        const row=make("li","",{className:"ocr-choice"});
        const basket=outcome.multiple&&entry.kind==="total";
        const isMyr=entry.currency==="MYR";
        const amountLabel=isMyr?ringgit.format(entry.amount/100):money(entry.amount);
        const use=make("button",isMyr?c.estimateMyr:basket?c.useBasket:c.useAmount,{type:"button",className:"ocr-demo"});
        use.setAttribute("aria-label",use.textContent+" "+amountLabel);
        use.onclick=()=>{
          const title=basket?c.basket:item;
          const amount=isMyr?{myr_sen:entry.amount}:{amount_idr:entry.amount};
          closeScan({...amount,kind:entry.kind,user_confirmed:true,
            source:"receipt_ocr",attempt:job.attempt,...(title?{item:title}:{})});
        };
        row.append(make("strong",c[entry.kind]),make("span",amountLabel),use);
        choices.append(row);
      }
      // With one choice, keep the printed row beside the confirmation button.
      const evidence=options.find(entry=>entry.bbox);
      if(evidence?.bbox) {
        const b=evidence.bbox;
        const padding=Math.max(b.y1-b.y0,canvas.width*.065);
        const top=options.length===1?Math.max(0,Math.floor(b.y0-padding)):0;
        const bottom=options.length===1?Math.min(canvas.height,Math.ceil(b.y1+padding)):canvas.height;
        image=make("canvas","",{width:canvas.width,height:bottom-top});
        image.getContext("2d").drawImage(canvas,0,top,image.width,image.height,0,0,image.width,image.height);
        const pc=(v,max)=>Math.min(100,Math.max(0,100*v/max));
        const highlight=make("div","",{className:"ocr-box"});
        Object.assign(highlight.style,{
          left:pc(b.x0,image.width)+"%",top:pc(b.y0-top,image.height)+"%",
          width:Math.max(0,pc(b.x1,image.width)-pc(b.x0,image.width))+"%",
          height:Math.max(0,pc(b.y1-top,image.height)-pc(b.y0-top,image.height))+"%",
        });
        markup.append(image,highlight);
        view.hidden=false;
        view.open=options.length===1;
      }
      choices.querySelector("button").focus();
    }

    async function scan(imageFile) {
      if(!panel.open || closeTimer!==null) return;
      stopWork();
      clearView();
      const job={serial,attempt:++attempts,controller:new AbortController()};
      active=job;
      const current=()=>panel.open && active===job && serial===job.serial;
      let canvas,watchdog;
      pick.disabled=true;
      demoButtons.forEach(button=>{button.disabled=true;});
      setLoading(scanLoading,status,true);
      announce(c.work);
      dock.dispatchEvent(new CustomEvent("antive:receipt-start",{bubbles:true,
        detail:{source:"receipt_ocr",attempt:job.attempt}}));
      try {
        const work=async()=>{
          if(!await validRaster(imageFile)) throw new Error("file");
          if(!current())return null;
          canvas=trimSearchFrame(await screenshotCanvas(imageFile));
          if(!current()) return null;
          const report=await uploadImage(canvas,job.controller.signal);
          return current()?serverReview(report):null;
        };
        const timeLimit=new Promise((_,reject)=>{watchdog=setTimeout(()=>reject(new Error("timeout")),60000);});
        const outcome=await Promise.race([work(),timeLimit]);
        if(current()&&outcome)show(outcome.outcome,canvas,job,outcome.item);
      } catch(error) {
        if(current())announce(error?.message==="file"?c.file:error?.message==="pixels"?c.big:c.fail);
      } finally {
        if(watchdog)clearTimeout(watchdog);
        if(canvas){canvas.width=0;canvas.height=0;}
        if(current()){
          job.controller.abort();
          active=null;
          pick.disabled=false;
          demoButtons.forEach(button=>{button.disabled=false;});
          setLoading(scanLoading,status,false);
        }
      }
    }

    input.onchange=()=>{
      const imageFile=input.files?.[0];
      input.value="";
      if(imageFile) void openPreview(c.previewTitle,pick,()=>imageFile);
    };
    root.addEventListener("pagehide",()=>{
      queued=null;
      if(closeTimer!==null){clearTimeout(closeTimer);closeTimer=null;}
      stopWork();
      if(preview.open)preview.close();
      clearPreview();
      if(panel.open)panel.close();
      panel.classList.remove("ocr-exiting");
      clearView();
    });
  }

  if (typeof module === "object" && module.exports) module.exports={parseAmount,extractCandidates,reviewImage,classifyText,extractItemName,titleEvidence,categoryFor,screenshotCanvas,trimSearchFrame};
  if (typeof document !== "undefined") {
    const activate = () => document.querySelectorAll("[data-antive-ocr]").forEach(render);
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded",activate,{once:true});
    else activate();
  }
})(globalThis);
