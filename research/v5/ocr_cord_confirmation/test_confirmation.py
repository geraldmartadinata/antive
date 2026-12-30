import unittest,numpy as np
from .dataset import sample_order
from .summarize_confirmation import aggregate,wilson
class ConfirmationTests(unittest.TestCase):
    def test_sample(self):
        x=sample_order();self.assertEqual(len(x),300);self.assertEqual(len(set(x)),300)
    def test_identical(self):
        x=np.tile([0,1,2,0,1],(3,1));r=aggregate(x,x)
        self.assertEqual(r["conditions"]["pooled"]["correct_delta"]["ci95"],[0.,0.]);self.assertFalse(r["numeric_pass"])
    def test_all_improve(self):
        x=np.ones((4,5),dtype=int);y=np.zeros((4,5),dtype=int);r=aggregate(x,y)
        self.assertEqual(r["conditions"]["pooled"]["correct_delta"]["ci95"],[1.,1.]);self.assertTrue(r["numeric_pass"])
        self.assertEqual(r["conditions"]["pooled"]["paired_transition"]["empty"]["correct"],20)
    def test_no_fills(self):
        x=np.ones((2,5),dtype=int);r=aggregate(x,x);self.assertIsNone(r["candidate_filled_precision"]);self.assertFalse(r["numeric_gates"]["candidate_filled_precision_ge_090"])
    def test_wrong_gate(self):
        x=np.ones((3,5),dtype=int);y=np.zeros((3,5),dtype=int);y[:,4]=2;r=aggregate(x,y);self.assertFalse(r["numeric_gates"]["pooled_wrong_delta_upper_le_002"])
    def test_wilson(self):
        lo,hi=wilson(0,10);self.assertEqual(lo,0.);self.assertGreater(hi,0.)
