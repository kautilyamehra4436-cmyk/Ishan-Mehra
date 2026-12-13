"""One approved research record -> YouTube draft + VISHNU ANANTA story module.

This is a local, review-gated content packager. It does not publish, upload,
render 3D, authenticate sources, or certify that model-generated narration is true.
Every factual section must point to approved claim IDs and verbatim source excerpts.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Mapping

DECISIONS = {"REVISION_REQUESTED", "REJECTED", "APPROVED_FOR_HUMAN_EXPORT"}
MAX_SOURCE_CHARS = 40_000
MAX_SECTIONS = 12
MAX_SCENES = 12


def _text(value: Any, field: str, limit: int = 8_000) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty text")
    value = value.strip()
    if len(value) > limit:
        raise ValueError(f"{field} exceeds {limit} characters")
    return value


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


class UnifiedContentPipeline:
    """Build linked YouTube and VISHNU ANANTA drafts from one approved source."""

    def __init__(self, database: str | Path = ":memory:"):
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.database, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS content_packages (
            package_id TEXT PRIMARY KEY,
            source_document_id TEXT NOT NULL,
            source_content_hash TEXT NOT NULL,
            model_id TEXT NOT NULL,
            package_json TEXT NOT NULL,
            package_sha256 TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS content_reviews (
            review_id TEXT PRIMARY KEY,
            package_id TEXT NOT NULL REFERENCES content_packages(package_id),
            reviewer TEXT NOT NULL,
            decision TEXT NOT NULL CHECK(decision IN
              ('REVISION_REQUESTED','REJECTED','APPROVED_FOR_HUMAN_EXPORT')),
            notes TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS content_packages_no_update
        BEFORE UPDATE ON content_packages BEGIN
          SELECT RAISE(ABORT, 'content packages are immutable');
        END;
        CREATE TRIGGER IF NOT EXISTS content_packages_no_delete
        BEFORE DELETE ON content_packages BEGIN
          SELECT RAISE(ABORT, 'content packages are append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS content_reviews_no_update
        BEFORE UPDATE ON content_reviews BEGIN
          SELECT RAISE(ABORT, 'content reviews are append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS content_reviews_no_delete
        BEFORE DELETE ON content_reviews BEGIN
          SELECT RAISE(ABORT, 'content reviews are append-only');
        END;
        """)
        self.db.commit()

    @staticmethod
    def _validate_document(document: Mapping[str, Any]) -> dict[str, str]:
        if not isinstance(document, Mapping):
            raise TypeError("document must be a mapping")
        if document.get("state") != "APPROVED":
            raise ValueError("source document must be APPROVED before content generation")
        result = {
            "document_id": _text(document.get("document_id"), "document_id", 100),
            "title": _text(document.get("title"), "document title", 500),
            "content_hash": _text(document.get("content_hash"), "content_hash", 128),
            "provenance": _text(document.get("provenance"), "provenance", 2_000),
            "content": _text(document.get("content"), "source content", MAX_SOURCE_CHARS),
        }
        actual_hash = sha256(result["content"].encode("utf-8")).hexdigest()
        if actual_hash != result["content_hash"]:
            raise ValueError("source content hash mismatch")
        return result

    @staticmethod
    def _validate_claims(claims: list[Mapping[str, Any]], document_id: str) -> dict[str, str]:
        if not isinstance(claims, list) or not claims:
            raise ValueError("at least one approved claim is required")
        approved: dict[str, str] = {}
        for item in claims:
            if not isinstance(item, Mapping) or item.get("state") != "APPROVED":
                raise ValueError("only explicitly APPROVED claims may enter a content package")
            if item.get("document_id") != document_id:
                raise ValueError("claim must belong to the same approved source document")
            claim_id = _text(item.get("claim_id"), "claim_id", 100)
            statement = _text(item.get("statement"), "claim statement", 4_000)
            if claim_id in approved:
                raise ValueError("duplicate claim_id")
            approved[claim_id] = statement
        return approved

    @staticmethod
    def _validate_refs_and_quotes(block: Mapping[str, Any], approved: dict[str, str],
                                  source_content: str, label: str) -> None:
        refs = block.get("claim_refs")
        quotes = block.get("source_quotes")
        if not isinstance(refs, list) or not refs:
            raise ValueError(f"{label} must include claim_refs")
        if any(not isinstance(ref, str) or ref not in approved for ref in refs):
            raise ValueError(f"{label} references a claim that is not approved")
        if not isinstance(quotes, list) or not quotes:
            raise ValueError(f"{label} must include verbatim source_quotes")
        for quote in quotes:
            quote = _text(quote, f"{label} source quote", 1_000)
            if quote not in source_content:
                raise ValueError(f"{label} contains a quote not found verbatim in the source")

    @classmethod
    def _validate_model_payload(cls, payload: Any, approved: dict[str, str],
                                source_content: str) -> dict[str, Any]:
        if not isinstance(payload, dict) or set(payload) != {"youtube", "vishnu_ananta"}:
            raise ValueError("model output must contain exactly youtube and vishnu_ananta objects")

        youtube = payload["youtube"]
        if not isinstance(youtube, dict):
            raise ValueError("youtube output must be an object")
        youtube = {
            "title": _text(youtube.get("title"), "YouTube title", 200),
            "hook": _text(youtube.get("hook"), "YouTube hook", 2_000),
            "description": _text(youtube.get("description"), "YouTube description", 4_000),
            "sections": youtube.get("sections"),
        }
        if not isinstance(youtube["sections"], list) or not 1 <= len(youtube["sections"]) <= MAX_SECTIONS:
            raise ValueError("YouTube sections must contain 1 to 12 items")
        clean_sections = []
        for index, section in enumerate(youtube["sections"], 1):
            if not isinstance(section, dict):
                raise ValueError("YouTube section must be an object")
            clean = {
                "heading": _text(section.get("heading"), f"YouTube section {index} heading", 200),
                "narration": _text(section.get("narration"), f"YouTube section {index} narration", 4_000),
                "claim_refs": section.get("claim_refs"),
                "source_quotes": section.get("source_quotes"),
            }
            cls._validate_refs_and_quotes(clean, approved, source_content, f"YouTube section {index}")
            clean_sections.append(clean)
        youtube["sections"] = clean_sections

        vishnu = payload["vishnu_ananta"]
        if not isinstance(vishnu, dict):
            raise ValueError("vishnu_ananta output must be an object")
        vishnu = {
            "module_title": _text(vishnu.get("module_title"), "VISHNU ANANTA title", 200),
            "summary": _text(vishnu.get("summary"), "VISHNU ANANTA summary", 2_000),
            "scenes": vishnu.get("scenes"),
        }
        if not isinstance(vishnu["scenes"], list) or not 1 <= len(vishnu["scenes"]) <= MAX_SCENES:
            raise ValueError("VISHNU ANANTA scenes must contain 1 to 12 items")
        clean_scenes = []
        for index, scene in enumerate(vishnu["scenes"], 1):
            if not isinstance(scene, dict):
                raise ValueError("VISHNU ANANTA scene must be an object")
            dialogue = scene.get("dialogue", [])
            if not isinstance(dialogue, list) or any(not isinstance(line, str) for line in dialogue):
                raise ValueError("scene dialogue must be a list of strings")
            clean = {
                "scene_title": _text(scene.get("scene_title"), f"scene {index} title", 200),
                "narration": _text(scene.get("narration"), f"scene {index} narration", 4_000),
                "visual_description": _text(scene.get("visual_description"), f"scene {index} visual description", 2_000),
                "dialogue": [_text(line, f"scene {index} dialogue", 1_000) for line in dialogue[:12]],
                "claim_refs": scene.get("claim_refs"),
                "source_quotes": scene.get("source_quotes"),
            }
            cls._validate_refs_and_quotes(clean, approved, source_content, f"VISHNU ANANTA scene {index}")
            clean_scenes.append(clean)
        vishnu["scenes"] = clean_scenes
        vishnu["visualization_status"] = "ARTISTIC_RECONSTRUCTION_NOT_HISTORICAL_RECORD"
        vishnu["devotional_respect"] = "Respect the source tradition; do not claim the visualization is a recording."
        return {"youtube": youtube, "vishnu_ananta": vishnu}

    def generate(self, *, document: Mapping[str, Any], approved_claims: list[Mapping[str, Any]],
                 gateway: Any, request: Any, model_id: str) -> dict[str, Any]:
        """Generate a linked pair of drafts. The configured model output stays unverified."""
        source = self._validate_document(document)
        claims = self._validate_claims(approved_claims, source["document_id"])
        model_id = _text(model_id, "model_id", 200)
        prompt = (
            "Create two coordinated draft outputs from the same approved research record. "
            "Return strict JSON only with exactly two keys: youtube and vishnu_ananta. "
            "Each YouTube section and each VISHNU ANANTA scene must contain claim_refs "
            "(only IDs from the approved list) and source_quotes (exact contiguous excerpts "
            "copied character-for-character from the source text). Do not invent quotations. "
            "Do not add factual claims unsupported by the approved claims. YouTube fields: "
            "title, hook, description, sections[{heading,narration,claim_refs,source_quotes}]. "
            "VISHNU ANANTA fields: module_title, summary, scenes[{scene_title,narration,"
            "visual_description,dialogue,claim_refs,source_quotes}]. Keep devotional narration "
            "respectful. Mark uncertain dramatization as artistic reconstruction. "
            f"SOURCE_TITLE: {source['title']}\nSOURCE_PROVENANCE: {source['provenance']}\n"
            f"APPROVED_CLAIMS: {_canonical(claims)}\nSOURCE_TEXT:\n{source['content']}"
        )
        response = gateway.generate(request=request, prompt=prompt)
        if not isinstance(response, dict) or response.get("status") != "SUCCEEDED":
            return {"status": "MODEL_UNAVAILABLE", "generated": False,
                    "model_result": response if isinstance(response, dict) else {"status": "INVALID_GATEWAY_RESPONSE"}}
        raw = response.get("output")
        if not isinstance(raw, str):
            raise ValueError("model gateway output must be text")
        try:
            decoded = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("model output is not valid JSON") from exc
        outputs = self._validate_model_payload(decoded, claims, source["content"])
        package = {
            "package_id": str(uuid.uuid4()),
            "status": "DRAFT_UNVERIFIED",
            "source_document_id": source["document_id"],
            "source_content_hash": source["content_hash"],
            "source_title": source["title"],
            "source_provenance": source["provenance"],
            "model_id": model_id,
            "model_output_trust": "UNVERIFIED_MODEL_OUTPUT",
            "youtube": outputs["youtube"],
            "vishnu_ananta": outputs["vishnu_ananta"],
            "publish_allowed": False,
            "export_allowed": False,
            "created_at": _now(),
        }
        digest = sha256(_canonical(package).encode("utf-8")).hexdigest()
        stored = dict(package)
        stored["artifact_sha256"] = digest
        with self.db:
            self.db.execute(
                "INSERT INTO content_packages VALUES(?,?,?,?,?,?,?)",
                (package["package_id"], source["document_id"], source["content_hash"],
                 model_id, _canonical(stored), digest, package["created_at"]),
            )
        return stored

    def get_package(self, package_id: str) -> dict[str, Any]:
        row = self.db.execute(
            "SELECT package_json FROM content_packages WHERE package_id=?", (package_id,)
        ).fetchone()
        if row is None:
            raise KeyError("unknown content package")
        return json.loads(row["package_json"])

    def record_review(self, package_id: str, *, reviewer: str, decision: str,
                      notes: str = "") -> dict[str, Any]:
        self.get_package(package_id)
        reviewer = _text(reviewer, "reviewer", 200)
        if decision not in DECISIONS:
            raise ValueError("unsupported review decision")
        if not isinstance(notes, str) or len(notes) > 4_000:
            raise ValueError("review notes must be text up to 4000 characters")
        review = {
            "review_id": str(uuid.uuid4()), "package_id": package_id,
            "reviewer": reviewer, "decision": decision, "notes": notes,
            "created_at": _now(),
        }
        with self.db:
            self.db.execute(
                "INSERT INTO content_reviews VALUES(?,?,?,?,?,?)",
                (review["review_id"], package_id, reviewer, decision, notes, review["created_at"]),
            )
        return review

    def list_reviews(self, package_id: str) -> list[dict[str, Any]]:
        self.get_package(package_id)
        rows = self.db.execute(
            "SELECT * FROM content_reviews WHERE package_id=? ORDER BY created_at, review_id",
            (package_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def close(self) -> None:
        self.db.close()
