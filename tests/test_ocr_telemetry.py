"""Verify telemetry default before actual lazy OCR dependencies load.

Run the real dependency probe inside the caller's no-egress test namespace.
Each entrypoint is imported in a fresh subprocess with the variable absent.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
ACTUAL_IMPORT_PROBE = """
import importlib
import importlib.abc
import json
import os
import sys

assert "ORT_DISABLE_TELEMETRY" not in os.environ
assert "rapidocr" not in sys.modules and "onnxruntime" not in sys.modules
seen = {}
class Observe(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in ("rapidocr", "onnxruntime"):
            value = os.environ.get("ORT_DISABLE_TELEMETRY")
            assert value == "1", (fullname, value)
            seen[fullname] = value
        return None

sys.meta_path.insert(0, Observe())
entry = importlib.import_module(sys.argv[1])
assert os.environ.get("ORT_DISABLE_TELEMETRY") == "1"
assert "rapidocr" not in sys.modules and "onnxruntime" not in sys.modules
from antive import ocr
# RapidOCR 3.10.1 loads the ONNX engine only on the first actual read, not
# on construction. Generate an obviously fictional PNG in memory to reach
# that lazy import through the same direct/HTTP path the app uses.
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
image = Image.new("RGB", (480, 200), "white")
draw = ImageDraw.Draw(image)
font = ImageFont.load_default(size=28)
draw.text((20, 25), "CONTOH FIKTIF", fill="black", font=font)
draw.text((20, 100), "Total Rp10000", fill="black", font=font)
buffer = BytesIO()
image.save(buffer, format="PNG")
if sys.argv[1] == "antive.ocr":
    report = ocr.read_receipt(buffer.getvalue())
else:
    from fastapi.testclient import TestClient
    with TestClient(entry.app) as client:
        response = client.post("/api/ocr/parse", content=buffer.getvalue(),
            headers={"content-type":"image/png", "x-antive-ocr-consent":"1"})
    assert response.status_code == 200, response.status_code
    assert response.headers["cache-control"] == "no-store"
    report = response.json()
assert report["engine"] == "antive_engine"
assert set(seen) == {"rapidocr", "onnxruntime"}, seen
assert all(x in sys.modules for x in seen)
print(json.dumps({"entry":sys.argv[1], "before_actual_import":seen}))
"""


class TelemetryImportOrder(unittest.TestCase):
    def fresh(self, script, *args, default_value=None):
        env = dict(os.environ, ANTIVE_DB=":memory:", OMP_NUM_THREADS="2",
                   OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
        env.pop("ORT_DISABLE_TELEMETRY", None)
        if default_value is not None:
            env["ORT_DISABLE_TELEMETRY"] = default_value
        r = subprocess.run([sys.executable, "-B", "-c", script, *args], cwd=ROOT,
                           env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        return r.stdout

    def test_default_set_when_ocr_module_imports_without_dependency(self):
        self.fresh("import os,sys; import antive.ocr; assert os.environ['ORT_DISABLE_TELEMETRY']=='1'; "
                   "assert 'rapidocr' not in sys.modules and 'onnxruntime' not in sys.modules")

    def test_explicit_environment_setting_is_preserved(self):
        self.fresh("import os; import antive.ocr; assert os.environ['ORT_DISABLE_TELEMETRY']=='0'",
                   default_value="0")

    @unittest.skipUnless(importlib.util.find_spec("rapidocr") and importlib.util.find_spec("onnxruntime"),
                         "Optional runtime dependencies are not installed")
    def test_actual_dependency_imports_after_default_on_every_entrypoint(self):
        for route in ("antive.ocr", "app", "backend.main", "antive.ai.local"):
            with self.subTest(route=route):
                out = self.fresh(ACTUAL_IMPORT_PROBE, route)
                proof = json.loads(out.splitlines()[-1])
                self.assertEqual(proof, {"entry":route, "before_actual_import":{
                    "rapidocr":"1","onnxruntime":"1"}})


if __name__ == "__main__":
    unittest.main()
