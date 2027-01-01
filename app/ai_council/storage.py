import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path


class CouncilStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.init()

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    @contextmanager
    def _connection(self):
        connection = self.connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def init(self):
        with self._connection() as connection:
            connection.execute("CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,title TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,updated_at TEXT DEFAULT CURRENT_TIMESTAMP)")
            connection.execute("CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,session_id TEXT NOT NULL,role TEXT NOT NULL,content TEXT NOT NULL,metadata TEXT NOT NULL DEFAULT '{}',created_at TEXT DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE)")

    def _append(self, connection, session_id, question, result):
        connection.execute(
            "INSERT INTO messages(id,session_id,role,content) VALUES(?,?,?,?)",
            (str(uuid.uuid4()), session_id, "user", question),
        )
        connection.execute(
            "INSERT INTO messages(id,session_id,role,content,metadata) VALUES(?,?,?,?,?)",
            (str(uuid.uuid4()), session_id, "assistant", result["synthesis"],
             json.dumps(result, ensure_ascii=False)),
        )
        connection.execute("UPDATE sessions SET updated_at=CURRENT_TIMESTAMP WHERE id=?", (session_id,))

    def save(self, question, result):
        session_id = str(uuid.uuid4())
        with self._connection() as connection:
            connection.execute("INSERT INTO sessions(id,title) VALUES(?,?)", (session_id, question[:90]))
            self._append(connection, session_id, question, result)
        return session_id

    def append(self, session_id, question, result):
        with self._connection() as connection:
            exists = connection.execute("SELECT 1 FROM sessions WHERE id=?", (session_id,)).fetchone()
            if not exists:
                raise ValueError("Session not found")
            self._append(connection, session_id, question, result)
        return session_id

    def list(self):
        with self._connection() as connection:
            return [dict(row) for row in connection.execute(
                "SELECT id,title,created_at,updated_at FROM sessions ORDER BY updated_at DESC LIMIT 100"
            )]

    def get(self, session_id):
        with self._connection() as connection:
            session = connection.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
            if not session:
                return None
            messages = connection.execute(
                "SELECT role,content,metadata,created_at FROM messages WHERE session_id=? ORDER BY rowid",
                (session_id,),
            )
            return {"session": dict(session), "messages": [dict(row) for row in messages]}
