(function (root) {
  "use strict";

  const LIMIT = 1000000000;
  const MAX_BYTES = 12 * 1024 * 1024;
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
    ["shipping", /^(?:(?:sub[ -]?total|total)\s+pengiriman|(?:total\s+)?(?:biaya\s+pengiriman|ongkos\s+kirim|ongkir|shipping(?:\s+fee)?))\b/i],
    ["service", /^(?:total\s+)?(?:biaya\s+(?:layanan|admin)|service\s+fee)\b/i],
    ["handling", /^(?:total\s+)?(?:biaya\s+penanganan|handling(?:\s+fee)?)\b/i],
    ["packing", /^(?:total\s+)?(?:biaya\s+(?:kemasan|packing)|packaging(?:\s+fee)?)\b/i],
    ["tax", /^(?:total\s+)?(?:pajak|ppn|tax)\b/i],
    ["subtotal", /^(?:sub[ -]?total(?:\s+(?:produk|barang|pesanan|belanja))?|items?\s+subtotal|total\s+harga\s+(?:barang|produk))\b/i],
    ["final", /^(?:grand\s+total|amount\s+due|jumlah\s+(?:pembayaran|tagihan)|total\s+(?:pembayaran|bayar(?:nya)?|tagihan|yang\s+harus\s+dibayar)|yang\s+harus\s+dibayar)\b/i],
    ["order_total", /^(?:order\s+total|checkout\s+total|total\s+(?:pesanan|belanja|harga))\b/i],
    ["bare_total", /^total\b/i],
    ["price", /^(?:harga(?:\s+(?:barang|produk|satuan|jual))?|unit\s+price|price)\b/i],
  ];
  const FOREIGN_PRICE = /\b(?:USD|SGD|AUD|CAD|EUR|MYR|JPY|KRW|GBP|CNY|CNH|RMB|HKD|THB|TWD|PHP|VND|INR|NZD|CHF|SAR|AED|KWD|MOP|BND|MMK|LAK|MXN|BRL|RUB|ZAR|dolar|dollar|yuan|baht)\b|[€£¥$₱₩₹₽]/iu;
  const PAY_GUARDS = /\b(?:shopee\s*pay|spaylater|pay\s*later|saldo|cicilan|angsuran|installments?|per\s+bulan|uang\s+muka|deposit|minimum\s+payment|payment\s+method|metode\s+pembayaran|sudah\s+dibayar|terbayar|kembalian|refund|sisa\s+tagihan)\b/iu;
  const ADD_ROWS = new Set(["protection","shipping","service","handling","packing","tax"]);
  const SUB_ROWS = new Set(["discount_shipping","discount_promo","discount_all","voucher","coins"]);
  const FINAL_ROWS = new Set(["final","order_total","bare_total"]);

  const isAmount = v => Number.isSafeInteger(v) && v > 0 && v <= LIMIT;
  const clean = s => String(s || "").normalize("NFKC").replace(/\s+/gu, " ").trim();
  const finite = (v) => typeof v === "number" && Number.isFinite(v);
  const box = v => v && [v.x0, v.x1, v.y0, v.y1].every(finite) && v.x1 > v.x0 && v.y1 > v.y0
    ? {x0:v.x0, y0:v.y0, x1:v.x1, y1:v.y1} : null;

  function parseAmount(s, allowZero=false) {
    const v = clean(s).replace(/^(?:rp\.?|idr)\s*/i, "");
    if (!/^(?:\d{1,3}(?:[. ]\d{3})+|\d{1,10})(?:,00)?$/.test(v)) return null;
    const amount = Number(v.replace(/,00$/, "").replace(/[. ]/g, ""));
    return isAmount(amount) || (allowZero && amount===0) ? amount : null;
  }

  function parseMoney(s, allowZero=false) {
    const raw = clean(s).replace(/^[|:：]\s*/,"");
    const m = /^([+\-−])?\s*(rp\.?|idr)\s*([+\-−])?\s*((?:\d{1,3}(?:[. ]\d{3})+|\d{1,10})(?:,00)?)\s*$/i.exec(raw);
    if (!m || (m[1] && m[3])) return null;
    const amount = parseAmount(m[4],allowZero);
    if (amount===null) return null;
    const sign = m[1] || m[3] || null;
    return {amount, sign, literal:(sign||"")+m[2]+m[4]};
  }

  function heading(text) {
    const s = clean(text).replace(/^[•●|]\s*/u,"");
    if (!s || s.length>132 || FOREIGN_PRICE.test(s)) return null;
    const h = LABELS.find(([,regex]) => regex.test(s));
    if (!h) return null;
    const [role,regex] = h;
    const label = s.match(regex)[0];
    let remaining=s.slice(label.length).trim();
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
    if (remaining && !/^[|:：+\-−]*(?:\s*)(?:rp\.?(?:\s*[-+−]?\s*\d|$)|idr(?:\s*[-+−]?\s*\d|$))/i.test(remaining)) return null;
    return {role,label,remaining};
  }

  function classifyText(line) {
    const h = heading(line);
    if (!h || !h.remaining) return null;
    const adjustment = ADD_ROWS.has(h.role) || SUB_ROWS.has(h.role);
    const value = parseMoney(h.remaining,adjustment);
    const kind = FINAL_ROWS.has(h.role) ? "total" : h.role;
    if (!value) return {ambiguous:true,kind,role:h.role};
    const {amount, sign, literal} = value;
    if (!adjustment && sign && sign!=="+") return {ambiguous:true,kind,role:h.role};
    if (amount && ((ADD_ROWS.has(h.role) && (sign==="-" || sign==="−")) || (SUB_ROWS.has(h.role) && sign==="+"))) {
      return {ambiguous:true,kind,role:h.role};
    }
    return {kind, role:h.role, label:h.label, amount, literal};
  }

  function linesFrom(data) {
    const blocks = Array.isArray(data?.blocks) ? data.blocks : [];
    const lines = blocks.flatMap(b => (b.paragraphs || []).flatMap(p => (p.lines || []).map(l => ({
      text:l.text, confidence:l.confidence, bbox:box(l.bbox), words:Array.isArray(l.words)?l.words.slice(0,18):null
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

  function extractCandidates(data) {
    const all = Array.isArray(data) ? data.slice(0,110) : linesFrom(data);
    const usable = all.filter(l=>l && finite(l.confidence) && l.confidence>=MIN_LINE_CONFIDENCE && l.confidence<=100);
    const entries = [...usable];
    const amounts = usable.filter(l=>parseMoney(l.text,true) && box(l.bbox));
    const labels = usable.filter(l=>heading(l.text)?.remaining === "" && box(l.bbox));
    const sameRow = (a,b) => {
      const ah=a.y1-a.y0;
      const bh=b.y1-b.y0;
      const overlap=Math.min(a.y1,b.y1)-Math.max(a.y0,b.y0);
      return b.x0>=a.x1 && overlap>=.65*Math.min(ah,bh) && Math.abs((a.y0+a.y1-b.y0-b.y1)/2)<=.45*Math.max(ah,bh);
    };
    for(const l of labels) {
      const neighbours=amounts.filter(a=>sameRow(l.bbox,a.bbox));
      if(neighbours.length!==1 || labels.filter(t=>sameRow(t.bbox,neighbours[0].bbox)).length!==1) continue;
      const a=neighbours[0];
      entries.push({text:clean(l.text)+" "+clean(a.text),confidence:Math.min(l.confidence,a.confidence),
        bbox:{x0:l.bbox.x0,y0:Math.min(l.bbox.y0,a.bbox.y0),x1:a.bbox.x1,y1:Math.max(l.bbox.y1,a.bbox.y1)}});
    }
    const found=new Map();
    const unclear=new Set();
    for(const entry of entries) {
      const hit=classifyText(entry.text);
      if(!hit) continue;
      if(hit.ambiguous){unclear.add(hit.role);continue;}
      if(!found.has(hit.role)) found.set(hit.role,new Map());
      const arr=found.get(hit.role);
      const value={...hit,evidence:hit.label+" "+hit.literal,bbox:box(entry.bbox),confidence:entry.confidence};
      const prior=arr.get(hit.amount);
      if(!prior || (!prior.bbox && value.bbox) || (value.confidence>prior.confidence && Boolean(prior.bbox)===Boolean(value.bbox))) arr.set(hit.amount,value);
    }
    for(const [role,e] of found) if(e.size>1) unclear.add(role);
    // Only real total headings compete here. A protection subtotal, shipping
    // discount, coins or installment/balance is never a payable total.
    const strong=Array.from(found.get("final")?.values()||[]);
    const order=Array.from(found.get("order_total")?.values()||[]);
    const bare=Array.from(found.get("bare_total")?.values()||[]);
    const numericCompetition=new Set([...strong,...order,...bare].map(l=>l.amount));
    if ([...FINAL_ROWS].some(k=>unclear.has(k)) || numericCompetition.size>1) return {state:"ambiguous",candidates:[],auto:null};
    const total=strong[0] || order[0] || bare[0] || null;
    const candidates=[total,...(!unclear.has("subtotal")?Array.from(found.get("subtotal")?.values()||[]):[]),
      ...(!unclear.has("price")?Array.from(found.get("price")?.values()||[]):[])].filter(Boolean);
    if(!candidates.length) return {state:unclear.size?"ambiguous":"no_match",candidates:[],auto:null};
    const arithmetic=total ? reconcile(found,unclear,total.amount) : null;
    const verified = Boolean(total?.bbox) && total.confidence>=AUTO_LINE_CONFIDENCE &&
      (total.role==="final" || (total.role==="order_total" && arithmetic?.matched===true));
    return {state:"candidates",candidates,arithmetic,auto:verified?total:null};
  }

  const PRIVATE_HEADING = /\b(?:official|store|seller|merchant|toko|penjual|pembeli|buyer|customer|courier|kurir|account|akun|address|alamat|jalan|jln|blok|dusun|desa|kelurahan|kecamatan|kabupaten|provinsi|kode\s+pos|nomor|no\s+resi|order\s+id|order\s+number|username|pengiriman|delivery|shipping|penerima|recipient|telepon|phone\s+number|invoice|faktur|nota|total|subtotal|tagihan|voucher|cicilan|saldo|nama\s+penerima)\b|[@#€£¥$]|\d{5,}/iu;
  const PRODUCT_RE = [
    /^(?:apple\s+)?iphone\s+\d{1,2}(?:\s+(?:pro(?:\s+max)?|plus|mini|air))?(?:\s+\d{2,4}\s?(?:GB|TB))?$/iu,
    /^samsung\s+galaxy\s+[a-z]\d{1,3}(?:\s+(?:ultra|plus|fe))?(?:\s+\d{2,4}\s?(?:GB|TB))?$/iu,
    /^(?:apple\s+)?macbook\s+(?:air|pro)\s+m[1-6](?:\s+(?:pro|max))?$/iu,
  ];

  function titleText(words) {
    if(!Array.isArray(words) || words.length<2 || words.length>18) return null;
    if(words.some(w=>typeof w?.text!=="string" || /[\p{Cc}\p{Cf}\p{Cs}]/u.test(w.text)))return null;
    const clipped=/[.…]+$/u.test(clean(words.map(w=>w.text).join(" ")));
    const readable=words.map(w=>({text:clean(w?.text),confidence:w?.confidence}))
      .filter(w=>w.text && !/^(?:[.…]+|[x×]\d{1,2})$/iu.test(w.text));
    const full=clean(readable.map(w=>w.text).join(" ")).replace(/[.…]+$/u,"").trim();
    const explicit=full.match(/^(?:nama\s+(?:produk|barang)|(?:item|product)\s+name)\s*[:：]\s*/iu);
    const name=(explicit?full.slice(explicit[0].length):full).trim();
    // A clipped variant may hide a material suffix (e.g. iPhone Pro… Max).
    if(name.length<4 || name.length>72 || PRIVATE_HEADING.test(name) ||
      !/^[\p{L}\p{N}][\p{L}\p{N}\s'’()\-+]{3,71}$/u.test(name)) return null;
    // A store/category heading and a lone brand are not enough to name an item.
    const shape = PRODUCT_RE.some(re=>re.test(name)) || Boolean(explicit &&
      /^(?:parfum|sepatu|kabel|casing|charger|pengisi\s+daya|earphone|headphone|kamera|monitor|baterai|power\s*bank)\s+\S+/iu.test(name));
    if(!shape || readable.some(w=>!finite(w.confidence)||w.confidence>100||w.confidence<45)) return null;
    const weak=readable.filter(w=>w.confidence<80).length;
    return weak<=1?{name,strong:weak===0}:null;
  }

  function titleEvidence(data,bounds) {
    if(!finite(bounds?.width)||!finite(bounds?.height)||bounds.width<=0||bounds.height<=0) return null;
    const lines=linesFrom(data);
    const firstPayment=lines.find(l=>{
      const h=heading(l.text);
      return l.bbox && l.confidence>=MIN_LINE_CONFIDENCE && h && ["subtotal","shipping","order_total","final"].includes(h.role);
    });
    if(!firstPayment) return null;
    const matches=[];
    for(const l of lines) {
      const b=l.bbox;
      const th=titleText(l.words);
      if(!b||!th||!finite(l.confidence)||l.confidence<80||l.confidence>100) continue;
      // Only a line in the product region preceding the payment breakdown.
      const explicit=/^(?:nama\s+(?:produk|barang)|(?:item|product)\s+name)\s*[:：]/iu.test(clean(l.text));
      if(b.y1+6>firstPayment.bbox.y0 || b.y1>bounds.height*.72 || b.x1>bounds.width ||
         (!explicit && b.x0<bounds.width*.11) || b.x1-b.x0<bounds.width*.11) continue;
      matches.push({...th,bbox:b});
    }
    const distinct=new Set(matches.map(h=>h.name.toLocaleLowerCase("id-ID")));
    if(distinct.size!==1) return null;
    return matches.find(h=>h.strong)||matches[0]||null;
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

  async function confirmItemOnCanvas(data,canvas,worker,current) {
    const bounds={width:canvas.width,height:canvas.height};
    const found=titleEvidence(data,bounds);
    if(!found)return null;
    if(found.strong)return found.name;
    // Re-read only the small local title crop. No market lookup, brand guessing,
    // image upload, right-column address fields, or other document rows.
    let zoom;
    try {
      const b=found.bbox;
      const padx=Math.max(7,Math.round((b.y1-b.y0)*.38));
      const pady=Math.max(5,Math.round((b.y1-b.y0)*.22));
      const x=Math.max(0,Math.floor(b.x0-padx)),y=Math.max(0,Math.floor(b.y0-pady));
      const w=Math.min(bounds.width-x,Math.ceil(b.x1+padx)-x);
      const h=Math.min(bounds.height-y,Math.ceil(b.y1+pady)-y);
      if(w<16||h<12||!current())return null;
      zoom=document.createElement("canvas");
      zoom.width=Math.round(w*Math.min(2,1500/w));
      zoom.height=Math.round(h*zoom.width/w);
      const context=zoom.getContext("2d",{alpha:false});
      if(!context)return null;
      context.fillStyle="white";
      context.fillRect(0,0,zoom.width,zoom.height);
      context.drawImage(canvas,x,y,w,h,0,0,zoom.width,zoom.height);
      const sample=await new Promise(resolve=>zoom.toBlob(resolve,"image/png"));
      if(!sample||!current())return null;
      await worker.setParameters({tessedit_pageseg_mode:"7",user_defined_dpi:"200"});
      if(!current())return null;
      const second=await worker.recognize(sample,{},{text:true,blocks:true});
      if(!current())return null;
      return extractItemName(data,bounds,second.data);
    } catch {
      return null;
    } finally {
      if(zoom){zoom.width=0;zoom.height=0;}
    }
  }

  const COPY = {
    id:{title:"Baca screenshot", lede:"Foto checkout dibaca di perangkat ini. File pribadi tidak diunggah atau disimpan.",
      pick:"Pilih gambar", demo:"Gunakan contoh", previewShow:"Lihat foto contoh", previewHide:"Sembunyikan foto contoh", previewAlt:"Contoh checkout fiktif berisi barang dan ringkasan biaya.", filehint:"PNG, JPG, atau WebP · Maks. 12 MB",
      close:"Tutup pemindai", setup:"Menyiapkan pembaca gambar…", work:"Membaca checkout di perangkat ini…",
      file:"Gunakan file PNG, JPG, atau WebP yang valid, maksimal 12 MB.",
      big:"Gambar terlalu besar. Coba potong ke ringkasan pembayaran.",
      fail:"Gambar belum bisa dibaca. Tutup pemindai untuk mengisi harga secara manual.",
      conflict:"Ada nominal total yang bertentangan. Tutup pemindai dan masukkan total yang benar secara manual.",
      empty:"Total bayar belum terbaca. Coba foto ringkasan yang lebih jelas atau isi manual.",
      found:"Hanya nominal berikut yang terbaca. Belum diisi otomatis.",
      snapshot:"Lihat bagian yang dibaca", checking:"Total bayar terbaca. Angka diisi di draf, bukan dicatat sebagai pembelian.",
      total:"Total checkout", subtotal:"Subtotal barang", price:"Harga barang",
    },
    en:{title:"Read a screenshot", lede:"Checkout images are read on this device. Your file isn’t uploaded or stored.",
      pick:"Choose image", demo:"Use sample", previewShow:"Show sample photo", previewHide:"Hide sample photo", previewAlt:"Fictional checkout sample showing an item and its charges.", filehint:"PNG, JPG, or WebP · Up to 12 MB",
      close:"Close scanner", setup:"Getting the image reader ready…", work:"Reading the checkout on this device…",
      file:"Choose a valid PNG, JPG, or WebP up to 12 MB.",
      big:"The image is too large. Try cropping to the checkout summary.",
      fail:"The image couldn’t be read. Close the scanner to enter the price manually.",
      conflict:"There are conflicting totals. Close the scanner and enter the right total manually.",
      empty:"A payable total wasn’t found. Try a clearer checkout summary or enter the price manually.",
      found:"Only the figures below were read. Your price has not been filled.",
      snapshot:"Show the area that was read", checking:"Checkout total read. It fills your draft without recording a purchase.",
      total:"Checkout total", subtotal:"Items subtotal", price:"Item price",
    },
  };

  let library;
  const source = typeof document === "undefined" ? null : document.currentScript?.src;
  const assets = source ? new URL("ocr/", source) : null;
  const money = n => "Rp" + Number(n).toLocaleString("id-ID");

  function getLibrary() {
    if (!assets || assets.origin !== root.location.origin) return Promise.reject(new Error("origin"));
    if (root.Tesseract?.createWorker) return Promise.resolve(root.Tesseract);
    if (library) return library;
    library = new Promise((resolve, reject) => {
      const tag = document.createElement("script");
      tag.src = new URL("tesseract.min.js", assets).href;
      tag.async = true;
      tag.referrerPolicy = "no-referrer";
      tag.onload = () => root.Tesseract?.createWorker ? resolve(root.Tesseract) : reject(new Error("library"));
      tag.onerror = () => reject(new Error("library"));
      document.head.append(tag);
    }).catch(error => { library = null; throw error; });
    return library;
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

  function render(dock) {
    if(dock.dataset.ocrMounted) return;
    dock.dataset.ocrMounted="yes";
    dock.classList.add("antive-ocr");
    const c=COPY[(root.AntivePrefs?.lang || document.documentElement.lang)==="en"?"en":"id"];
    let active=null, serial=0, attempts=0, image=null, closeTimer=null, queued=null, demoPreview=null, demoPreviewJob=null;
    const make=(tag,text,props={})=>{
      const e=document.createElement(tag);
      e.textContent=text;
      Object.assign(e,props);
      return e;
    };
    const trigger=make("button",c.title,{type:"button",className:"ocr-action ocr-trigger"});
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
    const demo=make("button",c.demo,{type:"button",className:"ocr-demo"});
    const peek=make("button",c.previewShow,{type:"button",className:"ocr-preview-toggle"});
    const previewDemo=make("div","",{className:"ocr-demo-preview",id:(dock.id||"receipt-ocr")+"-sample-preview",hidden:true});
    peek.setAttribute("aria-controls",previewDemo.id);
    peek.setAttribute("aria-expanded","false");
    const hint=make("p",c.filehint,{className:"ocr-meta"});
    const status=make("p","",{className:"ocr-status"});
    status.setAttribute("role","status");
    const section=make("div","",{className:"ocr-results",hidden:true});
    const choices=make("ul","",{className:"ocr-options"});
    const view=make("details","",{className:"ocr-preview",hidden:true});
    const summary=make("summary",c.snapshot);
    const markup=make("div","",{className:"ocr-highlight",ariaHidden:"true"});
    view.append(summary,markup);
    section.append(choices,view);
    const controls=make("div","",{className:"ocr-controls"});
    controls.append(pick,demo,peek,input);
    card.append(top,subtitle,controls,previewDemo,hint,status,section);
    panel.append(card);
    dock.append(trigger,panel);
    const announce=msg=>{status.textContent=msg||"";};
    function finish(job) {
      if(job?.worker && !job.closed) {
        job.closed=true;
        job.worker.terminate().catch(()=>{});
      }
    }
    function resetDemoPreview() {
      demoPreviewJob?.abort();
      demoPreviewJob=null;
      if(demoPreview){demoPreview.width=0;demoPreview.height=0;demoPreview=null;}
      previewDemo.replaceChildren();
      previewDemo.hidden=true;
      peek.setAttribute("aria-expanded","false");
      peek.textContent=c.previewShow;
    }
    async function loadDemo(signal) {
      if(!assets || assets.origin!==root.location.origin)throw new Error("origin");
      const response=await fetch(new URL("demo/checkout-sample.png",assets),{method:"GET",credentials:"same-origin",
        mode:"same-origin",redirect:"error",referrerPolicy:"no-referrer",signal});
      if(!response.ok)throw new Error("demo");
      const blob=await response.blob();
      if(!await validRaster(blob))throw new Error("file");
      return blob;
    }
    peek.onclick=async()=>{
      if(!panel.open || closeTimer!==null || active)return;
      if(!previewDemo.hidden){resetDemoPreview();return;}
      const request=new AbortController();
      demoPreviewJob=request;
      previewDemo.hidden=false;
      peek.setAttribute("aria-expanded","true");
      peek.textContent=c.previewHide;
      let canvas=null;
      try {
        const blob=await loadDemo(request.signal);
        if(!panel.open||demoPreviewJob!==request)return;
        canvas=await screenshotCanvas(blob);
        if(!panel.open||demoPreviewJob!==request)return;
        demoPreview=canvas;
        canvas.setAttribute("role","img");
        canvas.setAttribute("aria-label",c.previewAlt);
        previewDemo.append(canvas);
      } catch {
        if(panel.open&&demoPreviewJob===request){resetDemoPreview();announce(c.fail);}
      } finally {
        if(canvas&&demoPreview!==canvas){canvas.width=0;canvas.height=0;}
      }
    };
    function stopWork() {
      serial++;
      active?.controller.abort();
      finish(active);
      active=null;
      panel.removeAttribute("aria-busy");
    }
    function clearView() {
      input.value="";
      resetDemoPreview();
      if(image){image.width=0;image.height=0;image=null;}
      markup.replaceChildren();
      section.hidden=true;
      view.hidden=true;
      view.open=false;
      choices.replaceChildren();
      pick.disabled=false;
      demo.disabled=false;
      peek.disabled=false;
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
      resetDemoPreview();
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

    function show(data,canvas,job,item=null) {
      const outcome=extractCandidates(data);
      if(outcome.auto) {
        announce(c.checking);
        const chosen=outcome.auto;
        closeScan({amount_idr:chosen.amount,kind:"total",auto:true,
          verified_final:true,source:"receipt_ocr",attempt:job.attempt,...(item?{item}:{})});
        return;
      }
      if(outcome.state!=="candidates") {
        announce(outcome.state==="ambiguous"?c.conflict:c.empty);
        return;
      }
      image=canvas;
      announce(c.found);
      section.hidden=false;
      for(const entry of outcome.candidates) {
        const item=make("li","",{className:"ocr-choice"});
        item.append(make("strong",c[entry.kind]),make("span",money(entry.amount)),make("small",entry.evidence));
        choices.append(item);
      }
      const evidence=outcome.candidates.find(entry=>entry.bbox);
      if(!evidence?.bbox) return;
      const b=evidence.bbox;
      const pc=(v,max)=>Math.min(100,Math.max(0,100*v/max));
      const highlight=make("div","",{className:"ocr-box"});
      Object.assign(highlight.style,{
        left:pc(b.x0,image.width)+"%",top:pc(b.y0,image.height)+"%",
        width:Math.max(0,pc(b.x1,image.width)-pc(b.x0,image.width))+"%",
        height:Math.max(0,pc(b.y1,image.height)-pc(b.y0,image.height))+"%",
      });
      markup.append(image,highlight);
      view.hidden=false;
    }

    async function scan(sourceFile) {
      if(!panel.open || closeTimer!==null) return;
      stopWork();
      clearView();
      const job={serial,attempt:++attempts,controller:new AbortController(),worker:null,closed:false};
      active=job;
      const current=()=>panel.open && active===job && serial===job.serial;
      let canvas,watchdog,shown=false;
      pick.disabled=true;
      demo.disabled=true;
      peek.disabled=true;
      panel.setAttribute("aria-busy","true");
      announce(c.setup);
      dock.dispatchEvent(new CustomEvent("antive:receipt-start",{bubbles:true,
        detail:{source:"receipt_ocr",attempt:job.attempt}}));
      try {
        const work=async()=>{
          const imageFile=typeof sourceFile==="function"?await sourceFile(job.controller.signal):sourceFile;
          if(!current()) return null;
          if(!await validRaster(imageFile)) throw new Error("file");
          if(!current())return null;
          canvas=await screenshotCanvas(imageFile);
          if(!current()) return null;
          const tesseract=await getLibrary();
          if(!current()) return null;
          job.worker=await tesseract.createWorker("ind",1,{
            workerPath:new URL("worker.min.js",assets).href,
            corePath:new URL("core/tesseract-core-lstm.wasm.js",assets).href,
            langPath:new URL("lang/",assets).href,
            workerBlobURL:false,cacheMethod:"none",gzip:true,
            logger:m=>{if(current()&&m.status==="recognizing text")announce(c.work);},
          });
          if(!current()){finish(job);return null;}
          await job.worker.setParameters({tessedit_pageseg_mode:"6",user_defined_dpi:"150"});
          if(!current())return null;
          const blob=await new Promise((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(new Error("raster")),"image/png"));
          if(!current())return null;
          const {data}=await job.worker.recognize(blob,{},{text:true,blocks:true});
          if(!current())return null;
          const amount=extractCandidates(data).auto;
          let item=null;
          if(amount){
            let nameTimer;
            try{
              const cap=new Promise(resolve=>{nameTimer=setTimeout(()=>resolve(null),4500);});
              item=await Promise.race([confirmItemOnCanvas(data,canvas,job.worker,current),cap]);
            }finally{clearTimeout(nameTimer);}
          }
          return {data,item};
        };
        const timeLimit=new Promise((_,reject)=>{watchdog=setTimeout(()=>reject(new Error("timeout")),60000);});
        const outcome=await Promise.race([work(),timeLimit]);
        if(current()&&outcome){show(outcome.data,canvas,job,outcome.item);shown=image===canvas;}
      } catch(error) {
        if(current())announce(error?.message==="file"?c.file:error?.message==="pixels"?c.big:c.fail);
      } finally {
        if(watchdog)clearTimeout(watchdog);
        if(!shown&&canvas){canvas.width=0;canvas.height=0;}
        finish(job);
        if(current()){
          job.controller.abort();
          active=null;
          pick.disabled=false;
          demo.disabled=false;
          peek.disabled=false;
          panel.removeAttribute("aria-busy");
        }
      }
    }

    input.onchange=()=>{
      const imageFile=input.files?.[0];
      if(imageFile) void scan(imageFile);
    };
    // Both preview and scan use the same original fictional asset.
    // User file selection never takes either network path.
    demo.onclick=()=>void scan(loadDemo);
    root.addEventListener("pagehide",()=>{
      queued=null;
      if(closeTimer!==null){clearTimeout(closeTimer);closeTimer=null;}
      stopWork();
      if(panel.open)panel.close();
      panel.classList.remove("ocr-exiting");
      clearView();
    });
  }

  if (typeof module === "object" && module.exports) module.exports={parseAmount,extractCandidates,classifyText,extractItemName,titleEvidence};
  if (typeof document !== "undefined") {
    const activate = () => document.querySelectorAll("[data-antive-ocr]").forEach(render);
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded",activate,{once:true});
    else activate();
  }
})(globalThis);
