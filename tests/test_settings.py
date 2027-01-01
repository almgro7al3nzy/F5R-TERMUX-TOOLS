import tempfile
import unittest
from pathlib import Path
from app.core.config import Settings

class SettingsSecurityTests(unittest.TestCase):
    def test_loopback_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            Settings(root=Path(tmp),host="127.0.0.1").prepare()
    def test_non_loopback_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                Settings(root=Path(tmp),host="0.0.0.0").prepare()

if __name__=="__main__": unittest.main()
