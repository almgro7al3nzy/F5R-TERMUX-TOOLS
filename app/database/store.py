import sqlite3
from pathlib import Path
from threading import RLock

class Store:
    def __init__(self, path: Path):
        self.path = path
        self.lock = RLock()

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def initialize(self):
        with self.lock, self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, path TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
            db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, level TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")

    def add_event(self, message, level="INFO"):
        with self.lock, self.connect() as db:
            db.execute("INSERT INTO events(level,message) VALUES(?,?)", (level[:12], message[:500]))

    def list_projects(self):
        with self.lock, self.connect() as db:
            return [dict(r) for r in db.execute("SELECT id,name,path,created_at FROM projects ORDER BY id DESC")]

    def add_project(self, name, path):
        with self.lock, self.connect() as db:
            cur = db.execute("INSERT INTO projects(name,path) VALUES(?,?)", (name,path))
            return cur.lastrowid

    def list_events(self, limit=10):
        with self.lock, self.connect() as db:
            return [dict(r) for r in db.execute("SELECT level,message,created_at FROM events ORDER BY id DESC LIMIT ?", (max(1,min(limit,50)),))]
