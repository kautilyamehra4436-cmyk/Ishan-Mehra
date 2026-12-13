"""Repository-wide gate coverage audit.

This is a structural check, not a substitute for pytest or real-device testing.
Run with: python -m ishan_mehra.system_quality
"""
from __future__ import annotations

from importlib import import_module
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = {
    "Gate 1": ("src/ishan_mehra/control_plane.py", "tests/test_control_plane.py", "docs/GATE_1_APPROVAL_AUDIT_CONTROL_PLANE.md"),
    "Gate 2": ("src/ishan_mehra/persistent_memory.py", "tests/test_persistent_memory.py", "docs/GATE_2_PERSISTENT_MEMORY_ENGINE.md"),
    "Gate 3": ("src/ishan_mehra/task_orchestrator.py", "tests/test_task_orchestrator.py", "docs/GATE_3_TASK_ORCHESTRATOR.md"),
    "Gate 4": ("src/ishan_mehra/model_registry.py", "tests/test_model_registry.py", "docs/GATE_4_MODEL_AND_TOOL_ROUTING.md"),
    "Gate 5": ("src/ishan_mehra/research_engine.py", "tests/test_research_engine.py", "docs/GATE_5_EVIDENCE_FIRST_RESEARCH_ENGINE.md"),
    "Gate 6": ("src/ishan_mehra/knowledge_integration.py", "tests/test_knowledge_integration.py", "docs/GATE_6_RESEARCH_INGESTION_AND_KNOWLEDGE_INTEGRATION.md"),
    "Gate 7": ("src/ishan_mehra/public_source_acquirer.py", "tests/test_public_source_acquirer.py", "docs/GATE_7_PUBLIC_SOURCE_ACQUISITION.md"),
    "Gate 8": ("src/ishan_mehra/multi_source_verification.py", "tests/test_multi_source_verification.py", "docs/GATE_8_MULTI_SOURCE_CROSS_VERIFICATION.md"),
    "Gate 9": ("src/ishan_mehra/claim_extraction.py", "tests/test_claim_extraction.py", "docs/GATE_9_CLAIM_EXTRACTION_AND_MATCHING.md"),
    "Gate 10": ("src/ishan_mehra/ollama_adapter.py", "tests/test_ollama_adapter.py", "docs/GATE_10_LOCAL_MODEL_INTEGRATION.md"),
    "Gate 11": ("src/ishan_mehra/hybrid_intelligence.py", "tests/test_hybrid_intelligence.py", "docs/GATE_11_HYBRID_INTELLIGENCE.md"),
    "Gate 12": ("src/ishan_mehra/unified_content_pipeline.py", "tests/test_unified_content_pipeline.py", "docs/GATE_12_UNIFIED_CONTENT_PIPELINE.md"),
    "System integration": ("tests/test_research_pipeline_e2e.py", "tests/test_model_pipeline_e2e.py", "docs/SYSTEM_INTEGRATION_TEST_MATRIX.md", "docs/ALWAYS_ON_GATE_QUALITY_POLICY.md"),
}
MODULES = (
    "ishan_mehra.control_plane", "ishan_mehra.persistent_memory",
    "ishan_mehra.task_orchestrator", "ishan_mehra.model_registry",
    "ishan_mehra.tool_registry", "ishan_mehra.research_engine",
    "ishan_mehra.knowledge_integration", "ishan_mehra.public_source_acquirer",
    "ishan_mehra.multi_source_verification", "ishan_mehra.claim_extraction",
    "ishan_mehra.ollama_adapter", "ishan_mehra.hybrid_intelligence",
    "ishan_mehra.unified_content_pipeline",
)


def audit() -> dict:
    missing = [
        f"{gate}: {path}"
        for gate, paths in REQUIRED.items()
        for path in paths
        if not (ROOT / path).is_file()
    ]
    import_errors = []
    for module in MODULES:
        try:
            import_module(module)
        except Exception as exc:
            import_errors.append({"module": module, "error_type": type(exc).__name__})
    return {
        "status": "PASS" if not missing and not import_errors else "FAIL",
        "gate_count": 12,
        "missing_required_files": missing,
        "module_import_errors": import_errors,
        "scope": "File-presence and import audit only; pytest and external/device tests remain separate.",
    }


def main() -> int:
    import json
    result = audit()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
