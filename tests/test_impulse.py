import unittest

from antive.impulse import ReasonError, check_reason, clean_reflection


class ImpulseRules(unittest.TestCase):
    def test_reasons(self):
        check_reason({"code": "needed_soon", "note": "Laptop dipakai untuk ujian minggu depan"}, None)
        for bad in (None, {"code": "just_want", "note": "pengen banget soalnya lucu"},
                    {"code": "broken", "note": "rusak"}, {"code": "unknown", "note": "alasan yang cukup panjang ya"}):
            with self.assertRaises(ReasonError):
                check_reason(bad, None)
        with self.assertRaises(ReasonError):
            check_reason({"code": "planned", "note": "Sudah menabung sejak bulan lalu"}, {"planned": 1})

    def test_clean_reflection(self):
        self.assertIsNone(clean_reflection(None))
        self.assertEqual(clean_reflection({"mood": "bored", "band": "pause", "planned": 2, "x": 1}),
                         {"mood": "bored", "band": "pause", "planned": 2})
        self.assertIsNone(clean_reflection({"mood": "angry", "planned": 9, "band": "high"}))


if __name__ == "__main__":
    unittest.main()
