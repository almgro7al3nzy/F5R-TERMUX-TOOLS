import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.modules.proxy_manager import ProxyManager


class ProxyManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.manager = ProxyManager(Path(self.temp.name))

    def tearDown(self):
        for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
            if os.environ.get(key) == "http://127.0.0.1:8123":
                os.environ.pop(key, None)
        self.temp.cleanup()

    def test_validates_http_proxy(self):
        self.assertEqual(
            self.manager._valid_proxy("127.0.0.1:8080"),
            "http://127.0.0.1:8080",
        )

    def test_rejects_credentials_and_unsupported_schemes(self):
        with self.assertRaises(ValueError):
            self.manager._valid_proxy("http://user:pass@127.0.0.1:8080")
        with self.assertRaises(ValueError):
            self.manager._valid_proxy("socks5://127.0.0.1:1080")

    def test_manual_proxy_is_process_scoped(self):
        status = self.manager.update({
            "enabled": True,
            "proxy_url": "http://127.0.0.1:8123",
            "auto_start_psiphon": False,
        })
        self.assertEqual(status["proxy_url"], "http://127.0.0.1:8123")
        self.assertEqual(os.environ.get("HTTPS_PROXY"), "http://127.0.0.1:8123")
        self.assertIn("F5R process only", status["scope"])

    def test_settings_persist(self):
        self.manager.update({
            "enabled": True,
            "proxy_url": "http://127.0.0.1:8123",
            "auto_start_psiphon": False,
        })
        restored = ProxyManager(Path(self.temp.name))
        self.assertTrue(restored.config["enabled"])
        self.assertEqual(restored.config["proxy_url"], "http://127.0.0.1:8123")

    def test_inactive_proxy_is_not_used(self):
        self.manager.update({"enabled": False, "proxy_url": "http://127.0.0.1:8123"})
        self.assertEqual(self.manager._active_proxy(), "")


if __name__ == "__main__":
    unittest.main()
