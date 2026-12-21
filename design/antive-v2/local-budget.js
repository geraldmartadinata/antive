/* Local edits to the two fictional public-preview budgets.
   Integer rupiah / UTC-date mirror of antive/budget.py, not a network client. */
(() => {
  "use strict";
  const DAY = 86_400_000, MAX_AMOUNT = 1_000_000_000_000;
  const templates = ["pekerja", "mahasiswa"];
  const scopes = ["flex_limit", "obligations", "goal"];
  const obligationKeys = ["id", "name", "amount", "due", "every", "kind", "anchor_day"];
  const goalKeys = ["name", "saved", "target"];
  const purchaseKeys = ["item", "price", "bucket", "urgent", "pressure", "installment", "text", "payment_method", "cash_buffer"];
  const termKeys = ["payment", "months", "first_due", "upfront"];
  const fail = (message = "Periksa lagi isian anggaran.") => { throw new Error(message); };
  const plain = value => value !== null && typeof value === "object" && !Array.isArray(value) &&
    (Object.getPrototypeOf(value) === Object.prototype || Object.getPrototypeOf(value) === null);
  const record = (value, keys, required = []) => {
    if (!plain(value) || Reflect.ownKeys(value).some(key => !keys.includes(key) ||
        !Object.hasOwn(Object.getOwnPropertyDescriptor(value, key), "value")) ||
        required.some(key => !Object.hasOwn(value, key))) fail();
    return value;
  };
  const integer = (value, min = 0, max = MAX_AMOUNT) => {
    if (!Number.isSafeInteger(value) || value < min || value > max) fail();
    return value === 0 ? 0 : value;
  };
  const exact = value => Number.isSafeInteger(value) ? value : fail("Total simulasi terlalu besar untuk dihitung dengan tepat.");
  const categories = (value, options) => options.includes(value) ? value : fail();
  const text = (value, max, trim = true) => {
    if (typeof value !== "string" || !value.trim() || [...value].length > max) fail();
    return trim ? value.trim() : value;
  };
  const iso = time => new Date(time).toISOString().slice(0, 10);
  const date = value => {
    if (typeof value !== "string" || !/^[1-9]\d{3}-\d{2}-\d{2}$/.test(value)) fail("Gunakan tanggal yang valid.");
    const time = Date.parse(value + "T00:00:00Z");
    if (!Number.isFinite(time) || iso(time) !== value) fail("Gunakan tanggal yang valid.");
    return value;
  };
  const plusDays = (value, days) => iso(Date.parse(value) + days * DAY);
  const dayOf = value => Number(value.slice(8));
  const plusMonths = (value, months, anchor = dayOf(value)) => {
    const year = Number(value.slice(0, 4)), month = Number(value.slice(5, 7)) - 1 + months;
    const daysInMonth = new Date(Date.UTC(year, month + 1, 0)).getUTCDate();
    return iso(Date.UTC(year, month, Math.min(anchor, daysInMonth)));
  };
  const step = (value, every, count, anchor) => every === "once" ? null :
    every === "weekly" ? plusDays(value, count * 7) : plusMonths(value, count, anchor ?? dayOf(value));
  const dateBound = (value, today, pastAllowed = false) => {
    value = date(value);
    if ((!pastAllowed && value <= today) || value > plusMonths(today, 120)) fail("Tanggal di luar rentang yang tersedia.");
    return value;
  };
  const idPattern = /^[a-z0-9][a-z0-9-]{0,39}$/;
  const stableID = id => typeof id === "string" && idPattern.test(id) ? id : fail("Identitas tagihan tidak valid.");
  const validAnchor = value => value == null ? null : integer(value, 1, 31);
  const validatedGoal = value => {
    if (value === null) return null;
    record(value, goalKeys, goalKeys);
    return {name:text(value.name, 60), saved:integer(value.saved), target:integer(value.target, 1)};
  };

  function normalize(settings, patch) {
    record(patch, scopes);
    const today = date(settings?.today);
    const out = {};
    if (Object.hasOwn(patch, "flex_limit")) out.flex_limit = integer(patch.flex_limit);
    if (Object.hasOwn(patch, "goal")) out.goal = validatedGoal(patch.goal);
    if (Object.hasOwn(patch, "obligations")) {
      if (!Array.isArray(patch.obligations) || patch.obligations.length > 24) fail("Maksimal 24 tagihan dan setoran.");
      const existing = new Map((settings.obligations || []).map(row => [row.id, row]));
      const given = new Set();
      for (const row of patch.obligations) {
        record(row, obligationKeys, ["name", "amount", "due", "every", "kind"]);
        if (row.id != null && row.id !== "") {
          const id = stableID(row.id);
          if (given.has(id)) fail("Ada dua tagihan dengan identitas yang sama.");
          given.add(id);
        }
        validAnchor(row.anchor_day);
      }
      let serial = 1;
      out.obligations = patch.obligations.map(row => {
        let id = row.id;
        if (id == null || id === "") {
          do { id = "local-" + serial++; } while (given.has(id) || existing.has(id));
          given.add(id);
        }
        const due = dateBound(row.due, today);
        const every = categories(row.every, ["once", "weekly", "monthly"]);
        const old = existing.get(id);
        const anchor = every === "monthly"
          ? ((old?.every === every && old.due === due ? validAnchor(old.anchor_day) : null) ?? dayOf(due))
          : null;
        return {id, name:text(row.name, 60), amount:integer(row.amount, 1), due, every,
          kind:categories(row.kind, ["bill", "saving"]), anchor_day:anchor};
      });
    }
    return out;
  }

  function modelSettings(settings) {
    if (!plain(settings)) fail();
    const today = date(settings.today);
    const balance = integer(settings.balance, -MAX_AMOUNT);
    const flex_limit = integer(settings.flex_limit);
    const income = settings.income;
    record(income, ["name", "amount", "next_on", "every", "anchor_day"], ["name", "amount", "next_on", "every"]);
    const next_on = dateBound(income.next_on, today);
    categories(income.every, ["monthly", "weekly"]);
    const salary = {name:text(income.name, 60), amount:integer(income.amount), next_on, every:income.every,
      anchor_day:validAnchor(income.anchor_day) ?? (income.every === "monthly" ? dayOf(next_on) : null)};
    if (!Array.isArray(settings.expenses) || settings.expenses.length > 24 || !Array.isArray(settings.obligations)) fail();
    const expenses = settings.expenses.map(row => {
      record(row, ["id", "on", "item", "amount", "bucket", "check_id"], ["id", "on", "item", "amount", "bucket"]);
      const check_id = row.check_id == null ? null : stableID(row.check_id);
      return {id:stableID(row.id), on:date(row.on), item:text(row.item, 100), amount:integer(row.amount, 1),
        bucket:categories(row.bucket, ["essential", "flexible"]), check_id};
    });
    const {obligations, goal} = normalize(settings, {obligations:settings.obligations, goal:settings.goal ?? null});
    return {today, balance, flex_limit, income:salary, obligations, goal, expenses};
  }
  const seed = value => {
    if (!plain(value) || !templates.includes(value.id) || value.template !== value.id) fail("Pilih salah satu profil contoh.");
    return value;
  };
  function* dates(first, every, anchor, start, end) {
    for (let on = first; on !== null && on < end; on = step(on, every, 1, anchor)) {
      if (on >= start) yield on;
    }
  }
  const order = (a, b) => a === b ? 0 : a < b ? -1 : 1;
  const codePointOrder = (a, b) => {
    if (a === b) return 0;
    const left = [...a], right = [...b];
    for (let i = 0; i < Math.min(left.length, right.length); i++) {
      const difference = left[i].codePointAt(0) - right[i].codePointAt(0);
      if (difference) return difference;
    }
    return left.length - right.length;
  };
  const sum = values => values.reduce((total, value) => exact(total + value), 0);
  function obligationsBetween(budget, start, end) {
    return budget.obligations.flatMap(row => [...dates(row.due, row.every, row.anchor_day, start, end)]
      .map(due => ({id:row.id, name:row.name, kind:row.kind, due, amount:row.amount})))
      .sort((a,b) => order(a.due,b.due) || Number(a.kind !== "bill") - Number(b.kind !== "bill") || codePointOrder(a.name,b.name));
  }
  const previousPayday = income => step(income.next_on, income.every, -1, income.anchor_day);
  function nextAfter(income, value) {
    let on = income.next_on;
    while (on <= value) on = step(on, income.every, 1, income.anchor_day);
    return on;
  }
  const flexSpent = budget => sum(budget.expenses.filter(row => row.bucket === "flexible" &&
    row.on >= previousPayday(budget.income) && row.on <= budget.today).map(row => row.amount));

  function spendingRoom(budget) {
    const {today, balance, flex_limit, income, goal} = budget;
    const due_before_income = obligationsBetween(budget, plusDays(today, 1), income.next_on);
    const reserved_for_obligations = sum(due_before_income.map(row => row.amount));
    const flex_spent = flexSpent(budget), flex_left = Math.max(0, flex_limit - flex_spent);
    const free_balance = exact(balance - reserved_for_obligations);
    return {today, balance, period_start:previousPayday(income),
      next_income:{on:income.next_on, amount:income.amount, name:income.name},
      flex_limit, flex_spent, flex_left, due_before_income, reserved_for_obligations, free_balance,
      room:Math.max(0, Math.min(flex_left, free_balance)),
      limited_by:flex_left <= free_balance ? "flexible_limit" : "balance", goal};
  }

  // Round the exact stored binary float to a decimal place with half-even
  // ties, matching Python's round(x, ndigits), rather than JS Math.round.
  const float = new DataView(new ArrayBuffer(8));
  function roundPositive(value, digits) {
    if (!value) return 0;
    float.setFloat64(0, value);
    const bits = float.getBigUint64(0);
    const exp = Number(bits >> 52n) - 1023 - 52;
    const mantissa = (bits & ((1n << 52n) - 1n)) | (1n << 52n);
    const scaled = mantissa * 10n ** BigInt(digits);
    if (exp >= 0) return Number(scaled << BigInt(exp)) / 10 ** digits;
    const divisor = 1n << BigInt(-exp);
    const quotient = scaled / divisor, twice = 2n * (scaled % divisor);
    return Number(quotient + (twice > divisor || (twice === divisor && (quotient & 1n)) ? 1n : 0n)) / 10 ** digits;
  }

  function project(budget, unsortedSpends, buffer, reserveRoutine = false) {
    const spends = unsortedSpends.slice().sort((a,b) => order(a[0],b[0]) || a[1]-b[1]);
    if (!spends.length || spends[0][0] < budget.today) fail("Tanggal pembayaran tidak valid.");
    const {income, today, goal} = budget, start = plusDays(today, 1);
    const end = nextAfter(income, spends.at(-1)[0]);
    const events = [
      ...[...dates(income.next_on, income.every, income.anchor_day, start, end)].map(on => [on, 0, income.amount]),
      ...obligationsBetween(budget, start, end).map(row => [row.due, 1, row.amount, row]),
      ...spends.map(([on, value]) => [on, 2, value]),
    ].sort((a,b) => order(a[0],b[0]) || a[1]-b[1]);
    let balance = budget.balance, flex_spent = flexSpent(budget), nextIncome = income.next_on;
    let goalSaved = goal?.saved ?? 0;
    const payments = [], bill_gaps = [], goal_gaps = [];
    const reserves = (i) => sum(events.slice(i)
      .filter(([on, kind]) => on < nextIncome && kind === 1).map(([, , amount]) => amount));
    const routineAllowance = (i) => reserveRoutine
      ? Math.max(0, Math.min(budget.flex_limit - flex_spent, balance - reserves(i))) : 0;
    let routine = routineAllowance(0);
    for (const [index, [day, kind, amount, row]] of events.entries()) {
      if (kind === 0) {
        balance = exact(balance + amount - routine);
        flex_spent = 0;
        nextIncome = step(day, income.every, 1, income.anchor_day);
        routine = routineAllowance(index + 1);
      } else if (kind === 1) {
        const paid = Math.min(amount, Math.max(balance, 0));
        balance = exact(balance - amount);
        if (row.kind === "saving") goalSaved = exact(goalSaved + paid);
        if (paid < amount) (row.kind === "saving" ? goal_gaps : bill_gaps)
          .push({name:row.name, due:day, amount, short:amount - paid});
      } else {
        const available = exact(balance - reserves(index + 1) - buffer - routine);
        const room = Math.max(0, reserveRoutine ? available : Math.min(budget.flex_limit - flex_spent, available));
        payments.push({on:day, amount, room, gap:Math.max(0, amount - room),
          share_of_period_limit:budget.flex_limit ? roundPositive(amount / budget.flex_limit, 3) : null});
        balance = exact(balance - amount);
        flex_spent = exact(flex_spent + amount);
      }
    }
    const purchase_gap = Math.max(...payments.map(row => row.gap));
    const bill_gap = sum(bill_gaps.map(row => row.short)), goal_gap = sum(goal_gaps.map(row => row.short));
    return {payments, total:sum(spends.map(row => row[1])), room:payments[0].room,
      purchase_gap, bill_gap, bill_gaps, goal_gap, goal_gaps, goal_saved_after:goal ? goalSaved : null,
      checked_until:plusDays(end, -1), fits:purchase_gap === 0 && bill_gap === 0 && goal_gap === 0};
  }

  function cashSavingPlan(budget, price, buffer) {
    const horizon = plusMonths(budget.today, 60);
    let projected = budget, periods = 0;
    while (projected.income.next_on <= horizon) {
      const { income, today, balance } = projected, payday = income.next_on;
      const current = spendingRoom(projected);
      const routine = Math.max(0, Math.min(current.flex_left, current.free_balance));
      const bills = sum(obligationsBetween(projected, plusDays(today, 1), plusDays(payday, 1)).map(row => row.amount));
      projected = { ...projected, today:payday, balance:exact(balance - routine + income.amount - bills),
        income:{...income, next_on:step(payday, income.every, 1, income.anchor_day)} };
      periods++;
      const room = spendingRoom(projected);
      const available = exact(room.free_balance - room.flex_left - buffer);
      if (available >= price) {
        return {status:"projected", on:payday, days:(Date.parse(payday) - Date.parse(budget.today)) / DAY,
          periods, cadence:income.every, available};
      }
    }
    return {status:"unreached", checked_until:horizon};
  }

  function compare(budget, price, installment, method, buffer) {
    const {today, income, flex_limit} = budget;
    method ??= installment ? "installment" : "cash";
    const room = spendingRoom(budget), options = [];
    let saving_plan = null;
    for (const [kind, pay_on] of [["cash_now", today], ["next_income", income.next_on]]) {
      if (price === null) {
        options.push({kind, status:"incomplete", missing:["price"]});
        continue;
      }
      const fromSurplus = kind === "cash_now" && room.free_balance - room.flex_left - buffer >= price;
      const scenario = fromSurplus ? {...budget, flex_limit:Math.max(flex_limit, room.flex_spent + price)}
        : saving_plan?.on === pay_on ? {...budget, flex_limit:Math.max(flex_limit, price)} : budget;
      const outcome = project(scenario, [[pay_on, price]], buffer);
      options.push({kind, status:"ready", pay_on, ...outcome});
      if (kind === "cash_now" && !outcome.fits) saving_plan = cashSavingPlan(budget, price, buffer);
    }
    if (method !== "cash") {
      const terms = installment ? {...installment} : Object.fromEntries(termKeys.map(key => [key, null]));
      if (method === "credit") Object.assign(terms, {months:1, upfront:0});
      const missing = termKeys.filter(key => terms[key] === null);
      if (terms.first_due !== null && terms.first_due <= today) missing.push("first_due");
      if (missing.length) options.push({kind:"installment", method, status:"incomplete", missing});
      else {
        const schedule = terms.upfront ? [[today, terms.upfront]] : [];
        for (let month = 0; month < terms.months; month++) {
          schedule.push([plusMonths(terms.first_due, month), terms.payment]);
        }
        const result = project(budget, schedule, buffer, true);
        options.push({kind:"installment", method, status:"ready", pay_on:schedule[0][0], terms,
          extra_cost:price === null ? null : exact(result.total - price), ...result});
      }
    }
    const paydayPeriod = (Date.parse(step(income.next_on, income.every, 1, income.anchor_day)) - Date.parse(income.next_on)) / DAY;
    return {today, room:Math.max(0, Math.min(room.flex_left, room.free_balance - buffer)), flex_limit, price, buffer, saving_plan,
      price_in_income_days:price === null || !income.amount ? null : roundPositive(price / (income.amount / paydayPeriod), 1),
      options};
  }

  function confirmed(budget, purchase) {
    record(purchase, purchaseKeys, ["item"]);
    const value = item => item == null ? null : item;
    const optionalInt = (number, min, max) => number == null ? null : integer(number, min, max);
    const optionalBool = flag => flag === undefined ? false : categories(flag, [true, false]);
    const optionalText = value => {
      if (value == null) return null;
      if (typeof value !== "string" || [...value].length > 500) fail();
      return value;
    };
    let installment = null;
    const method = purchase.payment_method == null ? null
      : categories(purchase.payment_method, ["cash", "paylater", "credit", "installment"]);
    if (purchase.installment != null) {
      const p = record(purchase.installment, termKeys);
      installment = {payment:optionalInt(p.payment, 1, MAX_AMOUNT), months:optionalInt(p.months, 1, 60),
        first_due:p.first_due == null ? null : dateBound(p.first_due, budget.today, true),
        upfront:optionalInt(p.upfront, 0, MAX_AMOUNT)};
      if (method === "cash" || method === "paylater" && installment.months > 12 ||
          method === "credit" && (![1, null].includes(installment.months) || ![0, null].includes(installment.upfront)) ||
          method === "installment" && installment.months === 1) fail();
    }
    return {item:text(purchase.item, 100, false), price:optionalInt(value(purchase.price), 0, MAX_AMOUNT),
      bucket:categories(purchase.bucket ?? "flexible", ["essential", "flexible"]),
      urgent:optionalBool(purchase.urgent), pressure:optionalBool(purchase.pressure),
      payment_method:method, cash_buffer:integer(purchase.cash_buffer ?? 0), installment, text:optionalText(purchase.text)};
  }
  function profile(seedProfile, overrides = {}) {
    seed(seedProfile);
    const baseline = modelSettings(seedProfile.settings);
    const settings = {...baseline, ...normalize(baseline, overrides)};
    return {...seedProfile, settings, budget:spendingRoom(settings)};
  }
  function check(profileWithSettings, purchase) {
    seed(profileWithSettings);
    const budget = modelSettings(profileWithSettings.settings);
    const clean = confirmed(budget, purchase);
    const comparison = compare(budget, clean.price, clean.installment, clean.payment_method, clean.cash_buffer);
    const cash = comparison.options[0], plan = comparison.options.find(option => option.kind === "installment");
    return {...clean, comparison, signals:{
      urgent:clean.urgent, pressure:clean.pressure, has_installment:!!plan,
      missing_installment:plan?.status === "incomplete", purchase_gap:!!cash.purchase_gap,
      bill_gap:!!cash.bill_gap, goal_gap:!!cash.goal_gap,
    }};
  }
  window.AntiveLocalBudget = Object.freeze({normalize, profile, check});
})();
