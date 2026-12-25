"""Exercise publication without rerunning cleaning or touching existing artifacts."""
from pathlib import Path
import os
import runpy
import sys
import tempfile
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from check_file_accessibility import OUT, validate

publish = runpy.run_path(str(ROOT / "src/02_run_cleaning_pipeline.py"))["publish"]


class PublicationTest(unittest.TestCase):
    def test_inventory_formats(self):
        from check_file_accessibility import INVENTORY, REPORTS
        paths = [OUT / "inventory" / (table+ext) for table in INVENTORY
                 for ext in (".parquet","_preview.csv")]
        paths += [OUT / "reports" / name for name in REPORTS
                  if name.startswith(("inventory_","redistribution_"))]
        validate(paths)

    def test_private_stage(self):
        target = OUT / f"{uuid4().hex}.md"
        with tempfile.TemporaryDirectory(dir=OUT) as folder:
            source = Path(folder) / "probe.md"
            source.write_bytes(b"# Publication probe")
            if os.name == "nt" and sys.version_info >= (3, 13):
                with self.assertRaisesRegex(RuntimeError, "permission risk"):
                    validate([source])
            try:
                publish(source, target)
                self.assertEqual(target.read_bytes(), source.read_bytes())
                validate([target])
            finally:
                target.unlink(missing_ok=True)

    def test_missing(self):
        with self.assertRaisesRegex(RuntimeError, "missing"):
            validate([OUT / f"{uuid4().hex}.parquet"])


if __name__ == "__main__":
    unittest.main()
