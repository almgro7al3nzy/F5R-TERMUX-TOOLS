import sqlite3,json,uuid
from pathlib import Path
class CouncilStore:
    def __init__(self,path): self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True); self.init()
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10); c.row_factory=sqlite3.Row; c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA foreign_keys=ON"); return c
    def init(self):
        with self.connect() as c:
            c.execute("CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,title TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,updated_at TEXT DEFAULT CURRENT_TIMESTAMP)")
            c.execute("CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,session_id TEXT NOT NULL,role TEXT NOT NULL,content TEXT NOT NULL,metadata TEXT NOT NULL DEFAULT '{}',created_at TEXT DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE)")
    def _append(self,c,sid,q,result):
        c.execute("INSERT INTO messages(id,session_id,role,content) VALUES(?,?,?,?)",(str(uuid.uuid4()),sid,"user",q))
        c.execute("INSERT INTO messages(id,session_id,role,content,metadata) VALUES(?,?,?,?,?)",(str(uuid.uuid4()),sid,"assistant",result["synthesis"],json.dumps(result,ensure_ascii=False)))
        c.execute("UPDATE sessions SET updated_at=CURRENT_TIMESTAMP WHERE id=?",(sid,))
    def save(self,q,result):
        sid=str(uuid.uuid4())
        with self.connect() as c:
            c.execute("INSERT INTO sessions(id,title) VALUES(?,?)",(sid,q[:90]))
            self._append(c,sid,q,result)
        return sid
    def append(self,sid,q,result):
        with self.connect() as c:
            exists=c.execute("SELECT 1 FROM sessions WHERE id=?",(sid,)).fetchone()
            if not exists: raise ValueError("Session not found")
            self._append(c,sid,q,result)
        return sid
    def list(self):
        with self.connect() as c: return [dict(x) for x in c.execute("SELECT id,title,created_at,updated_at FROM sessions ORDER BY updated_at DESC LIMIT 100")]
    def get(self,sid):
        with self.connect() as c:
            s=c.execute("SELECT * FROM sessions WHERE id=?",(sid,)).fetchone()
            if not s:return None
            return {"session":dict(s),"messages":[dict(x) for x in c.execute("SELECT role,content,metadata,created_at FROM messages WHERE session_id=? ORDER BY created_at,id",(sid,))]}
