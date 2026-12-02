"""Allowlisted tool registry with schema checks and authenticated Gate 1 authorization."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping

from .control_plane import ApprovalLedger, CONSEQUENTIAL_ACTIONS

ToolHandler = Callable[[dict[str, Any]], Any]
_JSON_TYPES = {
    "object": dict, "string": str, "integer": int,
    "number": (int, float), "boolean": bool, "array": list,
}


@dataclass(frozen=True)
class ToolSpec:
    tool_id: str
    description: str
    input_schema: Mapping[str, Any]
    authorization_action: str
    side_effect: bool = False
    network_access: bool = False
    data_access: tuple[str, ...] = ()
    estimated_cost: float = 0.0

    def __post_init__(self) -> None:
        if not self.tool_id.strip() or not self.description.strip():
            raise ValueError("tool_id and description are required")
        if not self.authorization_action.strip():
            raise ValueError("authorization_action required")
        if self.estimated_cost < 0:
            raise ValueError("estimated_cost cannot be negative")
        if self.side_effect and self.authorization_action not in CONSEQUENTIAL_ACTIONS:
            raise ValueError("side-effect tools must use a consequential action requiring explicit approval")
        schema = self.input_schema
        if schema.get("type") != "object":
            raise ValueError("only object input schemas are supported")
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if not isinstance(properties, Mapping) or not isinstance(required, list):
            raise ValueError("invalid schema properties or required list")
        if any(key not in properties for key in required):
            raise ValueError("required field missing from properties")
        if any(value not in _JSON_TYPES for value in properties.values()):
            raise ValueError("unsupported schema field type")


class ToolRegistry:
    """Only reviewed, explicitly registered handlers can be invoked."""

    def __init__(self, approvals: ApprovalLedger) -> None:
        if not isinstance(approvals, ApprovalLedger):
            raise TypeError("ApprovalLedger required")
        self.approvals = approvals
        self._specs: dict[str, ToolSpec] = {}
        self._handlers: dict[str, ToolHandler] = {}

    def register(self, spec: ToolSpec, handler: ToolHandler) -> None:
        if not isinstance(spec, ToolSpec):
            raise TypeError("ToolSpec required")
        if not callable(handler):
            raise TypeError("handler must be callable")
        if spec.tool_id in self._specs:
            raise ValueError(f"tool already registered: {spec.tool_id}")
        self._specs[spec.tool_id] = spec
        self._handlers[spec.tool_id] = handler

    def list(self) -> tuple[ToolSpec, ...]:
        return tuple(self._specs[key] for key in sorted(self._specs))

    @staticmethod
    def _validate(spec: ToolSpec, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            raise TypeError("tool payload must be a dictionary")
        schema = spec.input_schema
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        missing = [key for key in required if key not in payload]
        if missing:
            raise ValueError(f"missing required fields: {', '.join(missing)}")
        if schema.get("additionalProperties", False) is False:
            unknown = sorted(set(payload) - set(properties))
            if unknown:
                raise ValueError(f"unknown fields: {', '.join(unknown)}")
        for key, value in payload.items():
            expected = properties.get(key)
            if expected is None:
                continue
            expected_type = _JSON_TYPES[expected]
            if expected == "integer" and isinstance(value, bool):
                raise TypeError(f"{key} must be integer")
            if expected == "number" and isinstance(value, bool):
                raise TypeError(f"{key} must be number")
            if not isinstance(value, expected_type):
                raise TypeError(f"{key} must be {expected}")

    def invoke(
        self,
        tool_id: str,
        payload: dict[str, Any],
        *,
        session_token: str,
        approval_id: str | None = None,
        emergency_stop: bool = False,
    ) -> dict[str, Any]:
        if self.approvals.authenticator.verify_session(session_token) is None:
            return {"status": "BLOCKED_AUTHENTICATION", "executed": False}
        spec = self._specs.get(tool_id)
        if spec is None:
            return {"status": "BLOCKED_UNKNOWN_TOOL", "executed": False}
        self._validate(spec, payload)
        decision = self.approvals.authorize(
            session_token=session_token,
            action=spec.authorization_action,
            payload=payload,
            approval_id=approval_id,
            emergency_stop=emergency_stop,
        )
        if not decision["authorized"]:
            return {
                "status": "BLOCKED_APPROVAL",
                "executed": False,
                "authorization": decision,
            }
        try:
            output = self._handlers[tool_id](dict(payload))
            return {
                "status": "SUCCEEDED",
                "executed": True,
                "output": output,
                "authorization": decision,
            }
        except Exception as exc:
            return {
                "status": "FAILED",
                "executed": True,
                "outcome_uncertain": True,
                "error_type": type(exc).__name__,
                "error": str(exc)[:500],
                "authorization": decision,
            }
