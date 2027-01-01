import asyncio
import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.ai_council.attachments import extract_attachment
from app.ai_council.orchestrator import Council
from app.ai_council.providers import LocalOllama
from app.ai_council.storage import CouncilStore


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return self.payload[:size]


class CouncilTests(unittest.TestCase):
    def test_mock_mode_has_no_provider_call(self):
        result = asyncio.run(Council().run("اختبار", ["mock"], "mock"))
        self.assertEqual(result["scorecard"]["agents_success"], 1)
        self.assertIn("محاكاة", result["synthesis"])

    def test_mock_roles_are_distinct(self):
        result = asyncio.run(Council().run("test", ["mock", "openai"], "mock"))
        self.assertNotEqual(result["agents"][0]["role"], result["agents"][1]["role"])

    def test_rejects_empty_question(self):
        with self.assertRaises(ValueError):
            asyncio.run(Council().run(" ", ["mock"], "mock"))

    def test_rejects_too_many_agents(self):
        with self.assertRaises(ValueError):
            asyncio.run(Council().run("x", ["a", "b", "c", "d", "e"], "mock"))

    def test_rejects_duplicate_providers(self):
        with self.assertRaises(ValueError):
            asyncio.run(Council().run("x", ["mock", "mock"], "mock"))

    def test_session_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CouncilStore(Path(directory) / "c.sqlite3")
            session_id = store.save("سؤال", {"synthesis": "نتيجة"})
            self.assertEqual(store.get(session_id)["messages"][1]["content"], "نتيجة")
            store.append(session_id, "متابعة", {"synthesis": "إجابة المتابعة"})
            messages = store.get(session_id)["messages"]
            self.assertEqual(len(messages), 4)
            self.assertEqual(messages[2]["content"], "متابعة")

    def test_text_attachment(self):
        data = base64.b64encode("مرحبا\nF5R".encode()).decode()
        extracted = extract_attachment({"name": "note.txt", "data": data})
        self.assertIn("مرحبا", extracted)

    def test_rejects_unknown_attachment(self):
        data = base64.b64encode(b"abc").decode()
        with self.assertRaises(ValueError):
            extract_attachment({"name": "file.exe", "data": data})

    def test_ollama_detects_a_local_model(self):
        provider = LocalOllama()
        with patch.object(provider, "_tags", return_value=["qwen2.5:0.5b"]):
            self.assertTrue(provider.configured())
            self.assertEqual(provider.model, "qwen2.5:0.5b")

    def test_ollama_runs_local_chat_without_external_proxy(self):
        provider = LocalOllama()
        response = FakeResponse({"message": {"content": "local response"}})
        with patch.object(provider, "_tags", return_value=["qwen2.5:0.5b"]), \
             patch.object(provider, "_open_local", return_value=response) as opened:
            self.assertEqual(provider.complete("hello", "system"), "local response")
            request = opened.call_args.args[0]
            self.assertTrue(request.full_url.startswith("http://127.0.0.1:11434/"))

if __name__ == "__main__":
    unittest.main()
