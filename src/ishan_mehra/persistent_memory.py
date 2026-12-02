"""Owner-scoped, provenance-aware persistent memory for Ishan Mehra.

This module stores structured memory locally in SQLite. It does not sync to a
server, encrypt the database, or store credentials/secrets.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from .owner_auth import OwnerAuthenticator

SCHEMA_VERSION = 1
SENSITIVITY_LEVELS = {"public", "internal", "personal"}
STATUSES = {"active", "archived", "superseded", "deleted"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("timestamps must include a timezone")
    return value.astimezone(timezone.utc).isoformat()


def _parse_time(value: str | None) -> str | None:
    if value is None:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("expiry timestamp must include a timezone")
    return _iso(parsed)


class PersistentMemory:
    """SQLite memory isolated by owner and namespace."""

    def __init__(
        self, path: str | Path = "data/ishan_memory.sqlite3", *,
        authenticator: OwnerAuthenticator,
    ):
        if not isinstance(authenticator, OwnerAuthenticator):
            raise TypeError("a configured OwnerAuthenticator is required")
        self.authenticator = authenticator
        self.path = Path(path)
        if str(path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS memory_items (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            namespace TEXT NOT NULL,
            category TEXT NOT NULL,
            item_key TEXT NOT NULL,
            value_json TEXT NOT NULL,
            source TEXT NOT NULL,
            confidence REAL NOT NULL CHECK(confidence >= 0 AND confidence <= 1),
            sensitivity TEXT NOT NULL CHECK(sensitivity IN ('public','internal','personal')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            expires_at TEXT,
            version INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL CHECK(status IN ('active','archived','superseded','deleted')),
            UNIQUE(owner_id, namespace, category, item_key)
        );
        CREATE INDEX IF NOT EXISTS idx_memory_owner_namespace
          ON memory_items(owner_id, namespace, status);
        CREATE TABLE IF NOT EXISTS memory_revisions (
            revision_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            snapshot_json TEXT NOT NULL,
            changed_at TEXT NOT NULL,
            FOREIGN KEY(item_id) REFERENCES memory_items(id)
        );
        """)
        self.db.commit()

    def _assert_owner(self, owner_id: str, session_token: str) -> str:
        authenticated_owner = self.authenticator.verify_session(session_token)
        if authenticated_owner is None or authenticated_owner != owner_id:
            raise PermissionError("owner identity must match a valid authenticated session")
        return authenticated_owner

    @staticmethod
    def _validate_text(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
        if len(value) > 500:
            raise ValueError(f"{field} is too long")
        return value.strip()

    def put(
        self, owner_id: str, namespace: str, category: str, key: str,
        value: Any, source: str, *, confidence: float = 1.0,
        sensitivity: str = "internal", expires_at: str | None = None,
        session_token: str,
    ) -> dict[str, Any]:
        owner_id = self._validate_text(owner_id, "owner_id")
        self._assert_owner(owner_id, session_token)
        namespace = self._validate_text(namespace, "namespace")
        category = self._validate_text(category, "category")
        key = self._validate_text(key, "key")
        source = self._validate_text(source, "source")
        if sensitivity not in SENSITIVITY_LEVELS:
            raise ValueError("unsupported sensitivity; credentials and secrets must not be stored")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise ValueError("confidence must be a number between 0 and 1")
        expiry = _parse_time(expires_at)
        value_json = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
        now = _iso(_now())
        with self.db:
            old = self.db.execute(
                """SELECT * FROM memory_items WHERE owner_id=? AND namespace=? AND category=? AND item_key=?""",
                (owner_id, namespace, category, key),
            ).fetchone()
            item_id = old["id"] if old else str(uuid.uuid4())
            version = old["version"] + 1 if old else 1
            if old:
                self.db.execute(
                    """INSERT INTO memory_revisions(item_id,version,snapshot_json,changed_at)
                    VALUES(?,?,?,?)""",
                    (old["id"], old["version"], json.dumps(dict(old), ensure_ascii=False, sort_keys=True), now),
                )
            self.db.execute(
                """INSERT INTO memory_items
                (id,owner_id,namespace,category,item_key,value_json,source,confidence,
                 sensitivity,created_at,updated_at,expires_at,version,status)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,'active')
                ON CONFLICT(owner_id,namespace,category,item_key) DO UPDATE SET
                value_json=excluded.value_json, source=excluded.source,
                confidence=excluded.confidence, sensitivity=excluded.sensitivity,
                updated_at=excluded.updated_at, expires_at=excluded.expires_at,
                version=excluded.version, status='active'""",
                (item_id, owner_id, namespace, category, key, value_json, source,
                 float(confidence), sensitivity, old["created_at"] if old else now,
                 now, expiry, version),
            )
        return self.get(owner_id, namespace, category, key, session_token=session_token)

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["value"] = json.loads(item.pop("value_json"))
        return item

    def get(self, owner_id: str, namespace: str, category: str, key: str, *, session_token: str) -> dict[str, Any] | None:
        self._assert_owner(owner_id, session_token)
        row = self.db.execute(
            """SELECT * FROM memory_items WHERE owner_id=? AND namespace=? AND category=?
            AND item_key=? AND status='active' AND (expires_at IS NULL OR expires_at>?)""",
            (owner_id, namespace, category, key, _iso(_now())),
        ).fetchone()
        return self._decode(row) if row else None

    def search(self, owner_id: str, namespace: str, query: str, *, session_token: str, limit: int = 50) -> list[dict[str, Any]]:
        self._assert_owner(owner_id, session_token)
        if not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        term = f"%{self._validate_text(query, 'query')}%"
        rows = self.db.execute(
            """SELECT * FROM memory_items WHERE owner_id=? AND namespace=? AND status='active'
            AND (expires_at IS NULL OR expires_at>?)
            AND (item_key LIKE ? OR value_json LIKE ? OR source LIKE ?)
            ORDER BY updated_at DESC LIMIT ?""",
            (owner_id, namespace, _iso(_now()), term, term, term, limit),
        ).fetchall()
        return [self._decode(row) for row in rows]

    def list_items(self, owner_id: str, namespace: str, *, session_token: str, include_inactive: bool = False) -> list[dict[str, Any]]:
        self._assert_owner(owner_id, session_token)
        sql = "SELECT * FROM memory_items WHERE owner_id=? AND namespace=?"
        params: list[Any] = [owner_id, namespace]
        if not include_inactive:
            sql += " AND status='active' AND (expires_at IS NULL OR expires_at>?)"
            params.append(_iso(_now()))
        sql += " ORDER BY updated_at DESC"
        return [self._decode(row) for row in self.db.execute(sql, params).fetchall()]

    def set_status(self, owner_id: str, namespace: str, category: str, key: str, status: str, *, session_token: str) -> bool:
        self._assert_owner(owner_id, session_token)
        if status not in STATUSES:
            raise ValueError("invalid status")
        with self.db:
            cur = self.db.execute(
                """UPDATE memory_items SET status=?,updated_at=?,version=version+1
                WHERE owner_id=? AND namespace=? AND category=? AND item_key=?""",
                (status, _iso(_now()), owner_id, namespace, category, key),
            )
        return cur.rowcount == 1

    def export_json(self, owner_id: str, namespace: str, *, session_token: str) -> str:
        self._assert_owner(owner_id, session_token)
        items = self.list_items(owner_id, namespace, session_token=session_token, include_inactive=True)
        return json.dumps(
            {"schema_version": SCHEMA_VERSION, "owner_id": owner_id,
             "namespace": namespace, "items": items},
            ensure_ascii=False, sort_keys=True, indent=2,
        )

    def restore_json(self, payload: str, *, expected_owner_id: str, expected_namespace: str, session_token: str) -> int:
        self._assert_owner(expected_owner_id, session_token)
        try:
            data = json.loads(payload)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid JSON backup") from exc
        if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("unsupported backup schema")
        if data.get("owner_id") != expected_owner_id or data.get("namespace") != expected_namespace:
            raise ValueError("backup owner or namespace mismatch")
        items = data.get("items")
        if not isinstance(items, list):
            raise ValueError("backup items must be a list")
        required = {"category", "item_key", "value", "source", "confidence", "sensitivity"}
        for item in items:
            if not isinstance(item, dict) or not required.issubset(item):
                raise ValueError("backup contains an invalid memory item")
            if item["sensitivity"] not in SENSITIVITY_LEVELS or item.get("status", "active") not in STATUSES:
                raise ValueError("backup contains unsupported metadata")
            if not isinstance(item["confidence"], (int, float)) or isinstance(item["confidence"], bool) or not 0 <= item["confidence"] <= 1:
                raise ValueError("backup contains invalid confidence")
            json.dumps(item["value"], ensure_ascii=False, allow_nan=False)
        for item in items:
            self.put(expected_owner_id, expected_namespace, item["category"], item["item_key"],
                     item["value"], item["source"], confidence=item["confidence"],
                     sensitivity=item["sensitivity"], expires_at=item.get("expires_at"),
                     session_token=session_token)
            status = item.get("status", "active")
            if status != "active":
                self.set_status(expected_owner_id, expected_namespace, item["category"], item["item_key"], status,
                                session_token=session_token)
        return len(items)

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> "PersistentMemory":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
