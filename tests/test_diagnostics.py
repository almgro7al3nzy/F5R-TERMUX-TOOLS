import tempfile
import unittest
from pathlib import Path

from app.modules.diagnostics import collect_diagnostics


class DiagnosticsTests(unittest.TestCase):
    def test_reports_runtime_and_termux_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            result = collect_diagnostics(Path(temp))
            self.assertTrue(result["workspace_exists"])
            self.assertIn("is_android", result)
            self.assertIn("is_termux", result)
            self.assertIn("shared_storage_available", result)
            self.assertTrue(result["read_only"])
            self.assertGreater(result["disk_total_bytes"], 0)


if __name__ == "__main__":
    unittest.main()
