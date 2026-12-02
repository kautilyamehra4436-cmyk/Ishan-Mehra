"""LEGACY unscoped SQLite memory.

This simple store has no owner authentication, access isolation, expiry policy,
or audit controls. Do not use it for sensitive or production owner memory.
Use PersistentMemory with OwnerAuthenticator for owner-scoped operations.
"""
import json, sqlite3
from pathlib import Path
from datetime import datetime,timezone
class MemoryStore:
    CATEGORIES={"working","episodic","semantic","procedural","source"}
    def __init__(self,path="ishan_mehra_memory.sqlite3"):
        self.db=sqlite3.connect(str(Path(path)))
        self.db.execute("""CREATE TABLE IF NOT EXISTS memories(
          id INTEGER PRIMARY KEY, category TEXT, key TEXT, value_json TEXT,
          provenance TEXT, created_at TEXT, UNIQUE(category,key))""")
        self.db.commit()
    def put(self,category,key,value,provenance):
        if category not in self.CATEGORIES: raise ValueError("unknown memory category")
        if not key.strip() or not provenance.strip(): raise ValueError("key and provenance required")
        self.db.execute("""INSERT INTO memories(category,key,value_json,provenance,created_at)
        VALUES(?,?,?,?,?) ON CONFLICT(category,key) DO UPDATE SET value_json=excluded.value_json,
        provenance=excluded.provenance,created_at=excluded.created_at""",
        (category,key,json.dumps(value,ensure_ascii=False,sort_keys=True),provenance,datetime.now(timezone.utc).isoformat()))
        self.db.commit()
    def get(self,category,key):
        row=self.db.execute("SELECT value_json,provenance,created_at FROM memories WHERE category=? AND key=?",(category,key)).fetchone()
        return None if row is None else {"value":json.loads(row[0]),"provenance":row[1],"created_at":row[2]}
    def close(self): self.db.close()
