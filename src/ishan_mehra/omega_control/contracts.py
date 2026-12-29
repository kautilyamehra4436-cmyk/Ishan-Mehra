"""Typed contracts for the OMEGA control-plane prototype."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Decision(str, Enum):
    ALLOW = "ALLOW"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    DENY = "DENY"


class TaskStatus(str, Enum):
    PROPOSED = "PROPOSED"
    POLICY_CHECKED = "POLICY_CHECKED"
    RUNNING = "RUNNING"
    VERIFYING = "VERIFYING"
    PASS = "PASS"
    FAIL = "FAIL"
    BLOCKED = "BLOCKED"
    NOT_TESTED = "NOT_TESTED"


class Action(str, Enum):
    READ_REPOSITORY = "read_repository"
    READ_PULL_REQUEST = "read_pull_request"
    READ_CI_STATUS = "read_ci_status"
    RESEARCH = "research"
    PROPOSE_CODE = "propose_code"
    CREATE_ISOLATED_BRANCH = "create_isolated_branch"
    RUN_TESTS = "run_tests"
    CREATE_DRAFT_PULL_REQUEST = "create_draft_pull_request"
    WRITE_EXISTING_BRANCH = "write_existing_branch"
    MERGE_PULL_REQUEST = "merge_pull_request"
    DEPLOY = "deploy"
    CHANGE_POLICY = "change_policy"
    CHANGE_IDENTITY_OR_CREDENTIALS = "change_identity_or_credentials"
    FINANCIAL_ACTION = "financial_action"
    DELETE_OR_OVERWRITE = "delete_or_overwrite"


@dataclass(frozen=True)
class PolicyResult:
    action: str
    decision: Decision
    reason: str
    policy_version: str = "1.0"


@dataclass
class TaskRecord:
    task_id: str
    action: str
    status: TaskStatus = TaskStatus.PROPOSED
    owner: str = "ROOT_OWNER"
    details: dict[str, Any] = field(default_factory=dict)
    verification_evidence: list[str] = field(default_factory=list)
