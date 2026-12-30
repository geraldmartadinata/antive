// Enumerate the deployed strategy on synthetic paths; not user outcome validation.
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const root = path.resolve(__dirname, '../../..');
const source = path.join(root, 'design/antive-v2/regret-lab.js');
const sandbox = vm.createContext({window:{}});
vm.runInContext(fs.readFileSync(source,'utf8'), sandbox);
const lab=sandbox.window.AntiveRegretLab;
const sets = new Map();
const orders = new Set();
let decisions=0, multi=0, paths=0, comparable=0;
const deltas = {};
function visit(state) {
  const next = lab.next(state);
  if (!next) {
    const dto=lab.finish(state);
    if (!dto) throw Error('finish failed');
    paths++;
    const key=[...dto.trace].sort().join('|'); sets.set(key,1+(sets.get(key)||0));orders.add(dto.trace.join('|'));
    // Hold all other answers constant; urgent replacements can deliberately neutralize urge.
    const quiet={...dto,answers:{...dto.answers,urge:'quiet'}}, strong={...dto,answers:{...dto.answers,urge:'strong'}};
    const q=lab.impulseIndex(quiet),s=lab.impulseIndex(strong);
    if(q!==null && s!==null) { comparable++; deltas[s-q]=(deltas[s-q]||0)+1; }
    return;
  }
  decisions++;
  if(lab.rank(state).length>1) multi++;
  for(const choice of next.choices) visit(lab.answer(state,next.purpose,choice.id));
}
visit(lab.start({item:'Sepatu'}));
console.log(JSON.stringify({base_commit:execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim(),node:process.version,scenario:'Sepatu; no promo options',terminal_paths:paths,unique_question_sets:[...sets.entries()],unique_orders:orders.size,decision_nodes:decisions,nodes_with_multiple_candidates:multi,multi_candidate_fraction:multi/decisions,controlled_urge_delta_path_count:comparable,controlled_urge_delta_distribution:deltas},null,2));
