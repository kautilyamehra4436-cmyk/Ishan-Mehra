"""Review-gated ingestion and knowledge integration for local research text.

No network access, file-system crawling, OCR, claim extraction, or truth
verification is performed. Claims are entered by a human and require approval.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .knowledge import KnowledgeGraph
from .owner_auth import OwnerAuthenticator

DOCUMENT_STATES = {"INGESTED", "REVIEWED", "APPROVED", "ARCHIVED"}
CLAIM_STATES = {"PENDING_REVIEW", "APPROVED", "REJECTED"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _text(value: str, field: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty text")
    value = value.strip()
    if len(value) > limit:
        raise ValueError(f"{field} exceeds {limit} characters")
    return value


class KnowledgeIntegrationEngine:
    """Stores supplied text, chunks it deterministically, and gates graph writes."""

    def __init__(
        self,
        path: str | Path = "data/ishan_integration.sqlite3",
        *,
        graph: KnowledgeGraph | None = None,
        chunk_size: int = 1200,
        overlap: int = 120,
        authenticator: OwnerAuthenticator,
    ):
        if not isinstance(authenticator, OwnerAuthenticator):
            raise TypeError("a configured OwnerAuthenticator is required")
        self.authenticator = authenticator
        if isinstance(chunk_size, bool) or not isinstance(chunk_size, int) or chunk_size < 100:
            raise ValueError("chunk_size must be an integer >= 100")
        if isinstance(overlap, bool) or not isinstance(overlap, int) or overlap < 0 or overlap >= chunk_size:
            raise ValueError("overlap must be between 0 and chunk_size - 1")
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS ingested_documents (
            document_id TEXT PRIMARY KEY,
            content_hash TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            provenance TEXT NOT NULL,
            extraction_method TEXT NOT NULL,
            state TEXT NOT NULL CHECK(state IN ('INGESTED','REVIEWED','APPROVED','ARCHIVED')),
            reviewer TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS document_chunks (
            document_id TEXT NOT NULL REFERENCES ingested_documents(document_id) ON DELETE CASCADE,
            chunk_index INTEGER NOT NULL,
            start_offset INTEGER NOT NULL,
            end_offset INTEGER NOT NULL,
            content TEXT NOT NULL,
            PRIMARY KEY(document_id, chunk_index)
        );
        CREATE TABLE IF NOT EXISTS candidate_claims (
            claim_id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL REFERENCES ingested_documents(document_id) ON DELETE CASCADE,
            statement TEXT NOT NULL,
            scope TEXT NOT NULL,
            domain TEXT NOT NULL,
            state TEXT NOT NULL CHECK(state IN ('PENDING_REVIEW','APPROVED','REJECTED')),
            reviewer TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS knowledge_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_docs_state ON ingested_documents(state, updated_at);
        CREATE INDEX IF NOT EXISTS idx_claims_doc ON candidate_claims(document_id, state);
        """)
        self.db.commit()
        self.graph = graph or KnowledgeGraph(":memory:")
        self._owns_graph = graph is None
        self.chunk_size = chunk_size
        self.overlap = overlap

    def _require_owner(self, session_token: str) -> str:
        owner_id = self.authenticator.verify_session(session_token)
        if owner_id is None:
            raise PermissionError("a valid authenticated owner session is required")
        row = self.db.execute(
            "SELECT value FROM knowledge_meta WHERE key='owner_id'"
        ).fetchone()
        if row is None:
            with self.db:
                self.db.execute(
                    "INSERT INTO knowledge_meta(key,value) VALUES('owner_id',?)",
                    (owner_id,),
                )
        elif row["value"] != owner_id:
            raise PermissionError("knowledge database is bound to a different owner")
        return owner_id

    def ingest_text(
        self, *, title: str, content: str, provenance: str,
        session_token: str, extraction_method: str = "caller_supplied_text",
    ) -> dict[str, Any]:
        self._require_owner(session_token)
        title = _text(title, "title", 500)
        content = _text(content, "content", 2_000_000)
        provenance = _text(provenance, "provenance", 2000)
        extraction_method = _text(extraction_method, "extraction_method", 100)
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        existing = self.db.execute(
            "SELECT * FROM ingested_documents WHERE content_hash=?", (digest,)
        ).fetchone()
        if existing:
            return {"document": dict(existing), "duplicate": True, "chunk_count": self.chunk_count(existing["document_id"], session_token=session_token)}
        document_id = str(uuid.uuid4())
        now = _now()
        chunks = []
        start = 0
        while start < len(content):
            end = min(start + self.chunk_size, len(content))
            chunks.append((document_id, len(chunks), start, end, content[start:end]))
            if end == len(content):
                break
            start = end - self.overlap
        with self.db:
            self.db.execute(
                """INSERT INTO ingested_documents
                (document_id,content_hash,title,content,provenance,extraction_method,state,reviewer,created_at,updated_at)
                VALUES(?,?,?,?,?,?,'INGESTED',NULL,?,?)""",
                (document_id, digest, title, content, provenance, extraction_method, now, now),
            )
            self.db.executemany(
                "INSERT INTO document_chunks(document_id,chunk_index,start_offset,end_offset,content) VALUES(?,?,?,?,?)",
                chunks,
            )
        return {"document": self.get_document(document_id, session_token=session_token), "duplicate": False, "chunk_count": len(chunks)}

    def chunk_count(self, document_id: str, *, session_token: str) -> int:
        self._require_owner(session_token)
        row = self.db.execute(
            "SELECT COUNT(*) AS n FROM document_chunks WHERE document_id=?", (document_id,)
        ).fetchone()
        return int(row["n"])

    def get_document(self, document_id: str, *, session_token: str) -> dict[str, Any]:
        self._require_owner(session_token)
        row = self.db.execute(
            "SELECT * FROM ingested_documents WHERE document_id=?", (document_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"unknown document: {document_id}")
        return dict(row)

    def get_chunks(self, document_id: str, *, session_token: str) -> list[dict[str, Any]]:
        self.get_document(document_id, session_token=session_token)
        return [dict(row) for row in self.db.execute(
            "SELECT chunk_index,start_offset,end_offset,content FROM document_chunks WHERE document_id=? ORDER BY chunk_index",
            (document_id,),
        ).fetchall()]

    def mark_reviewed(self, document_id: str, *, session_token: str) -> dict[str, Any]:
        reviewer = self._require_owner(session_token)
        doc = self.get_document(document_id, session_token=session_token)
        if doc["state"] not in {"INGESTED", "REVIEWED"}:
            raise ValueError("only INGESTED or REVIEWED documents can be reviewed")
        with self.db:
            self.db.execute(
                "UPDATE ingested_documents SET state='REVIEWED',reviewer=?,updated_at=? WHERE document_id=?",
                (reviewer, _now(), document_id),
            )
        return self.get_document(document_id, session_token=session_token)

    def approve_document(self, document_id: str, *, session_token: str) -> dict[str, Any]:
        reviewer = self._require_owner(session_token)
        doc = self.get_document(document_id, session_token=session_token)
        if doc["state"] != "REVIEWED":
            raise ValueError("document must be REVIEWED before approval")
        with self.db:
            self.db.execute(
                "UPDATE ingested_documents SET state='APPROVED',reviewer=?,updated_at=? WHERE document_id=?",
                (reviewer, _now(), document_id),
            )
        approved = self.get_document(document_id, session_token=session_token)
        self._integrate_document(approved)
        return approved

    def archive_document(self, document_id: str, *, session_token: str) -> dict[str, Any]:
        reviewer = self._require_owner(session_token)
        doc = self.get_document(document_id, session_token=session_token)
        if doc["state"] not in {"INGESTED", "REVIEWED", "APPROVED"}:
            raise ValueError("document is already archived")
        with self.db:
            self.db.execute(
                "UPDATE ingested_documents SET state='ARCHIVED',reviewer=?,updated_at=? WHERE document_id=?",
                (reviewer, _now(), document_id),
            )
        return self.get_document(document_id, session_token=session_token)

    def add_candidate_claim(
        self, document_id: str, *, statement: str, scope: str, domain: str,
        session_token: str,
    ) -> str:
        self._require_owner(session_token)
        doc = self.get_document(document_id, session_token=session_token)
        if doc["state"] not in {"REVIEWED", "APPROVED"}:
            raise ValueError("document must be REVIEWED before adding candidate claims")
        claim_id = str(uuid.uuid4())
        now = _now()
        with self.db:
            self.db.execute(
                """INSERT INTO candidate_claims
                (claim_id,document_id,statement,scope,domain,state,reviewer,created_at,updated_at)
                VALUES(?,?,?,?,?,'PENDING_REVIEW',NULL,?,?)""",
                (claim_id, document_id, _text(statement, "statement", 4000),
                 _text(scope, "scope", 2000), _text(domain, "domain", 300), now, now),
            )
        return claim_id

    def approve_claim(self, claim_id: str, *, session_token: str) -> dict[str, Any]:
        reviewer = self._require_owner(session_token)
        row = self.db.execute(
            "SELECT * FROM candidate_claims WHERE claim_id=?", (claim_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"unknown claim: {claim_id}")
        if row["state"] != "PENDING_REVIEW":
            raise ValueError("only pending claims can be approved")
        doc = self.get_document(row["document_id"], session_token=session_token)
        if doc["state"] != "APPROVED":
            raise ValueError("source document must be APPROVED before claim approval")
        with self.db:
            self.db.execute(
                "UPDATE candidate_claims SET state='APPROVED',reviewer=?,updated_at=? WHERE claim_id=?",
                (reviewer, _now(), claim_id),
            )
        claim = dict(self.db.execute(
            "SELECT * FROM candidate_claims WHERE claim_id=?", (claim_id,)
        ).fetchone())
        self._integrate_document(doc)
        self._integrate_claim(claim, doc)
        return claim

    def reject_claim(self, claim_id: str, *, session_token: str) -> dict[str, Any]:
        reviewer = self._require_owner(session_token)
        row = self.db.execute(
            "SELECT * FROM candidate_claims WHERE claim_id=?", (claim_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"unknown claim: {claim_id}")
        if row["state"] != "PENDING_REVIEW":
            raise ValueError("only pending claims can be rejected")
        with self.db:
            self.db.execute(
                "UPDATE candidate_claims SET state='REJECTED',reviewer=?,updated_at=? WHERE claim_id=?",
                (reviewer, _now(), claim_id),
            )
        return dict(self.db.execute(
            "SELECT * FROM candidate_claims WHERE claim_id=?", (claim_id,)
        ).fetchone())

    def _integrate_document(self, doc: dict[str, Any]) -> None:
        if self.graph.get_node(doc["document_id"]) is None:
            self.graph.add_node(
                doc["document_id"], "source", doc["title"],
                json.dumps({"content_hash": doc["content_hash"], "content": doc["content"]}, ensure_ascii=False),
                doc["provenance"],
            )

    def _integrate_claim(self, claim: dict[str, Any], doc: dict[str, Any]) -> None:
        if self.graph.get_node(claim["claim_id"]) is None:
            self.graph.add_node(
                claim["claim_id"], "claim", claim["statement"],
                json.dumps({"scope": claim["scope"], "domain": claim["domain"],
                            "review_state": claim["state"]}, ensure_ascii=False),
                f"human-reviewed claim from document {doc['document_id']} ({doc['content_hash']})",
            )
            self.graph.link(doc["document_id"], "derived_from", claim["claim_id"],
                            "Claim entered and approved by named reviewer; not independently verified.")

    def list_documents(self, *, session_token: str, state: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        self._require_owner(session_token)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        if state is not None and state not in DOCUMENT_STATES:
            raise ValueError("invalid document state")
        sql = "SELECT document_id,title,content_hash,provenance,extraction_method,state,reviewer,created_at,updated_at FROM ingested_documents"
        params: list[Any] = []
        if state:
            sql += " WHERE state=?"
            params.append(state)
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        return [dict(row) for row in self.db.execute(sql, params).fetchall()]

    def list_claims(self, document_id: str | None = None, *, session_token: str, state: str | None = None) -> list[dict[str, Any]]:
        self._require_owner(session_token)
        clauses, params = [], []
        if document_id is not None:
            clauses.append("document_id=?")
            params.append(document_id)
        if state is not None:
            if state not in CLAIM_STATES:
                raise ValueError("invalid claim state")
            clauses.append("state=?")
            params.append(state)
        sql = "SELECT * FROM candidate_claims"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY created_at"
        return [dict(row) for row in self.db.execute(sql, params).fetchall()]

    def close(self) -> None:
        self.db.close()
        if self._owns_graph:
            self.graph.close()

    def __enter__(self) -> "KnowledgeIntegrationEngine":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
