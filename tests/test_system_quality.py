from ishan_mehra.system_quality import REQUIRED, audit


def test_all_gate_modules_tests_and_docs_are_present():
    result = audit()
    assert result["status"] == "PASS", result
    assert result["gate_count"] == len([key for key in REQUIRED if key.startswith("Gate ")])
    assert not result["missing_required_files"]
    assert not result["module_import_errors"]


def test_quality_manifest_covers_every_gate():
    assert [key for key in REQUIRED if key.startswith("Gate ")] == [
        f"Gate {number}" for number in range(1, 12)
    ]
