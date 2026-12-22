const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const sandbox = vm.createContext({window:{}});
for (const file of ["socratic-context.js", "regret-lab.js"]) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "design", "antive-v2", file), "utf8"), sandbox);
}
const {AntiveSocratic: reflection, AntiveRegretLab: lab} = sandbox.window;

test("new reflections score urge and pressure independently of planning", () => {
  const first = reflection.analyze({...reflection.create(), planned:0, urge:3, pressure:1});
  const second = reflection.analyze({...reflection.create(), planned:5, urge:3, pressure:1});
  assert.equal(first.status, "ready");
  assert.equal(first.min, 20);
  assert.equal(second.min, first.min);
  assert.equal(second.max, first.max);
  assert.equal(second.next, null);
});

const index = (answers, category="generic", version=lab.version) =>
  lab.impulseIndex({version, category, answers, trace:Object.keys(answers)});
// Every sequence of questions and answers a shopper can go through.
function finishes(item, options={}) {
  const found=[];
  (function step(state) {
    const question=lab.next(state);
    if (!question) { found.push(lab.finish(state)); return; }
    for (const {id} of question.choices) step(lab.answer(state,question.purpose,id));
  })(lab.start({item,...options}));
  return found;
}
const journeys=[["Sepatu"],["Sepatu",{promoCue:true}],["Buku kuliah"],["Buku kuliah",{promoCue:true}],
  ["iPhone 15",{financing:true}],["iPhone 15",{promoCue:true,knownCurrentShortfall:true,financing:true}],
  ["Tumbler Stanley"],["Tumbler",{promoCue:true}]].flatMap(args=>finishes(...args));

test("saved checks keep the index they were shown with", () => {
  const strong={planning:"prior_plan",urge:"strong"};
  assert.equal(index(strong,"generic",2), 100);
  assert.equal(index({...strong,planning:"new_today"},"generic",2), 100);
  assert.equal(index(strong,"generic",1), 60);
  assert.equal(lab.impulseBreakdown({version:2,category:"generic",answers:strong,trace:Object.keys(strong)}), null);
});

test("the same strong urge scores differently depending on the other answers", () => {
  const calm={first_use:"scheduled",trend_survives:"same_choice",planning:"prior_plan",urge:"strong",alternatives:"compared"};
  const rushed={first_use:"none_yet",trend_survives:"no_longer",planning:"new_today",urge:"strong",alternatives:"none"};
  assert.equal(index(calm,"shoe"), 43);
  assert.equal(index({...calm,planning:"new_today"},"shoe"), 72);
  assert.equal(index(rushed,"shoe"), 100);
  assert.equal(index({...rushed,urge:"quiet"},"shoe"), 57);
  assert.equal(index({...calm,urge:"quiet"},"shoe"), 0);
});

test("no single answer decides the band on any path", () => {
  assert.ok(journeys.length>4000);
  for (const dto of journeys) {
    const score=lab.impulseIndex(dto);
    assert.ok(Number.isInteger(score) && score>=0 && score<=100);
    if (dto.answers.urge==="strong" && !lab.urgentNeed(dto.answers)) assert.ok(score>30, JSON.stringify(dto.answers));
    if (dto.answers.urge==="quiet") assert.ok(score<=60, JSON.stringify(dto.answers));
    const {index:shown,parts}=lab.impulseBreakdown(dto);
    assert.equal(shown,score);
    assert.equal(parts.reduce((sum,part)=>sum+part.points,0),score);
    assert.equal(parts.reduce((sum,part)=>sum+part.maximum,0),100);
  }
});

test("a more impulsive answer never lowers the index", () => {
  const order={planning:["prior_plan","changed_plan","new_today"],urge:["quiet","some","strong"],
    first_use:["scheduled","general","none_yet"],alternatives:["compared","one_seen","none"],
    trend_survives:["same_choice","consider_other","no_longer"],promo_persists:["same_choice","consider_other","no_longer"]};
  for (const dto of journeys) for (const [id,values] of Object.entries(order)) {
    const at=values.indexOf(dto.answers[id]);
    if (at<0 || at===values.length-1) continue;
    const next={...dto,answers:{...dto.answers,[id]:values[at+1]}};
    assert.ok(lab.impulseIndex(next)>=lab.impulseIndex(dto));
  }
});

test("payment and funding answers stay out of the index", () => {
  const base={device_condition:"works",productivity:"preference",planning:"new_today",urge:"some"};
  assert.equal(index({payment:"not_yet",funding:"not_ready",...base},"phone"), index(base,"phone"));
});

test("shoes that broke today are an urgent need, not a high impulse signal", () => {
  const answers={replacement:"needed_now",first_use:"scheduled",trend_survives:"same_choice",planning:"new_today",urge:"strong"};
  assert.equal(index(answers,"shoe"), 0);
  assert.equal(index({...answers,replacement:"has_spare"},"shoe"), 72);
  assert.equal(index({...answers,replacement:"not_replacement"},"shoe"), 72);
  assert.equal(index({...answers,first_use:"none_yet",trend_survives:"no_longer"},"shoe"), 28);
  const {urgent,parts}=lab.impulseBreakdown({version:lab.version,category:"shoe",answers,trace:Object.keys(answers)});
  assert.equal(urgent, true);
  assert.deepEqual(Array.from(parts).filter(part=>part.excused).map(part=>part.key), ["urge","planning"]);
});

test("an urgent need stays low on every path and every item is asked once", () => {
  const urgent=journeys.filter(dto=>lab.urgentNeed(dto.answers));
  assert.ok(urgent.length>100);
  for (const dto of urgent) assert.ok(lab.impulseIndex(dto)<=30, JSON.stringify(dto.answers));
  for (const dto of journeys) {
    assert.equal(dto.trace[0]==="replacement", dto.category!=="phone");
    assert.ok(dto.trace.length<=7);
    assert.ok(["planning","urge"].every(id=>dto.trace.includes(id)));
  }
});
