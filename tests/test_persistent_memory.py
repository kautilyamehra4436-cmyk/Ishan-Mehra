from datetime import datetime, timedelta, timezone
import json
import pytest

from ishan_mehra.persistent_memory import PersistentMemory


def test_round_trip_provenance_version_and_backup(tmp_path):
    path = tmp_path / "memory.sqlite3"
    with PersistentMemory(path) as memory:
        first = memory.put("owner-a", "personal", "goal", "main", {"target": "pilot"}, "user stated", confidence=.9)
        assert first["version"] == 1
        assert first["source"] == "user stated"
        second = memory.put("owner-a", "personal", "goal", "main", {"target": "launch"}, "user correction")
        assert second["version"] == 2
        assert memory.get("owner-a", "personal", "goal", "main")["value"]["target"] == "launch"
        backup = memory.export_json("owner-a", "personal")
    with PersistentMemory(tmp_path / "restored.sqlite3") as restored:
        assert restored.restore_json(backup, expected_owner_id="owner-a", expected_namespace="personal") == 1
        assert restored.get("owner-a", "personal", "goal", "main")["value"]["target"] == "launch"


def test_owner_and_namespace_isolation(tmp_path):
    with PersistentMemory(tmp_path / "m.sqlite3") as m:
        m.put("a", "private", "fact", "city", "Seoni", "user")
        assert m.get("b", "private", "fact", "city") is None
        assert m.get("a", "business", "fact", "city") is None


def test_expiry_and_search(tmp_path):
    with PersistentMemory(tmp_path / "m.sqlite3") as m:
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        m.put("a", "work", "note", "old", "expired value", "test", expires_at=past)
        m.put("a", "work", "note", "fresh", "current value", "operator")
        assert m.get("a", "work", "note", "old") is None
        assert [x["item_key"] for x in m.search("a", "work", "current")] == ["fresh"]


def test_rejects_secret_sensitivity_and_invalid_confidence(tmp_path):
    with PersistentMemory(tmp_path / "m.sqlite3") as m:
        with pytest.raises(ValueError):
            m.put("a", "x", "credential", "token", "abc", "user", sensitivity="secret")
        with pytest.raises(ValueError):
            m.put("a", "x", "fact", "k", "v", "user", confidence=2)


def test_restore_rejects_wrong_owner_or_bad_schema(tmp_path):
    with PersistentMemory(tmp_path / "m.sqlite3") as m:
        payload = json.dumps({"schema_version": 1, "owner_id": "other", "namespace": "x", "items": []})
        with pytest.raises(ValueError):
            m.restore_json(payload, expected_owner_id="owner", expected_namespace="x")
        with pytest.raises(ValueError):
            m.restore_json('{"schema_version":99}', expected_owner_id="owner", expected_namespace="x")


def test_soft_delete_and_revision_history(tmp_path):
    with PersistentMemory(tmp_path / "m.sqlite3") as m:
        m.put("a", "x", "fact", "k", "v1", "user")
        m.put("a", "x", "fact", "k", "v2", "correction")
        assert m.set_status("a", "x", "fact", "k", "deleted")
        assert m.get("a", "x", "fact", "k") is None
        assert len(m.list_items("a", "x", include_inactive=True)) == 1
        count = m.db.execute("SELECT COUNT(*) FROM memory_revisions").fetchone()[0]
        assert count == 1
