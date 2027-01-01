import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import RLock


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = RLock()

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    @contextmanager
    def _connection(self):
        db = self.connect()
        try:
            with db:
                yield db
        finally:
            db.close()

    def initialize(self):
        with self.lock, self._connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, path TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
            db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, level TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")

    def add_event(self, message, level="INFO"):
        with self.lock, self._connection() as db:
            db.execute("INSERT INTO events(level,message) VALUES(?,?)", (level[:12], message[:500]))

    def list_projects(self):
        with self.lock, self._connection() as db:
            return [dict(row) for row in db.execute("SELECT id,name,path,created_at FROM projects ORDER BY id DESC")]

    def add_project(self, name, path):
        with self.lock, self._connection() as db:
            cursor = db.execute("INSERT INTO projects(name,path) VALUES(?,?)", (name, path))
            return cursor.lastrowid

    def list_events(self, limit=10):
        with self.lock, self._connection() as db:
            bounded = max(1, min(int(limit), 50))
            return [dict(row) for row in db.execute(
                "SELECT level,message,created_at FROM events ORDER BY id DESC LIMIT ?", (bounded,)
            )]
