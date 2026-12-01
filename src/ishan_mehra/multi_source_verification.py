"""Multi-source cross-verification over the Gate 5 evidence ledger.

This module organizes human-entered evidence from multiple sources. It does not
extract claims, infer entailment, authenticate publishers, or establish truth.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .research_engine import ResearchEngine, SOURCE_TYPES, EVIDENCE_RELATIONS, _required_text, _optional_text, _now


class MultiSourceVerificationEngine:
    """Cross-source evidence organizer with explicit source-lineage metadata."""

    def __init__(
        self,
        path: str | Path = "data/ishan_cross_verification.sqlite3",
        *,
        research_path: str | Path | None = None,
    ):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS cross_source_metadata (
            source_id TEXT PRIMARY KEY,
            canonical_domain TEXT,
            declared_independence_group TEXT NOT NULL,
            content_hash TEXT,
            lineage_note TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)
        self.db.commit()
        self.research = ResearchEngine(research_path or path)

    @staticmethod
    def canonical_domain(locator: str | None) -> str | None:
        """Return a normalized hostname only; this is not publisher identity."""
        if not locator:
            return None
        parsed = urlsplit(locator.strip())
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            return None
        return parsed.hostname.lower().rstrip(".")

    def add_source(
        self, *, title: str, source_type: str, quality_rating: int,
        quality_reason: str, independence_group: str,
        publisher: str | None = None, author: str | None = None,
        published_at: str | None = None, locator: str | None = None,
        excerpt: str | None = None, content_hash: str | None = None,
        lineage_note: str = "Lineage not independently verified.",
        source_id: str | None = None,
    ) -> str:
        """Register one source; independence group must be explicitly supplied."""
        group = _required_text(independence_group, "independence_group", 300)
        if source_type not in SOURCE_TYPES:
            raise ValueError("unsupported source_type")
        if content_hash is not None:
            content_hash = _required_text(content_hash, "content_hash", 128)
        lineage_note = _required_text(lineage_note, "lineage_note", 1000)
        source_id = source_id or str(uuid.uuid4())
        self.research.add_source(
            source_id=source_id, title=title, source_type=source_type,
            quality_rating=quality_rating, quality_reason=quality_reason,
            independence_group=group, publisher=publisher, author=author,
            published_at=published_at, locator=locator, excerpt=excerpt,
        )
        domain = self.canonical_domain(locator)
        with self.db:
            self.db.execute(
                """INSERT INTO cross_source_metadata
                (source_id,canonical_domain,declared_independence_group,content_hash,lineage_note,created_at)
                VALUES(?,?,?,?,?,?)""",
                (source_id, domain, group, content_hash, lineage_note, _now()),
            )
        return source_id

    def add_claim(self, *, statement: str, scope: str, domain: str,
                  claim_id: str | None = None) -> str:
        return self.research.add_claim(
            statement=statement, scope=scope, domain=domain, claim_id=claim_id
        )

    def link_evidence(self, *, claim_id: str, source_id: str,
                      relation: str, rationale: str) -> None:
        if relation not in EVIDENCE_RELATIONS:
            raise ValueError("unsupported evidence relation")
        exists = self.db.execute(
            "SELECT 1 FROM cross_source_metadata WHERE source_id=?", (source_id,)
        ).fetchone()
        if exists is None:
            raise KeyError(f"source is not registered in cross-verification engine: {source_id}")
        self.research.attach_evidence(
            claim_id=claim_id, source_id=source_id,
            relation=relation, rationale=rationale,
        )

    def verify_claim(self, claim_id: str) -> dict[str, Any]:
        result = self.research.evaluate_claim(claim_id)
        source_ids = sorted({item["source_id"] for item in result["evidence"]})
        metadata = []
        for source_id in source_ids:
            row = self.db.execute(
                "SELECT * FROM cross_source_metadata WHERE source_id=?", (source_id,)
            ).fetchone()
            if row:
                metadata.append(dict(row))
        domains = sorted({item["canonical_domain"] for item in metadata if item["canonical_domain"]})
        groups = sorted({item["declared_independence_group"] for item in metadata})
        result["cross_source_summary"] = {
            "distinct_source_records": len(source_ids),
            "distinct_hostnames": len(domains),
            "hostnames": domains,
            "declared_independence_groups": len(groups),
            "independence_group_labels": groups,
            "sources_without_parseable_http_domain": sum(
                1 for item in metadata if not item["canonical_domain"]
            ),
            "source_lineage": metadata,
            "warning": (
                "Different hostnames do not prove independent origins. Independence groups "
                "are manually declared; syndicated, copied, commonly funded, or derivative "
                "sources may share an origin. Review lineage before treating sources as independent."
            ),
        }
        return result

    def export_report(self, claim_id: str) -> str:
        return json.dumps(self.verify_claim(claim_id), ensure_ascii=False, indent=2, sort_keys=True)

    def close(self) -> None:
        self.research.close()
        self.db.close()

    def __enter__(self) -> "MultiSourceVerificationEngine":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
