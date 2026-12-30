/* Audit the actual client algorithm without changing or publishing app behavior.
 * All answers are synthetic; no transaction or psychology predictions.
 */
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const crypto = require("node:crypto");

const root = path.resolve(__dirname, "../../..");
const sourcePath = path.join(root, "design/antive-v2/regret-lab.js");
const source = fs.readFileSync(sourcePath, "utf8");
const marker = "  window.AntiveRegretLab=Object.freeze(";
assert.equal(source.split(marker).length, 2, "audit hook must be unique");
const hook = "  window.audit=Object.freeze({bank,all,primary,likelihood,eligible,scoreFor,H,expectedGain,impulseParts,urgentNeed,MIN,MAX,MIN_GAIN,impulseQuestions});\n";
const sandbox = vm.createContext({window: {}});
vm.runInContext(source.replace(marker, hook + marker), sandbox);
const {AntiveRegretLab:lab,audit:a} = sandbox.window;

const scenarios = [
  ["shoe", {item:"Sepatu"}], ["shoe_promo", {item:"Sepatu",promoCue:true}],
  ["book", {item:"Buku kuliah"}], ["book_promo", {item:"Buku kuliah",promoCue:true}],
  ["phone_finance", {item:"iPhone 15",financing:true}],
  ["phone_full", {item:"iPhone 15",promoCue:true,knownCurrentShortfall:true,financing:true}],
  ["tumbler_brand", {item:"Tumbler Stanley"}], ["tumbler_promo", {item:"Tumbler",promoCue:true}],
];
const responders = ["matched","shifted","uniform"];
const strategies = ["current","fixed","random","full_adaptive"];
const n = 300, seed = 1216;

function randomGenerator(initial) {
  let s = initial >>> 0;
  return () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const average = xs => xs.reduce((sum,x)=>sum+x,0)/xs.length;
function meanCI(xs) {
  const mean=average(xs), variance=xs.reduce((s,x)=>s+(x-mean)**2,0)/(xs.length-1);
  return {mean, ci95:[mean-1.96*Math.sqrt(variance/xs.length),mean+1.96*Math.sqrt(variance/xs.length)], n:xs.length};
}
function choose(weights,rng) {
  let draw=rng()*weights.reduce((s,x)=>s+x,0);
  for(let i=0;i<weights.length-1;i++) {draw-=weights[i]; if(draw<0)return i;}
  return weights.length-1;
}
function possibleAnswer(responder, latent, qid, qix, rng) {
  let w=a.likelihood[qid][latent];
  if(responder==="uniform") w=w.map(()=>1);
  if(responder==="shifted") w=w.map((p,i)=>p*((qix+i+latent)%2?1.25:.75));
  return a.bank[qid].a[choose(w,rng)];
}
function potentialAnswers(responder,rng) {
  const latent=Math.floor(rng()*3);
  return Object.fromEntries(a.all.map((q,i)=>[q,possibleAnswer(responder,latent,q,i,rng)]));
}
const ordered = ids => [...ids].sort((x,y)=>a.all.indexOf(x)-a.all.indexOf(y));
const setKey = trace => ordered(trace).join("|");
const step = (state,q,answer)=>({...state,answers:{...state.answers,[q]:answer},trace:[...state.trace,q]});
const band = x => x<=30?"low":x<=60?"medium":"high";
const pending = state => a.all.filter(q=>a.eligible(state,q));
const mandatory = (state,q)=>a.impulseQuestions.includes(q)||!!a.bank[q].guard;
const gain = (state,q) => a.expectedGain(a.scoreFor(state.answers),q);

function candidates(state,strategy) {
  if(strategy!=="full_adaptive") return lab.rank(state).map(r=>r.purpose);
  if(state.trace.length>=a.MAX) return [];
  let ids=pending(state);
  if(ids.includes("replacement")) return ["replacement"];
  // Full ranking removes priority groups, not guard/impulse completion.
  // Preserve enough slots for mandatory safety and index questions.
  const must=ids.filter(q=>mandatory(state,q));
  if(a.MAX-state.trace.length<=must.length) ids=must;
  return ids;
}
function allowedStop(state,q,strategy,ids) {
  if(state.trace.length<a.MIN||gain(state,q)>=a.MIN_GAIN) return false;
  if(strategy==="full_adaptive") return !ids.some(id=>mandatory(state,id));
  return !a.bank[q].guard && !a.primary[state.category].includes(q)
    && !a.impulseQuestions.includes(q) && q!=="replacement"
    && !(q==="deadline"&&state.facts.promo);
}
function simulate(options,answers,strategy,rng) {
  let state=lab.start(options), decisions=0, multiple=0;
  while(true) {
    let ids=candidates(state,strategy);
    if(!ids.length) break;
    let selected;
    if(strategy==="current") selected=lab.next(state)?.purpose;
    else if(strategy==="fixed") selected=ordered(ids)[0];
    else if(strategy==="random") selected=ids[Math.floor(rng()*ids.length)];
    else {
      ids.sort((x,y)=>gain(state,y)-gain(state,x)||a.all.indexOf(x)-a.all.indexOf(y));
      selected=ids[0];
      // Optional questions may stop, but never displace required ones.
      if(gain(state,selected)<a.MIN_GAIN) {
        const must=ids.filter(id=>mandatory(state,id));
        if(must.length) selected=must[0];
      }
    }
    if(!selected || (strategy!=="current"&&allowedStop(state,selected,strategy,ids))) break;
    decisions++; if(ids.length>1) multiple++;
    state=strategy==="current"?lab.answer(state,selected,answers[selected]):step(state,selected,answers[selected]);
    assert.ok(state);
  }
  const dto={version:lab.version,category:state.category,answers:state.answers,trace:state.trace};
  assert.ok(lab.clean(dto), "comparison produced invalid trace "+JSON.stringify({strategy,dto}));
  assert.ok(a.impulseQuestions.every(q=>Object.hasOwn(state.answers,q)), "missing required impulse question");
  for(const q of a.all.filter(q=>a.bank[q].guard)) {
    if((q==="funding"&&state.facts.gap)||(q==="payment"&&state.facts.financing)) assert.ok(Object.hasOwn(state.answers,q), "missing guard");
  }
  if(strategy==="current") assert.ok(lab.finish(state), "production path failed to finish");
  return {state,count:state.trace.length,entropy:a.H(a.scoreFor(state.answers)),set:setKey(state.trace),
    index:lab.impulseIndex(dto),decisions,multiple};
}
function fullReference(options,answers) {
  let state=lab.start(options);
  // Same dependency/exclusivity constraints, but no question budget.
  while(true) {
    const ids=pending(state);
    if(!ids.length)return state;
    const q=ids.includes("replacement")?"replacement":ids[0];
    state=step(state,q,answers[q]);
    assert.ok(state.trace.length<=a.all.length);
  }
}
// Identical to application's scoring except that the reference may exceed its
// persisted DTO MAX; also accepts one perturbed component weight.
function indexFor(state,weights=Object.fromEntries(a.impulseParts.map(p=>[p.key,p.weight]))) {
  const urgent=a.urgentNeed(state.answers), parts=[];
  for(const part of a.impulseParts) {
    const ids=state.trace.filter(id=>Object.hasOwn(part.levels,id));
    if(!ids.length||weights[part.key]===0)continue;
    const level=urgent&&a.impulseQuestions.includes(part.key)?0:
      ids.reduce((sum,id)=>sum+part.levels[id][state.answers[id]],0)/(2*ids.length);
    parts.push({key:part.key,weight:weights[part.key],level});
  }
  const total=parts.reduce((sum,p)=>sum+p.weight,0);
  return parts.reduce((sum,p)=>sum+Math.round(Math.round(100*p.weight/total)*p.level),0);
}

function summarize(rows) {
  const sets=new Set(rows.map(r=>r.set));
  return {n:rows.length,questions:meanCI(rows.map(r=>r.count)),
    entropy_bits:meanCI(rows.map(r=>r.entropy)),mae_index:meanCI(rows.map(r=>r.absError)),
    unique_question_sets:sets.size,
    questions_multiple_candidate_pct:100*rows.reduce((s,r)=>s+r.multiple,0)/rows.reduce((s,r)=>s+r.decisions,0),
    percent_diff_set_vs_current:100*average(rows.map(r=>r.diffSet?1:0))};
}
const cells=[], samples=[];
for(let ix=0;ix<scenarios.length;ix++) {
  const [scenario, options]=scenarios[ix];
  for(let ri=0;ri<responders.length;ri++) {
    const responder=responders[ri], rng=randomGenerator(seed+10007*ix+1109*ri);
    const byStrategy=Object.fromEntries(strategies.map(s=>[s,[]]));
    const savings=[], currentMAE=[];
    for(let i=0;i<n;i++){
      const ans=potentialAnswers(responder,rng);
      const reference=fullReference(options,ans);
      const refIndex=indexFor(reference);
      const records=Object.fromEntries(strategies.map((s,j)=>[s,simulate(options,ans,s,randomGenerator(seed+1000003*ix+10007*ri+17*i+j))]));
      for(const s of strategies){
        const r=records[s];
        assert.equal(indexFor(r.state),r.index,"audit scoring must match production on every allowed DTO");
        byStrategy[s].push({...r,absError:Math.abs(r.index-refIndex),diffSet:r.set!==records.current.set});
        samples.push({scenario,responder,strategy:s,sample:i,questions:r.count,entropy:r.entropy,
          index:r.index,reference_index:refIndex,absolute_error:Math.abs(r.index-refIndex),question_set:r.set,
          multiple_decisions:r.multiple,decisions:r.decisions,different_set:r.set!==records.current.set?1:0});
      }
      savings.push(records.fixed.count-records.current.count); currentMAE.push(Math.abs(records.current.index-refIndex));
    }
    const saving=meanCI(savings), mae=meanCI(currentMAE);
    cells.push({scenario,responder,comparison:Object.fromEntries(strategies.map(s=>[s,summarize(byStrategy[s])])),
      current_vs_fixed:{questions_saved:saving,index_mae:mae,
        efficiency_gate:saving.mean>=1&&mae.mean<=5}});
  }
}

const weights=Object.fromEntries(a.impulseParts.map(p=>[p.key,p.weight]));
const variants=Object.keys(weights).flatMap(key=>[-1,1].map(delta=>[key,delta]));
let exactPaths=0;
const sensitivity=variants.map(([key,delta])=>({key,delta,changed:0,total:0}));
const enumeration=[];
for(const [scenario,options] of scenarios){
  let paths=0,multi=0,decisionNodes=0;
  const signatures=new Set();
  const scenariosensitivity=variants.map(([key,delta])=>({key,delta,changed:0,total:0}));
  function visit(state) {
    const q=lab.next(state);
    if(!q) {
      const dto=lab.finish(state);
      assert.ok(dto);
      paths++;exactPaths++;signatures.add(setKey(state.trace));
      const original=lab.impulseIndex(dto);
      assert.equal(indexFor(state),original);
      for(let i=0;i<variants.length;i++){
        const [key,delta]=variants[i];
        const score=indexFor(state,{...weights,[key]:weights[key]+delta});
        const changed=band(original)!==band(score)?1:0;
        for(const record of [sensitivity[i],scenariosensitivity[i]]) {record.total++;record.changed+=changed;}
      }
      return;
    }
    decisionNodes++;if(lab.rank(state).length>1)multi++;
    for(const choice of q.choices)visit(lab.answer(state,q.purpose,choice.id));
  }
  visit(lab.start(options));
  enumeration.push({scenario,paths,unique_question_sets:signatures.size,decision_nodes:decisionNodes,
    multiple_candidate_nodes:multi,percent_multiple_nodes:100*multi/decisionNodes,
    sensitivity:scenariosensitivity.map(r=>({...r,percent_changed:100*r.changed/r.total}))});
}
const aggregate=[];
for(const responder of responders)for(const strategy of strategies){
  const rows=samples.filter(r=>r.responder===responder&&r.strategy===strategy);
  const fixed=samples.filter(r=>r.responder===responder&&r.strategy==="fixed");
  assert.equal(rows.length,fixed.length);
  aggregate.push({responder,strategy,n:rows.length,
    questions:meanCI(rows.map(r=>r.questions)),entropy_bits:meanCI(rows.map(r=>r.entropy)),
    mae_index:meanCI(rows.map(r=>r.absolute_error)),
    percent_diff_set_vs_current:100*average(rows.map(r=>r.different_set)),
    percent_multiple_candidate_decisions:100*rows.reduce((x,r)=>x+r.multiple_decisions,0)/rows.reduce((x,r)=>x+r.decisions,0),
    questions_saved_vs_fixed:meanCI(rows.map((r,i)=>fixed[i].questions-r.questions))});
}
const report={schema:1,seed,n_per_scenario_responder:n,source_sha256:crypto.createHash("sha256").update(source).digest("hex"),
  samples:samples.length,cells,aggregate,all_current_efficiency_gates_pass:cells.every(c=>c.current_vs_fixed.efficiency_gate),
  exhaustive_current_paths:exactPaths,enumeration,
  sensitivity:sensitivity.map(r=>({...r,percent_changed:100*r.changed/r.total})),
  scope:"authored synthetic responses; descriptive simulation, not user validation"};
const out=process.argv[2] ? path.resolve(process.argv[2]):__dirname;
fs.mkdirSync(out,{recursive:true});
fs.writeFileSync(path.join(out,"results.json"),JSON.stringify(report,null,2)+"\n");
const columns=Object.keys(samples[0]);
fs.writeFileSync(path.join(out,"sessions.csv"),columns.join(",")+"\n"+samples.map(r=>columns.map(k=>r[k]).join(",")).join("\n")+"\n");
const graphColumns=["responder","strategy","n","questions_mean","questions_ci_low","questions_ci_high",
 "entropy_mean","entropy_ci_low","entropy_ci_high","mae_mean","mae_ci_low","mae_ci_high","different_question_set_pct",
 "multi_candidate_pct","questions_saved_vs_fixed","saved_ci_low","saved_ci_high"];
const graphRows=aggregate.map(r=>[r.responder,r.strategy,r.n,r.questions.mean,...r.questions.ci95,
 r.entropy_bits.mean,...r.entropy_bits.ci95,r.mae_index.mean,...r.mae_index.ci95,r.percent_diff_set_vs_current,
 r.percent_multiple_candidate_decisions,r.questions_saved_vs_fixed.mean,...r.questions_saved_vs_fixed.ci95]);
fs.writeFileSync(path.join(out,"summary.csv"),graphColumns.join(",")+"\n"+graphRows.map(r=>r.join(",")).join("\n")+"\n");
fs.writeFileSync(path.join(out,"sensitivity.csv"),["key,delta,changed,total,percent_changed",...report.sensitivity.map(r=>[r.key,r.delta,r.changed,r.total,r.percent_changed].join(","))].join("\n")+"\n");
console.log(JSON.stringify({sessions:samples.length,exhaustive:exactPaths,efficiency_gate:report.all_current_efficiency_gates_pass,
  shoe:enumeration[0],sensitivity:report.sensitivity},null,2));
