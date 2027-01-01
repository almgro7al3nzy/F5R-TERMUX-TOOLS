import logging
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from app.core.error_logging import configure_error_logging, diagnose_error, recent_errors, redact_secrets


class ErrorLoggingTests(unittest.TestCase):
    def test_redacts_common_credentials(self):
        value = "api_key=abc123 Bearer token-value password:secret sk-12345678901234567890"
        result = redact_secrets(value)
        self.assertNotIn("abc123", result)
        self.assertNotIn("token-value", result)
        self.assertNotIn("secret", result)
        self.assertNotIn("sk-12345678901234567890", result)

    def test_reads_project_error_log_and_hides_secrets(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "error.log"
            path.write_text(
                "2027-01-01 10:00:00 ERROR app: Failed request api_key=private123\n"
                "2027-01-01 10:01:00 INFO app: normal event\n",
                encoding="utf-8",
            )
            result = recent_errors(Path(temp), limit=5)
            self.assertEqual(result["count"], 1)
            self.assertEqual(len(result["recent"]), 1)
            self.assertNotIn("private123", result["recent"][0]["message"])
            self.assertIn("diagnosis", result["recent"][0])

    def test_error_log_gets_local_non_executing_diagnosis(self):
        result = diagnose_error("OSError: [Errno 98] Address already in use")
        self.assertIn("ar", result)
        self.assertIn("F5R_PORT=8766", result["en"])
        self.assertIn("مستخدم", result["ar"])

    def test_limit_is_bounded(self):
        with tempfile.TemporaryDirectory() as temp:
            Path(temp, "error.log").write_text("", encoding="utf-8")
            self.assertEqual(recent_errors(Path(temp), limit=1000)["recent"], [])

    def test_config_writes_rotating_error_file(self):
        root = logging.getLogger()
        previous_handlers = list(root.handlers)
        previous_level = root.level
        previous_hook = sys.excepthook
        previous_thread_hook = getattr(threading, "excepthook", None)
        try:
            with tempfile.TemporaryDirectory() as temp:
                configure_error_logging(Path(temp))
                configure_error_logging(Path(temp))
                managed = [handler for handler in root.handlers
                           if getattr(handler, "_f5r_f5r_log", False)
                           or getattr(handler, "_f5r_error_log", False)]
                self.assertEqual(len(managed), 2)
                logging.getLogger("f5r.test").error("password=do-not-store")
                for handler in root.handlers:
                    if getattr(handler, "_f5r_error_log", False):
                        handler.flush()
                data = Path(temp, "error.log").read_text(encoding="utf-8")
                self.assertIn("[REDACTED]", data)
                self.assertNotIn("do-not-store", data)
                logging.getLogger("f5r.test").error("R" * 1_000_100)
                for handler in root.handlers:
                    if getattr(handler, "_f5r_error_log", False):
                        handler.flush()
                self.assertTrue(Path(temp, "error.log.1").exists())
        finally:
            for handler in list(root.handlers):
                if handler not in previous_handlers and (
                    getattr(handler, "_f5r_f5r_log", False)
                    or getattr(handler, "_f5r_error_log", False)
                ):
                    root.removeHandler(handler)
                    handler.close()
            root.setLevel(previous_level)
            sys.excepthook = previous_hook
            if previous_thread_hook is not None:
                threading.excepthook = previous_thread_hook


if __name__ == "__main__":
    unittest.main()
