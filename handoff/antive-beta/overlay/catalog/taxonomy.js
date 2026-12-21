/* Independent, local-only domain lexicon. No user records or prices. */
(function (global, make) {
  const api = make();
  if (typeof module === "object" && module.exports) module.exports = api;
  else if (global) global.AntiveCatalog = api;
})(typeof globalThis === "undefined" ? this : globalThis, function () {
  "use strict";
  const ANY = ["need", "urge", "promo_persists", "deadline", "alternatives"];
  function topics(...extra) { return Object.freeze([...new Set([...extra, ...ANY])]); }
  const CONCEPTS = Object.freeze(Object.fromEntries(Object.entries({
    phone: ["ponsel", "phone", ["device_condition","productivity","existing_alternative","repair_or_replace"], ["repair","used","retain_existing","compare_specs"]],
    device: ["perangkat", "device", ["device_condition","productivity","existing_alternative"], ["repair","used","borrow","compare_specs"]],
    accessory: ["aksesori", "accessory", ["compatibility","existing_alternative","replace_or_upgrade"], ["retain_existing","unbranded","repair","compare_compatibility"]],
    shoe: ["sepatu", "footwear", ["first_use","trend_survives","fit","use_frequency"], ["borrow","try_in_store","entry_level","retain_existing"]],
    tumbler: ["botol minum", "drinkware", ["existing_alternative","identity","use_frequency","capacity"], ["retain_existing","unbranded","compare_capacity","repair"]],
    collectible: ["barang koleksi", "collectible", ["randomized_reward","edition","repeat_purchase","identity"], ["known_item","secondhand","trade","set_limit"]],
    game: ["game dan item virtual","gaming", ["need","retention","repeat_purchase","ownership"], ["free_option","wait_for_sale","trial_if_authorized","compare_total"]],
    beauty: ["perawatan dan wewangian","beauty", ["fit","existing_alternative","use_frequency","replacement"], ["sample","finish_existing","buy_smaller","compare_shades"]],
    clothing: ["pakaian dan aksesori fesyen","fashion", ["fit","trend_survives","occasion","existing_alternative"], ["retain_existing","secondhand","borrow","alter"]],
    home: ["barang rumah","home", ["practical_need","space","existing_alternative"], ["repair","borrow","secondhand","compare_specs"]],
    sport: ["alat olahraga","sporting goods", ["first_use","use_frequency","fit"], ["borrow","rent","entry_level","used"]],
    ticket: ["tiket kegiatan","event ticket", ["deadline","total_trip_cost","retention"], ["lower_tier","watch_at_home","wait","skip_extras"]],
    subscription: ["langganan","subscription", ["recurring_charge","retention","existing_alternative"], ["free_option","monthly_vs_annual","cancel_unused","compare_total"]],
    transport: ["kendaraan","vehicle", ["practical_need","total_ownership_cost","existing_alternative"], ["public_transport","rent","secondhand","retain_existing"]],
    food: ["makanan atau minuman","food or drinks", ["repeat_purchase","occasion","existing_alternative"], ["prepare_at_home","buy_smaller","skip_extras","wait"]],
    generic: ["barang","item", [], ["retain_existing","compare_total","wait"]],
  }).map(([id,[idLabel,enLabel,purposes,alternatives]]) => [id,Object.freeze({id,label:Object.freeze({id:idLabel,en:enLabel}),purposes:topics(...purposes),alternatives:Object.freeze(alternatives)})])));
  // Narrow phrase groups outrank generic family names. These labels describe items,
  // not whether a named brand made this product or whether a trend is actually popular.
  const ROWS = [
    ["phone","smartphone","hp|hape|handphone|smartphone|ponsel|iphone|ipon|aipon|galaxy s|galaxy a|pixel 9|pixel 10|xiaomi redmi|redmi note|samsung flagship",42],
    ["phone","foldable_phone","hp lipat|ponsel lipat|foldable phone|galaxy z fold|galaxy z flip",59],
    ["phone","feature_phone","hp jadul|hape jadul|hp tombol|feature phone|dumbphone",59],
    ["device","headphones","headphone|headphones|earphone|earphones|earbuds|earbud|tws|headset|airpods|in ear monitor|iem",42],
    ["device","tablet","tablet|ipad|galaxy tab|tablet gambar",43],
    ["device","laptop","laptop|notebook gaming|macbook|chromebook",44],
    ["device","wearable","smartwatch|smart watch|fitness tracker|jam pintar|apple watch|garmin forerunner|mi band",45],
    ["device","camera","kamera|camera|action cam|gopro|digicam|kamera analog",43],
    ["accessory","phone_case","casing hp|casing iphone|case iphone|case hp|phone case|clear case|cover hp|case buat hp|case buat iphone|sarung hp|casing samsung|case samsung|case buat samsung|case hape|casing hape",76],
    ["accessory","screen_protector","tempered glass|screen protector|pelindung layar|antigores|anti gores|hydrogel protector",75],
    ["accessory","charger","charger|fast charger|power bank|powerbank|kabel type c|kabel usb c|charger brick|kepala cas|wireless charging pad",65],
    ["accessory","wearable_strap","watch strap|strap smartwatch|strap apple watch|tali jam|strap garmin|gelang jam",73],
    ["accessory","earbud_case","airpods case|case airpods|earbud case|case tws|casing airpods|cover airpods",77],
    ["accessory","lens_and_mount","lensa kamera|camera lens|lens kamera|tripod|gimbal|lens filter|filter kamera",66],
    ["accessory","keyboard_mouse","keyboard|mechanical keyboard|keycaps|mouse gaming|gaming mouse|mousepad",59],
    ["shoe","running_shoe","sepatu lari|running shoes|running shoe|racing shoes|adizero|alphafly|vaporfly|novablast|sepatu jogging",54],
    ["shoe","lifestyle_sneaker","sneaker|sneakers|sepatu lifestyle|samba og|sepatu kasual|sepatu casual",50],
    ["shoe","specialty_shoe","sepatu badminton|sepatu futsal|sepatu hiking|trail runners|sepatu basket|sepatu trekking|football boots",58],
    ["shoe","general_shoe","sepatu|shoes|shoe",20],
    ["shoe","sandal","sandal|slides|flip flops|sandal gunung",41],
    ["tumbler","insulated_tumbler","tumbler|tumbler besar|quencher|travel tumbler|thermal cup|vacuum flask|termos|thermos|stanley cup tumbler|stanly tumbler",44],
    ["tumbler","water_bottle","botol minum|water bottle|botol olahraga|sport bottle",45],
    ["tumbler","drinkware_accessory","sedotan tumbler|tutup tumbler|tumbler lid|tumbler straw|sarung tumbler|sleeve tumbler|handle tumbler",67],
    ["collectible","blind_box","blind box|blindbox|mystery box|box misteri|pop mart|labubu|crybaby|smiski|sonny angel",59],
    ["collectible","figure","action figure|figurine|figurin|patung koleksi|nendoroid|gundam|gunpla|diecast|hot wheels",49],
    ["collectible","trading_cards","photocard|photo card|kartu koleksi|trading cards|pokemon tcg|kartu pokemon|booster pack|booster pokemon",50],
    ["game","virtual_cosmetic","skin game|skin ml|skin valorant|skin mlbb|skin fortnite|bundle valorant|item kosmetik game|cosmetic skin",62],
    ["game","virtual_currency","diamond ml|diamond mlbb|top up game|topup game|robux|valorant points|v bucks|primogem|primogems",60],
    ["game","game_purchase","steam game|game steam|game ps5|game switch|disk ps5|video game|game baru",45],
    ["game","console","playstation|ps5|ps4|nintendo switch|switch 2|xbox|handheld gaming|steam deck|konsol",48],
    ["game","gaming_accessory","gamepad|controller ps5|controller xbox|joystick|dual sense|dualsense|controller switch",67],
    ["beauty","fragrance","parfum|perfume|eau de parfum|eau de toilette|fragrance|body mist|cologne|minyak wangi|decant parfum",50],
    ["beauty","skincare","skincare|skin care|serum wajah|serum muka|moisturizer|moisturiser|sunscreen|toner wajah|face wash",50],
    ["beauty","makeup","makeup|make up|lip tint|lipstick|lipstik|cushion makeup|foundation makeup|blush on|mascara|maskara",50],
    ["beauty","haircare","haircare|hair care|shampoo|sampo|conditioner rambut|hair mask|cat rambut|hair dryer",50],
    ["clothing","streetwear","kaos|t shirt|tee shirt|hoodie|sweatshirt|streetwear|jersey|crop top",44],
    ["clothing","outerwear","jaket|jacket|blazer|coat|windbreaker|puffer jacket",46],
    ["clothing","bottoms","celana|pants|jeans|rok|skirt|cargo pants|celana kargo",46],
    ["clothing","occasion_outfit","dress|gaun|kebaya|baju kondangan|kemeja kerja|baju interview|kemeja formal",51],
    ["clothing","bag","tas|bag|tote bag|handbag|ransel|backpack|sling bag",41],
    ["clothing","jewelry","cincin|ring silver|kalung|necklace|anting|earrings|gelang|bracelet|bros",42],
    ["home","small_appliance","air fryer|rice cooker|magic com|blender|vacuum cleaner|robot vacuum|kipas angin|electric kettle|setrika",44],
    ["home","furniture","meja kerja|standing desk|office chair|kursi kerja|rak buku|lemari|kasur|sofa",44],
    ["home","hand_tool","obeng|toolbox|bor listrik|cordless drill|tool kit|perkakas",48],
    ["sport","racket_and_kit","raket|racket|paddle padel|raket padel|bola basket|dumbbell|matras yoga",46],
    ["sport","bicycle","sepeda|bicycle|road bike|sepeda lipat|folding bike|sepeda gunung",45],
    ["ticket","live_event","tiket konser|concert ticket|concert tickets|tiket festival|tiket fanmeet|fan meeting|tiket stand up",61],
    ["ticket","cinema","tiket bioskop|movie ticket|cinema ticket",58],
    ["subscription","digital_subscription","langganan|subscription|spotify premium|netflix|apple music|youtube premium|chatgpt plus|streaming service|membership gym",55],
    ["transport","motorcycle","motor baru|sepeda motor|motor bekas|skutik|motorcycle|vespa",55],
    ["transport","car","mobil|car|mobil bekas|family car|mpv|city car",50],
    ["food","takeout","kopi susu|boba|es kopi|bubble tea|delivery makanan|takeout|pesan makanan|makan di luar|matcha latte",41],
  ].map(([category,subcategory,aliases,priority]) => ({category,subcategory,aliases:aliases.split("|"),priority}));

  const BRANDS = [
    ["Stanley","stanley","tumbler home"], ["Owala","owala","tumbler"], ["Hydro Flask","hydro flask","tumbler"],
    ["Apple","apple","phone device accessory"], ["Samsung","samsung","phone device accessory"],
    ["Xiaomi","xiaomi","phone device accessory"], ["OPPO","oppo","phone"], ["vivo","vivo","phone"], ["Google","google","phone"],
    ["adidas","adidas","shoe clothing sport"], ["Nike","nike","shoe clothing sport"], ["ASICS","asics","shoe clothing sport"],
    ["New Balance","new balance","shoe clothing sport"], ["HOKA","hoka","shoe"], ["Salomon","salomon","shoe"],
    ["Garmin","garmin","device accessory"], ["Uniqlo","uniqlo","clothing"], ["Zara","zara","clothing"],
    ["Pop Mart","pop mart","collectible"], ["LEGO","lego","collectible"], ["Sony","sony","game device accessory"],
    ["Nintendo","nintendo","game"], ["Dyson","dyson","home beauty"], ["Philips","philips","home beauty"],
    ["Wardah","wardah","beauty"], ["Somethinc","somethinc","beauty"],
  ].map(([brand,term,categories]) => ({brand,term,categories:categories.split(" ")}));

  const PREP = /\b(?:buat|untuk|for|ke|bagi)\s*$/u;
  const URL = /\b(?:https?:\/\/|www\.)\S+/giu;
  const TERM_RX = /[\s_-]+/g;
  function norm(str) {
    return String(str ?? "").normalize("NFKD").replace(/\p{M}/gu,"")
      .replace(URL," ").toLowerCase().replace(TERM_RX," ").trim();
  }
  const names = new Map();
  function matches(text, term) {
    if (!names.has(term)) names.set(term,new RegExp("(?<![a-z0-9])" + term + "(?![a-z0-9])","gu"));
    return [...text.matchAll(names.get(term))];
  }
  function context(text,index) { return text.slice(Math.max(0,index-32),index); }
  function ignored(text,m) {
    const left = context(text,m.index);
    return /\b(?:bukan|bukan cari|bukan nyari|bukan mau beli|bkn|jangan beli|nggak cuma|ngga cuma|gak cuma|tidak cuma|not buying|not a|not the|without buying a|without buying|bukan merk|bukan merek|not branded)\s*$/u.test(left);
  }
  function matchAfterCue(text,m) {
    const left = context(text,m.index);
    return PREP.test(left);
  }
  function classify(text) {
    const txt = norm(text);
    const scored = [];
    const ambiguity = new Set();
    // An exact spelling of "Stanley Cup" without a drinkware description can mean hockey.
    const hockey = /\bstanley cup\b/u.test(txt) && !/\b(?:tumbler|botol|quencher|termos)\b/u.test(txt);
    for (const row of ROWS) {
      const hits = row.aliases.flatMap((term) => matches(txt,term).filter((m) => !ignored(txt,m)));
      if (!hits.length) continue;
      for (const m of hits) {
        const segment = context(txt,m.index);
        const excludedPurpose = /\b(?:mengurangi kebutuhan|menghindari|tidak mau|nggak mau|ngga mau|gak mau|daripada|instead of|avoid|without)\s+(?:untuk\s+)?(?:beli|buy|buying)?\s*$/u.test(segment);
        if (excludedPurpose) continue;
        const purchased = /\b(?:beli|checkout|co|order|mau punya|mau|pengen|ngincer|considering|buy|get|nyari|cari|want|grab)\s+(?:(?:barang|yang|aku|gw|yg|a|an|the|new|baru)\s+)*$/u.test(segment);
        const coveredByAccessory = row.category !== "accessory" && row.subcategory !== "drinkware_accessory" &&
          /\b(?:case|casing|cover|strap|tali|pelindung|charger|sedotan|tutup|sarung|handle)(?:\s+(?:baru|murah|buat|untuk|for)){0,3}\s*$/u.test(segment);
        if (coveredByAccessory) continue;
        const accessory = row.category === "accessory" || ["drinkware_accessory","gaming_accessory"].includes(row.subcategory);
        const plusAccessory = accessory && /(?:\+|\bbonus|\bincluding|\bdengan|\bwith|\bsekalian|\bsama)\s*$/u.test(segment);
        const possession = /\b(?:masih punya|udah punya|ada|sudah punya|my existing|already have)\s*$/u.test(segment);
        scored.push({category:row.category,subcategory:row.subcategory,product:m[0],at:m.index,
          score:row.priority + (m[0].includes(" ") ? 6 : 0) + (purchased ? 45 : 0) - (plusAccessory ? 30 : 0) - (possession ? 21 : 0)
            - (!purchased && matchAfterCue(txt,m) ? 6 : 0), purchased, possession, plusAccessory});
      }
    }
    // Bare brand-like misspelling is a suggestion only, not a fact about manufacturer/item.
    const misspelling = /\bstanly\b/u.test(txt) && !/\bstanley\b/u.test(txt);
    if (misspelling) ambiguity.add("unverified_brand_spelling");
    if (hockey) ambiguity.add("stanley_cup_ambiguous");
    scored.sort((a,b)=> b.score-a.score || a.at-b.at || b.product.length-a.product.length);
    let chosen = scored[0] || {category:"generic",subcategory:"generic",product:null,at:0};
    const differentPurchase = scored.find((x) => x.category !== chosen.category && x.purchased && !x.plusAccessory &&
      Math.abs(x.at - chosen.at) > 5 && chosen.purchased && !x.possession);
    if (differentPurchase) ambiguity.add("multiple_purchase_targets");
    const similar = scored.find(x => x.category !== chosen.category && Math.abs(x.score-chosen.score) <= 6 &&
      !x.plusAccessory && !x.possession && !chosen.possession && !matchAfterCue(txt,{index:x.at}));
    if (similar && !chosen.purchased) ambiguity.add("multiple_item_mentions");
    if (/\b(?:stanley|stanly)\b/u.test(txt) && chosen.category === "generic" && !hockey) ambiguity.add("brand_without_product");
    const alternative = /\b(?:dupe|kw|replika|replica|lookalike|mirip|seperti|kayak|ala|style|inspired by)\b/u;
    const selectedLeft = txt.slice(0, chosen.at).split(/[,.;!?]|\b(?:tapi|but|instead|daripada|versus|vs)\b/u).pop();
    const selectedRight = txt.slice(chosen.at).split(/[;!?]|\.(?!\d)|\b(?:tapi|but|instead|daripada|versus|vs)\b/u)[0];
    const nearProduct = (selectedLeft.slice(-30) + selectedRight.slice(0,(chosen.product?.length || 0)+36));
    const brandHits = BRANDS.filter(b => b.categories.includes(chosen.category) &&
      matches(nearProduct,b.term).some(m=>!ignored(nearProduct,m)));
    if (brandHits.length && alternative.test(nearProduct)) ambiguity.add("brand_comparison_or_imitation");
    if (differentPurchase || (similar && !chosen.purchased)) {
      chosen = {category:"generic",subcategory:"generic",product:null,at:0};
    }
    if (brandHits.length > 1) ambiguity.add("multiple_brand_mentions");
    const brand = brandHits.length === 1 && !alternative.test(nearProduct) && chosen.category !== "generic" ? brandHits[0].brand : null;
    const money = /\b\d[\d.,]*\s*(?:rb|ribu|jt|juta|idr|rupiah|rp)\b/u;
    const near = txt.slice(Math.max(0,chosen.at-25),chosen.at+(chosen.product?.length||0)+44);
    const conditionPatterns = [
      ["used",/\b(?:bekas|second(?:hand)?|seken|preloved|pre loved|used)\b/u],
      ["refurbished",/\b(?:refurb(?:ished)?|rekondisi|renewed)\b/u],
      ["new",/\b(?:brand new|segel|bnib|baru segel|new in box|kondisi baru)\b/u],
    ];
    const oldContext = /\b(?:hp(?:ku| gw| gue| aku| lama)|hape(?:ku| gw| gue| lama)|ponsel(?:ku| lama)|existing phone|my (?:current|old) phone|hp yang (?:sekarang|lama)|laptop lama|laptopku|jam lama|sepatu(?:ku| lama)|tumbler(?:ku| lama)|botol lama)\b(?:(?!\b(?:beli|checkout|pengen|butuh|buy|order)\b|[.;!?]).){0,38}\b(?:rusak|pecah|mati|hang|lemot|ngelag|drop|bocor|jebol|sobek|baret|broken|dead|cracked|laggy|damaged|worn out)\b/u;
    const conditionHits = conditionPatterns.filter(([,pattern])=>pattern.test(near));
    let condition = conditionHits.length === 1 && chosen.category !== "generic" && !differentPurchase ? conditionHits[0][0] : null;
    if (conditionHits.length > 1) ambiguity.add("multiple_physical_conditions");
    if (condition && oldContext.test(near) && /\b(?:bekas|second|refurb|renewed|rekondisi)\b.*\b(?:rusak|drop|broken|dead)\b/u.test(near)) {
      condition = null; ambiguity.add("unclear_condition_scope");
    }
    const useCases = [];
    const buyingMotives = [];
    const scan = (rows, target) => {
      for (const [id, re] of rows) if (re.test(txt)) target.push(id);
    };
    scan([
      ["productivity",/\b(?:buat|untuk|for|dipakai|bantu)\b.{0,20}\b(?:kerja|kuliah|sekolah|kelas|edit video|ngedit|editing|coding|kerjaan|work|school|study|productivity)\b/u],
      ["running",/\b(?:jogging|marathon|lari|run club|running)\b/u],
      ["first_use",/\b(?:baru mulai|pertama kali|newbie|pemula|beginner|first time|baru ngegym|baru mau lari)\b/u],
      ["everyday",/\b(?:harian|tiap hari|daily|everyday|sehari hari)\b/u],
      ["event",/\b(?:kondangan|wedding|acara|interview|konser|festival|meetup)\b/u],
      ["gaming",/\b(?:gaming|buat main game|untuk main game|for gaming|mabar)\b/u],
    ],useCases);
    scan([
      ["promo",/\b(?:flash sale|diskon|discount|promo|voucher|harga coret|sale ends|sale might end|sale will end|on sale|payday sale)\b/u],
      ["trend",/\b(?:fomo|tren|trend|trending|viral|hype|rame di tiktok|lagi rame|lagi ramai)\b/u],
      ["social_pressure",/\b(?:gengsi|biar keren|flexing|pamer|temen pada punya|teman pada punya|temen semua punya|biar ga ketinggalan|biar gak ketinggalan|peer pressure|everyone has)\b/u],
      ["replacement",/\b(?:ganti|replace|pengganti|upgrade)\b/u],
      ["collection",/\b(?:koleksi|collector|collect|limited edition|edisi terbatas|secret rare)\b/u],
    ],buyingMotives);
    if (/\b(?:bukan fomo|ga fomo|gak fomo|nggak fomo|not fomo|not because of fomo|bukan karena fomo|bukan karena viral)\b/u.test(txt)) {
      const i = buyingMotives.indexOf("trend"); if (i>=0) buyingMotives.splice(i,1);
      ambiguity.add("motivation_negated");
    }
    const variant = Object.create(null);
    for (const [key,re] of [
      ["capacity", /\b(\d{1,4}(?:[.,]\d{1,2})?\s*(?:ml|oz|liters?|liter|litre|l))\b/u],
      ["storage", /\b(\d{1,4}\s*(?:tb|gb))\b/u],
      ["shoe_size", /\b(?:size|ukuran|uk|eu|us)\s*(\d{2}(?:[.,]\d)?)\b/u],
      ["size", /\b(?:size|ukuran)\s*(xxs|xs|s|m|l|xl|xxl|3xl)\b/u],
      ["color", /\b(?:warna|color|colour)\s+([a-z]+(?:\s+(?:muda|tua|pastel))?)\b/u],
      ["edition", /\b(limited edition|edisi terbatas|collector(?:'s)? edition)\b/u],
    ]) {
      const support = {capacity:["tumbler","beauty","home"],storage:["phone","device","game"],shoe_size:["shoe"],size:["clothing"],color:["shoe","clothing","phone","tumbler","accessory","beauty"],edition:["collectible","game","clothing","shoe"]};
      const m = re.exec(nearProduct);
      if (m && support[key].includes(chosen.category)) variant[key] = m[1].trim();
    }
    const potentialCategory = misspelling && chosen.category === "generic" ? "tumbler" : null;
    return {category:chosen.category,subcategory:chosen.subcategory,product:chosen.product,brand,
      condition,existingCondition:oldContext.test(txt) ? "reported_issue" : null,
      variant:Object.keys(variant).length ? {...variant} : null,useCases,buyingMotives,
      ambiguity:[...ambiguity],potentialCategory,
      matches:[...new Set(scored.map(x=>x.product))].slice(0,8),hasMoney:money.test(txt)};
  }

  function concepts(category) { return CONCEPTS[category] || CONCEPTS.generic; }
  function coverage() { return {categories:Object.keys(CONCEPTS).length-1,subtypes:ROWS.length,
    productAliases:new Set(ROWS.flatMap(r=>r.aliases)).size,brandTerms:BRANDS.length}; }
  return Object.freeze({classify,concepts,coverage});
});
