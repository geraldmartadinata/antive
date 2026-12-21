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

test("new regret exercises score urge and older answers retain their original index", () => {
  const dto = {version:lab.version, category:"generic",
    answers:{planning:"prior_plan",urge:"strong"}, trace:["planning","urge"]};
  assert.equal(lab.impulseIndex(dto), 100);
  assert.equal(lab.impulseIndex({...dto, answers:{...dto.answers,planning:"new_today"}}), 100);
  assert.equal(lab.impulseIndex({...dto,version:1}), 60);
});
