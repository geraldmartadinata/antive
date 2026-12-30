"""Deskew unit checks without network, real receipts, or model substitution in evaluation."""
import math
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image
from io import BytesIO
from antive.ocr import _deskew_angle, _receipt_lines, parse_receipt, read_receipt


def rotated_result(degrees):
    angle=math.radians(degrees);c,s=math.cos(angle),math.sin(angle)
    cells=[('Nama Barang',45,45,140),('Sepatu',500,45,80),('Subtotal',45,95,120),('Rp85.000',500,95,110),('Total Pembayaran',45,130,190),('Rp90.000',500,130,110)]
    boxes=[]
    for _,left,top,width in cells:
        pts=[(left,top),(left+width,top),(left+width,top+20),(left,top+20)]
        boxes.append([(x*c-y*s+80,x*s+y*c+80) for x,y in pts])
    return SimpleNamespace(boxes=np.asarray(boxes),txts=[x[0] for x in cells],scores=[.95]*len(cells))


class OCRDeskewTests(unittest.TestCase):
    def test_parse_rotated_column_receipt(self):
        for angle in (0,-2,2,-5,5,-10,10):
            result=rotated_result(angle)
            with self.subTest(angle=angle):
                self.assertAlmostEqual(math.degrees(_deskew_angle(result.boxes,result.scores)),angle,places=5)
                self.assertEqual(parse_receipt(_receipt_lines(result))['draft']['price'],90_000)
                if abs(angle)>=5:
                    self.assertNotEqual(parse_receipt(_receipt_lines(result,deskew=False))['draft']['price'],90_000)

    def test_display_geometry_is_original_even_when_draft_deskewed(self):
        result=rotated_result(5);before=_receipt_lines(result,deskew=False)
        image=BytesIO();Image.new('RGB',(640,500),'white').save(image,format='PNG')
        with patch('antive.ocr._reader',return_value=lambda *args,**kw:result):
            d=read_receipt(image.getvalue())
        self.assertEqual(d['draft']['price'],90_000)
        for got,line in zip(d['lines'],before,strict=True):
            self.assertEqual(got['bbox'],{'x0':line.x,'x1':line.x+line.width,'y0':line.y-line.height/2,'y1':line.y+line.height/2})

    def test_no_rotation_when_evidence_is_sparse_or_inconsistent(self):
        r=rotated_result(5)
        self.assertEqual(_deskew_angle(r.boxes[:2],r.scores[:2]),0.0)
        b=np.concatenate((r.boxes[:3],rotated_result(-5).boxes[:3]))
        self.assertEqual(_deskew_angle(b,[.95]*6),0.0)
        self.assertEqual(_deskew_angle(r.boxes,[.1]*6),0.0)

if __name__=='__main__': unittest.main()
