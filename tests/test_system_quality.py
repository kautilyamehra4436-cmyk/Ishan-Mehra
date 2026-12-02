from ishan_mehra.system_quality import REQUIRED, audit


def test_all_gate_modules_tests_and_docs_are_present():
    result = audit()
    assert result["status"] == "PASS", result
    gate_keys = [key for key in REQUIRED if key.startswith("Gate ")]
    assert result["gate_count"] == len(gate_keys)
    assert not result["missing_required_files"]
    assert not result["module_import_errors"]


def test_quality_manifest_covers_a_contiguous_gate_sequence():
    gate_numbers = sorted(int(key.split()[1]) for key in REQUIRED if key.startswith("Gate "))
    assert gate_numbers == list(range(1, max(gate_numbers) + 1))
