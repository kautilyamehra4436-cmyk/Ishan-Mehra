import subprocess
import sys

def test_package_module_entrypoint_runs_self_check():
    result = subprocess.run(
        [sys.executable, "-m", "ishan_mehra", "Run Ishan Mehra self-check"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert '"project": "Ishan Mehra"' in result.stdout
    assert '"status": "PLAN_READY"' in result.stdout
