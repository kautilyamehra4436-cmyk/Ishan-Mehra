from ishan_mehra.phantom_engine import Mode, PhantomEngine, Task, TaskState


def test_ghost_requires_owner_authentication():
    engine = PhantomEngine()
    assert engine.enter_ghost() is False
    assert engine.mode == Mode.NORMAL


def test_summon_and_return():
    engine = PhantomEngine()
    engine.authenticate_owner(True)
    assert engine.enter_ghost() is True
    assert engine.summon() is True
    assert engine.mode == Mode.PHANTOM
    engine.return_to_normal()
    assert engine.mode == Mode.NORMAL


def test_magic_visuals_require_permission():
    engine = PhantomEngine()
    engine.authenticate_owner(True)
    assert engine.activate_magic_visuals() is False
    engine.set_permissions({"visual_effects"})
    assert engine.activate_magic_visuals() is True
    assert engine.mode == Mode.MAGIC


def test_background_task_requires_permission_and_approval():
    engine = PhantomEngine()
    engine.authenticate_owner(True)
    engine.add_task(Task("research-1", TaskState.QUEUED, True, False))
    engine.set_permissions({"background_tasks"})
    assert engine.start_task("research-1") is False
    engine.add_task(Task("research-1", TaskState.QUEUED, True, True))
    assert engine.start_task("research-1") is True
    assert engine.tasks["research-1"].state == TaskState.RUNNING


def test_emergency_stop_blocks_task_start():
    engine = PhantomEngine()
    engine.authenticate_owner(True)
    engine.set_permissions({"background_tasks"})
    engine.add_task(Task("task-2", TaskState.QUEUED))
    engine.emergency_stop()
    assert engine.start_task("task-2") is False
