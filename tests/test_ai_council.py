import asyncio, base64, tempfile, unittest
from pathlib import Path
from app.ai_council.orchestrator import Council
from app.ai_council.storage import CouncilStore
from app.ai_council.attachments import extract_attachment

class CouncilTests(unittest.TestCase):
    def test_mock_mode_has_no_provider_call(self):
        result=asyncio.run(Council().run("اختبار",["mock"],"mock"))
        self.assertEqual(result["scorecard"]["agents_success"],1)
        self.assertIn("محاكاة",result["synthesis"])
    def test_mock_roles_are_distinct(self):
        result=asyncio.run(Council().run("test",["mock","openai"],"mock"))
        self.assertNotEqual(result["agents"][0]["role"],result["agents"][1]["role"])
    def test_rejects_empty_question(self):
        with self.assertRaises(ValueError): asyncio.run(Council().run(" ",["mock"],"mock"))
    def test_rejects_too_many_agents(self):
        with self.assertRaises(ValueError): asyncio.run(Council().run("x",["a","b","c","d","e"],"mock"))
    def test_rejects_duplicate_providers(self):\n        with self.assertRaises(ValueError): asyncio.run(Council().run("x",["mock","mock"],"mock"))\n    def test_session_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            store=CouncilStore(Path(d)/"c.sqlite3")
            sid=store.save("سؤال",{"synthesis":"نتيجة"})
            self.assertEqual(store.get(sid)["messages"][1]["content"],"نتيجة")\n            store.append(sid,"متابعة",{"synthesis":"إجابة المتابعة"})\n            self.assertEqual(len(store.get(sid)["messages"]),4)\n            self.assertEqual(store.get(sid)["messages"][2]["content"],"متابعة")
    def test_text_attachment(self):
        data=base64.b64encode("مرحبا\\nF5R".encode()).decode()
        extracted=extract_attachment({"name":"note.txt","data":data})
        self.assertIn("مرحبا",extracted)
    def test_rejects_unknown_attachment(self):
        data=base64.b64encode(b"abc").decode()
        with self.assertRaises(ValueError): extract_attachment({"name":"file.exe","data":data})
if __name__=="__main__": unittest.main()
