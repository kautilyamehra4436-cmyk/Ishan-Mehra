"""Provenance-aware local knowledge graph (SQLite, no network access)."""
from __future__ import annotations
import json, sqlite3
from pathlib import Path
from datetime import datetime, timezone

class KnowledgeGraph:
    """Stores source, claim, interpretation and experiment records with explicit links.

    A stored source is not authenticated and a linked source does not prove a claim.
    """
    TYPES={"source","claim","interpretation","experiment","result","counterevidence"}
    RELATIONS={"supports","contradicts","interprets","tests","produces","derived_from"}
    def __init__(self, path="ishan_mehra_knowledge.sqlite3"):
        self.db=sqlite3.connect(str(Path(path)))
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS nodes(
          id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL,
          body TEXT NOT NULL, provenance TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS edges(
          source_id TEXT NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
          relation TEXT NOT NULL, target_id TEXT NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
          note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
          PRIMARY KEY(source_id, relation, target_id));
        CREATE INDEX IF NOT EXISTS idx_edges_target ON edges(target_id);
        """)
        self.db.commit()
    def add_node(self, node_id, kind, title, body, provenance):
        if kind not in self.TYPES: raise ValueError("unsupported node kind")
        for value,name in ((node_id,"id"),(title,"title"),(provenance,"provenance")):
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{name} required")
        if not isinstance(body,str): body=json.dumps(body,ensure_ascii=False,sort_keys=True)
        now=datetime.now(timezone.utc).isoformat()
        with self.db:
            self.db.execute("INSERT INTO nodes VALUES(?,?,?,?,?,?)",
              (node_id,kind,title,body,provenance,now))
        return node_id
    def link(self, source_id, relation, target_id, note=""):
        if relation not in self.RELATIONS: raise ValueError("unsupported relation")
        if not isinstance(source_id,str) or not source_id.strip():
            raise ValueError("source node id required")
        if not isinstance(target_id,str) or not target_id.strip():
            raise ValueError("target node id required")
        missing = self.db.execute(
            "SELECT id FROM nodes WHERE id IN (?, ?)", (source_id, target_id)
        ).fetchall()
        if len({row[0] for row in missing}) != len({source_id, target_id}):
            raise ValueError("both edge endpoint nodes must exist")
        now=datetime.now(timezone.utc).isoformat()
        try:
            with self.db:
                self.db.execute("INSERT INTO edges VALUES(?,?,?,?,?)",
                  (source_id,relation,target_id,note,now))
        except sqlite3.IntegrityError as exc:
            raise ValueError("invalid or duplicate knowledge graph edge") from exc
    def get_node(self,node_id):
        row=self.db.execute("SELECT id,kind,title,body,provenance,created_at FROM nodes WHERE id=?",(node_id,)).fetchone()
        if row is None: return None
        return dict(zip(("id","kind","title","body","provenance","created_at"),row))
    def neighborhood(self,node_id):
        if self.get_node(node_id) is None: return None
        rows=self.db.execute("""SELECT source_id,relation,target_id,note FROM edges
          WHERE source_id=? OR target_id=? ORDER BY relation,target_id""",(node_id,node_id)).fetchall()
        return [{"source_id":a,"relation":b,"target_id":c,"note":d} for a,b,c,d in rows]
    def close(self): self.db.close()
