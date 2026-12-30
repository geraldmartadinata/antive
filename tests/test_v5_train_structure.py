"""Pre-G1 structure tests. No vectorizer, classifier or calibration fit."""
import json
import unittest
from pathlib import Path
import numpy as np
from research.v5.src import train


class TrainingStructure(unittest.TestCase):
    def test_config_mirrors_source(self):
        cfg=json.loads((Path(__file__).resolve().parents[1]/'research/v5/configs/training.json').read_text())
        self.assertEqual(tuple(cfg['c_grid']),train.C_GRID)
        self.assertEqual(tuple(cfg['labels']),train.LABELS)
        self.assertEqual(tuple(cfg['scales']),train.SCALES)
        self.assertEqual(cfg['cost_matrix_label_order'],train.COST.tolist())
        self.assertEqual(cfg['systems'],{k:[method,list(blocks)] for k,(method,blocks) in train.SYSTEMS.items()})

    def test_ties_and_cost_orientation(self):
        self.assertEqual(train.argmax([[1.,1.,1.],[0.,1.,1.],[0.,2.,1.]]).tolist(),[0,2,1])
        self.assertEqual(train.metrics(['clarify','expense','purchase'],['expense','purchase','expense'])['mean_cost'],23/3)
        p=train.softmax([[1000.,999.,998.],[-1000.,0.,1000.]])
        self.assertTrue(np.allclose(p.sum(axis=1),1))
        self.assertEqual(train.threshold_predictions([[.1,.54,.36],[.1,.2,.7]]).tolist(),[0,2])

    def test_split_only_structure(self):
        rows=[dict(id=f'{label}-{i}-{j}',family_id=f'{label}-{i}',label=label,split='train')
              for label in train.LABELS for i in range(25) for j in range(2)]
        plan=train.make_fold_plan(rows)
        self.assertEqual(len(plan['outer']),5)
        self.assertEqual(len({id for x in plan['outer'] for id in x['eval_ids']}),len(rows))
        for x in plan['outer']:
            self.assertFalse(set(x['train_families'])&set(x['eval_families']))
            self.assertEqual(len(x['inner']),3)
            for q in x['inner']:
                self.assertTrue(set(q['train_ids'])|set(q['eval_ids'])==set(x['train_ids']))

    def test_portable_empty_blocks_inference_no_fit(self):
        p={'intercept':[1,0,-1],'blocks':[{'vocab':{}}]*5}
        self.assertEqual(train.portable_logits('sebuah contoh fiktif',p),[1,0,-1])


if __name__=='__main__':
    unittest.main()
