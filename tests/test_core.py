import tempfile
import unittest
from pathlib import Path
from app.database.store import Store
from app.modules.projects import ProjectManager

class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.store=Store(self.root/"test.sqlite3")
        self.store.initialize()
        self.manager=ProjectManager(self.root/"workspace",self.store)
    def tearDown(self): self.tmp.cleanup()
    def test_create(self):
        p=self.manager.create("Demo Project")
        self.assertTrue((Path(p["path"])/"src").is_dir())
        self.assertEqual(len(self.store.list_projects()),1)
    def test_traversal_rejected(self):
        with self.assertRaises(ValueError): self.manager.create("../outside")
    def test_duplicate_rejected(self):
        self.manager.create("Demo")
        with self.assertRaises(FileExistsError): self.manager.create("Demo")

if __name__=="__main__": unittest.main()
