from __future__ import annotations
import json, sqlite3
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  payload TEXT NOT NULL,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""

class Store:
    def __init__(self, path: str | Path = "webera.db"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True) if self.path.parent != Path('.') else None
        with sqlite3.connect(self.path) as db:
            db.executescript(SCHEMA)

    def save(self, title: str, payload: dict[str, Any]) -> int:
        with sqlite3.connect(self.path) as db:
            cur=db.execute("INSERT INTO sessions(title, payload) VALUES (?, ?)", (title, json.dumps(payload)))
            return int(cur.lastrowid)

    def list(self) -> list[dict[str, Any]]:
        with sqlite3.connect(self.path) as db:
            rows=db.execute("SELECT id,title,payload,created_at FROM sessions ORDER BY id DESC").fetchall()
        return [{"id":r[0],"title":r[1],"payload":json.loads(r[2]),"created_at":r[3]} for r in rows]
