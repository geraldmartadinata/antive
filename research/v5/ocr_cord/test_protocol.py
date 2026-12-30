"""Static tests against fabricated input only. No CORD test file or model inference."""
import io,json,unittest
from PIL import Image
from .common import CONDITIONS,gold_total,normalize_idr,transform
from .summarize import wilson


class FrozenProtocolTest(unittest.TestCase):
    def test_gold(self):
        for raw,expected in (
            ("Rp. 12.345",12345),("IDR 12,345",12345),("12.345,00",12345),
            ("12,345.00",12345),("12.345",12345),("12345.00",12345),("0",0),
        ):
            self.assertEqual(normalize_idr(raw),(expected,None))
        for raw in (None,"","USD 12",12.5,["1","2"],"11,2","1.23.000","123.45","-20","1 200","1000000000001"):
            self.assertIsNone(normalize_idr(raw)[0])
        self.assertEqual(gold_total(json.dumps({"gt_parse":{"total":{"cashprice":"10.000"}}})),(None,"missing"))
        self.assertEqual(gold_total('{"gt_parse":{"total":{"total_price":"10","total_price":"12"}}}'),(None,"invalid_annotation"))
        self.assertEqual(gold_total('{"gt_parse":{"total":{"total_price":NaN}}}'),(None,"invalid_annotation"))

    def test_image_variants_deterministic(self):
        f=io.BytesIO(); Image.new("RGB",(200,300),"white").save(f,format="PNG")
        raw=f.getvalue()
        self.assertEqual(transform(raw,"original",5),(raw,"image/png"))
        for condition in CONDITIONS:
            self.assertEqual(transform(raw,condition,5),transform(raw,condition,5))
        image=Image.open(io.BytesIO(transform(raw,"resolution_40",5)[0]))
        self.assertEqual(image.size,(80,120))
        tilt=Image.open(io.BytesIO(transform(raw,"tilt_plus5",5)[0]))
        self.assertTrue(tilt.width>200 and tilt.height>300)
        self.assertNotEqual(transform(raw,"photo_sim",5)[0],transform(raw,"photo_sim",6)[0])

    def test_wilson(self):
        interval=wilson(0,40)
        self.assertAlmostEqual(interval[1],.0876,places=3)
        self.assertIsNone(wilson(0,0))


if __name__=="__main__":
    unittest.main()
