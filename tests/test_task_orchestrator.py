import pytest

from ishan_mehra.control_plane import ApprovalLedger
from ishan_mehra.owner_auth import OwnerAuthenticator
from ishan_mehra.task_orchestrator import Task, TaskPlan, TaskOrchestrator


def make_plan():
    return TaskPlan(
        owner_id="owner-1",
        objective="Create a local report after calculating a value",
        tasks=(
            Task("report", "local_markdown_report", {"title": "Result", "content": "done"}, ("calc",)),
            Task("calc", "local_calculation", {"expression": "2+2"}),
        ),
    )


class LedgerContext:
    def __init__(self, tmp_path):
        self.tmp_path = tmp_path

    def __enter__(self):
        self.auth = OwnerAuthenticator(self.tmp_path / "auth.sqlite", iterations=100_000)
        self.auth.register_owner("owner-1", "correct-horse-battery")
        self.session = self.auth.authenticate("owner-1", "correct-horse-battery")
        assert self.session is not None
        self.ledger = ApprovalLedger(self.tmp_path / "ledger.sqlite", authenticator=self.auth)
        return self.ledger, self.session

    def __exit__(self, *_):
        self.ledger.close()
        self.auth.close()


def test_plan_orders_dependencies_and_dry_runs_by_default(tmp_path):
    with LedgerContext(tmp_path) as (ledger, session):
        with TaskOrchestrator(ledger, database=tmp_path / "tasks.sqlite") as runner:
            runner.register("local_calculation", lambda p: 4)
            runner.register("local_markdown_report", lambda p: p["title"] + ": " + p["content"])
            result = runner.run(make_plan(), session_token=session.token)
            assert result["execution_requested"] is False
            assert result["order"] == ["calc", "report"]
            assert set(result["statuses"].values()) == {"DRY_RUN_READY"}


def test_registered_low_risk_handlers_execute(tmp_path):
    with LedgerContext(tmp_path) as (ledger, session):
        with TaskOrchestrator(ledger, database=tmp_path / "tasks.sqlite") as runner:
            runner.register("local_calculation", lambda p: 4)
            runner.register("local_markdown_report", lambda p: "report")
            result = runner.run(make_plan(), session_token=session.token, execute=True)
            assert result["statuses"] == {"calc": "SUCCEEDED", "report": "SUCCEEDED"}
            assert result["results"]["calc"] == 4


def test_unknown_handler_blocks_and_dependent_skips(tmp_path):
    plan = TaskPlan("owner-1", "blocked", (
        Task("first", "unregistered_action", {}),
        Task("next", "local_calculation", {"expression": "1+1"}, ("first",)),
    ))
    with LedgerContext(tmp_path) as (ledger, session):
        with TaskOrchestrator(ledger, database=tmp_path / "tasks.sqlite") as runner:
            runner.register("local_calculation", lambda p: 2)
            result = runner.run(plan, session_token=session.token, execute=True)
            assert result["statuses"]["first"] == "BLOCKED_NO_HANDLER"
            assert result["statuses"]["next"] == "SKIPPED_DEPENDENCY_FAILED"


def test_consequential_action_requires_exact_approval(tmp_path):
    plan = TaskPlan("owner-1", "send only with owner approval", (
        Task("send", "send_message", {"recipient": "test", "body": "hello"}),
    ))
    with LedgerContext(tmp_path) as (ledger, session):
        with TaskOrchestrator(ledger, database=tmp_path / "tasks.sqlite") as runner:
            runner.register("send_message", lambda p: "sent")
            denied = runner.run(plan, session_token=session.token, execute=True)
            assert denied["statuses"]["send"] == "BLOCKED_APPROVAL"
            approval = ledger.grant(
                session_token=session.token, action="send_message",
                payload={"recipient": "test", "body": "hello"},
            )
            allowed = runner.run(
                plan, session_token=session.token, execute=True,
                approval_ids={"send": approval.approval_id},
            )
            assert allowed["statuses"]["send"] == "SUCCEEDED"


def test_emergency_stop_and_audit(tmp_path):
    plan = TaskPlan("owner-1", "halt", (Task("calc", "local_calculation", {"expression": "1+1"}),))
    with LedgerContext(tmp_path) as (ledger, session):
        with TaskOrchestrator(ledger, database=tmp_path / "tasks.sqlite") as runner:
            runner.register("local_calculation", lambda p: 2)
            result = runner.run(plan, session_token=session.token, execute=True, emergency_stop=True)
            assert result["statuses"]["calc"] == "BLOCKED_APPROVAL"
            assert runner.events(plan.plan_id, session_token=session.token)[0]["status"] == "BLOCKED_APPROVAL"


def test_task_plan_owner_string_cannot_impersonate_authenticated_owner(tmp_path):
    plan = TaskPlan("attacker", "try to impersonate", (Task("x", "local_calculation", {"expression": "1+1"}),))
    with LedgerContext(tmp_path) as (ledger, session):
        with TaskOrchestrator(ledger, database=tmp_path / "tasks.sqlite") as runner:
            runner.register("local_calculation", lambda p: 2)
            with pytest.raises(PermissionError):
                runner.run(plan, session_token=session.token, execute=True)


def test_task_events_are_owner_scoped_and_require_authentication(tmp_path):
    plan = make_plan()
    with LedgerContext(tmp_path) as (ledger, session):
        with TaskOrchestrator(ledger, database=tmp_path / "tasks.sqlite") as runner:
            runner.register("local_calculation", lambda p: 4)
            runner.register("local_markdown_report", lambda p: "report")
            runner.run(plan, session_token=session.token)
            with pytest.raises(PermissionError):
                runner.events(plan.plan_id, session_token="forged")


def test_rejects_duplicate_and_cyclic_plans():
    with pytest.raises(ValueError):
        TaskPlan("owner", "duplicate", (Task("x", "local_calculation", {}), Task("x", "local_calculation", {})))
    with pytest.raises(ValueError):
        TaskPlan("owner", "cycle", (Task("x", "local_calculation", {}, ("y",)), Task("y", "local_calculation", {}, ("x",))))
