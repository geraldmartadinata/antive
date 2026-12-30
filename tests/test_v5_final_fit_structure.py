"""Final schema structural test; no model/vectorizer/calibration fit."""
import unittest
from research.v5.src import train as core,final_fit
from research.v5.src.calibration import validate_final_oof
class FinalStructure(unittest.TestCase):
 def test_final_plan_and_synthetic_row_schema(self):
  rows=[dict(id=f'{label}-{i}-{j}',family_id=f'{label}-{i}',label=label,split='train')
        for label in core.LABELS for i in range(25) for j in range(2)]
  plan=final_fit.make_final_plan(rows);ph=core.digest(core.json_bytes(plan));by={r['id']:r for r in rows};oof=[]
  for p in plan['folds']:
   vals=core.rows_for(p['eval_ids'],by)
   out=core.oof_rows(vals,[[1,2,3]]*len(vals),'L1',None,p['fold'],'final_oof','L1-C2',ph,p)
   final_fit.verify_rows(out,p,'L1',2.,ph,by);oof.extend(out)
  clean,config,system=validate_final_oof(oof,plan,ph)
  self.assertEqual((len(clean),config,system),(len(rows),'L1-C2','L1'))
if __name__=='__main__':unittest.main()
