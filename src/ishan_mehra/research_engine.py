"""Evidence-first research ledger with provenance and contradiction tracking.

This is an offline evidence organizer. It does not authenticate sources, browse
the web, establish truth, or turn a heuristic evidence balance into probability.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from .owner_auth import OwnerAuthenticator

SOURCE_TYPES = {"primary", "academic", "official", "dataset", "news", "book", "other"}
EVIDENCE_RELATIONS = {"supports", "contradicts", "contextualizes"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _required_text(value: str, field: str, limit: int = 2000) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    value = value.strip()
    if len(value) > limit:
        raise ValueError(f"{field} exceeds {limit} characters")
    return value


def _optional_text(value: str | None, field: str, limit: int = 2000) -> str | None:
    if value is None or value == "":
        return None
    return _required_text(value, field, limit)


class ResearchEngine:
    """SQLite research store with source provenance and claim-level evidence."""

    def __init__(
        self, path: str | Path = "data/ishan_research.sqlite3", *,
        authenticator: OwnerAuthenticator,
    ):
        if not isinstance(authenticator, OwnerAuthenticator):
            raise TypeError("a configured OwnerAuthenticator is required")
        self.authenticator = authenticator
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS research_sources (
            source_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            source_type TEXT NOT NULL,
            publisher TEXT,
            author TEXT,
            published_at TEXT,
            accessed_at TEXT NOT NULL,
            locator TEXT,
            excerpt TEXT,
            quality_rating INTEGER NOT NULL CHECK(quality_rating BETWEEN 1 AND 5),
            quality_reason TEXT NOT NULL,
            independence_group TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS research_claims (
            claim_id TEXT PRIMARY KEY,
            statement TEXT NOT NULL,
            scope TEXT NOT NULL,
            domain TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'INSUFFICIENT_EVIDENCE',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS claim_evidence (
            claim_id TEXT NOT NULL REFERENCES research_claims(claim_id) ON DELETE CASCADE,
            source_id TEXT NOT NULL REFERENCES research_sources(source_id) ON DELETE RESTRICT,
            relation TEXT NOT NULL CHECK(relation IN ('supports','contradicts','contextualizes')),
            rationale TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY(claim_id, source_id)
        );
        CREATE TABLE IF NOT EXISTS research_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_evidence_source ON claim_evidence(source_id);
        CREATE INDEX IF NOT EXISTS idx_claim_domain ON research_claims(domain, status);
        """)
        self.db.commit()

    def _require_owner(self, session_token: str) -> str:
        owner_id = self.authenticator.verify_session(session_token)
        if owner_id is None:
            raise PermissionError("a valid authenticated owner session is required")
        row = self.db.execute("SELECT value FROM research_meta WHERE key='owner_id'").fetchone()
        if row is None:
            with self.db:
                self.db.execute("INSERT INTO research_meta(key,value) VALUES('owner_id',?)", (owner_id,))
        elif row["value"] != owner_id:
            raise PermissionError("research database is bound to a different owner")
        return owner_id

    def add_source(
        self, *, session_token: str, title: str, source_type: str, quality_rating: int,
        quality_reason: str, independence_group: str,
        publisher: str | None = None, author: str | None = None,
        published_at: str | None = None, locator: str | None = None,
        excerpt: str | None = None, source_id: str | None = None,
    ) -> str:
        self._require_owner(session_token)
        title = _required_text(title, "title")
        if source_type not in SOURCE_TYPES:
            raise ValueError("unsupported source_type")
        if not isinstance(quality_rating, int) or isinstance(quality_rating, bool) or not 1 <= quality_rating <= 5:
            raise ValueError("quality_rating must be an integer from 1 to 5")
        quality_reason = _required_text(quality_reason, "quality_reason")
        independence_group = _required_text(independence_group, "independence_group", 300)
        source_id = _required_text(source_id or str(uuid.uuid4()), "source_id", 100)
        values = (
            source_id, title, source_type, _optional_text(publisher, "publisher", 500),
            _optional_text(author, "author", 500), _optional_text(published_at, "published_at", 100),
            _now(), _optional_text(locator, "locator", 2000),
            _optional_text(excerpt, "excerpt", 10000), quality_rating,
            quality_reason, independence_group, _now(),
        )
        with self.db:
            self.db.execute(
                """INSERT INTO research_sources
                (source_id,title,source_type,publisher,author,published_at,accessed_at,
                 locator,excerpt,quality_rating,quality_reason,independence_group,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""", values,
            )
        return source_id

    def add_claim(
        self, *, session_token: str, statement: str, scope: str, domain: str,
        claim_id: str | None = None,
    ) -> str:
        self._require_owner(session_token)
        statement = _required_text(statement, "statement")
        scope = _required_text(scope, "scope")
        domain = _required_text(domain, "domain", 300)
        claim_id = _required_text(claim_id or str(uuid.uuid4()), "claim_id", 100)
        now = _now()
        with self.db:
            self.db.execute(
                """INSERT INTO research_claims
                (claim_id,statement,scope,domain,status,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?)""",
                (claim_id, statement, scope, domain, "INSUFFICIENT_EVIDENCE", now, now),
            )
        return claim_id

    def attach_evidence(
        self, *, session_token: str, claim_id: str, source_id: str, relation: str, rationale: str,
    ) -> None:
        self._require_owner(session_token)
        claim_id = _required_text(claim_id, "claim_id", 100)
        source_id = _required_text(source_id, "source_id", 100)
        if relation not in EVIDENCE_RELATIONS:
            raise ValueError("relation must be supports, contradicts, or contextualizes")
        rationale = _required_text(rationale, "rationale")
        with self.db:
            self.db.execute(
                """INSERT INTO claim_evidence(claim_id,source_id,relation,rationale,created_at)
                VALUES(?,?,?,?,?)""",
                (claim_id, source_id, relation, rationale, _now()),
            )
            self.db.execute(
                "UPDATE research_claims SET updated_at=? WHERE claim_id=?",
                (_now(), claim_id),
            )

    def evaluate_claim(self, claim_id: str, *, session_token: str) -> dict[str, Any]:
        self._require_owner(session_token)
        claim = self.db.execute(
            "SELECT * FROM research_claims WHERE claim_id=?", (claim_id,)
        ).fetchone()
        if claim is None:
            raise KeyError(f"unknown claim: {claim_id}")
        rows = self.db.execute(
            """SELECT e.relation,e.rationale,s.source_id,s.title,s.source_type,
                      s.publisher,s.locator,s.quality_rating,s.quality_reason,
                      s.independence_group
               FROM claim_evidence e JOIN research_sources s ON s.source_id=e.source_id
               WHERE e.claim_id=? ORDER BY s.source_id""", (claim_id,)
        ).fetchall()

        # Count at most the strongest source from each declared independence group
        # for each direction. Independence groups are user-supplied metadata.
        group_scores: dict[str, dict[str, int]] = {"supports": {}, "contradicts": {}}
        for row in rows:
            if row["relation"] in group_scores:
                group = row["independence_group"]
                relation = row["relation"]
                group_scores[relation][group] = max(
                    group_scores[relation].get(group, 0), row["quality_rating"]
                )
        support = sum(group_scores["supports"].values())
        contradict = sum(group_scores["contradicts"].values())
        total = support + contradict
        if total == 0:
            status = "INSUFFICIENT_EVIDENCE"
            balance = None
        elif support and contradict:
            status = "MIXED_EVIDENCE"
            balance = round((support - contradict) / total, 4)
        elif support:
            status = "SUPPORTED_BY_RECORDED_EVIDENCE"
            balance = 1.0
        else:
            status = "CONTRADICTED_BY_RECORDED_EVIDENCE"
            balance = -1.0

        with self.db:
            self.db.execute(
                "UPDATE research_claims SET status=?,updated_at=? WHERE claim_id=?",
                (status, _now(), claim_id),
            )
        return {
            "claim": dict(claim),
            "status": status,
            "supporting_independent_groups": len(group_scores["supports"]),
            "contradicting_independent_groups": len(group_scores["contradicts"]),
            "support_weight": support,
            "contradiction_weight": contradict,
            "evidence_balance": balance,
            "contextual_sources": sum(1 for row in rows if row["relation"] == "contextualizes"),
            "evidence": [dict(row) for row in rows],
            "interpretation_limit": (
                "Heuristic evidence balance, not probability or proof. Source ratings and "
                "independence groups are manually supplied and have not been authenticated."
            ),
        }

    def search_claims(self, query: str, *, session_token: str, domain: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        self._require_owner(session_token)
        query = _required_text(query, "query", 500)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        sql = """SELECT * FROM research_claims
                 WHERE (statement LIKE ? OR scope LIKE ?)"""
        params: list[Any] = [f"%{query}%", f"%{query}%"]
        if domain is not None:
            sql += " AND domain=?"
            params.append(_required_text(domain, "domain", 300))
        sql += " ORDER BY updated_at DESC LIMIT ?"
        params.append(limit)
        return [dict(row) for row in self.db.execute(sql, params).fetchall()]

    def export_claim_report(self, claim_id: str, *, session_token: str) -> str:
        return json.dumps(self.evaluate_claim(claim_id, session_token=session_token), ensure_ascii=False, indent=2, sort_keys=True)

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> "ResearchEngine":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
