import asyncio, tempfile, unittest
from pathlib import Path
from app.ai_council.orchestrator import Council
from app.ai_council.storage import CouncilStore

class CouncilTests(unittest.TestCase):
    def test_mock_mode_has_no_provider_call(self):
        result=asyncio.run(Council().run("اختبار",["mock"],"mock"))
        self.assertEqual(result["scorecard"]["agents_success"],1)
        self.assertIn("محاكاة",result["synthesis"])
    def test_rejects_empty_question(self):
        with self.assertRaises(ValueError): asyncio.run(Council().run(" ",["mock"],"mock"))
    def test_rejects_too_many_agents(self):
        with self.assertRaises(ValueError): asyncio.run(Council().run("x",["a","b","c","d","e"],"mock"))
    def test_session_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            store=CouncilStore(Path(d)/"c.sqlite3")
            sid=store.save("سؤال",{"synthesis":"نتيجة"})
            self.assertEqual(store.get(sid)["messages"][1]["content"],"نتيجة")
if __name__=="__main__": unittest.main()
