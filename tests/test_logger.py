from unittest.mock import MagicMock, patch

from tool_manager.cli import main
from tool_manager.installer import ToolInstaller
from tool_manager.logger import clear_logs, get_recent_logs, log_action
from tool_manager.models import ToolDefinition


def test_log_action_format_and_persistence(tmp_path):
    log_file = tmp_path / "test_activity.log"

    entry = log_action("INSTALL_DRY_RUN", "ghdl", "SUCCESS", "Simulated apt-get install", log_file=log_file)
    assert "[SUCCESS]" in entry
    assert "[INSTALL_DRY_RUN " in entry
    assert "tool=ghdl" in entry
    assert "Simulated apt-get install" in entry

    assert log_file.exists()
    content = log_file.read_text(encoding="utf-8")
    assert entry in content


def test_get_recent_logs_limit(tmp_path):
    log_file = tmp_path / "test_activity.log"

    for i in range(10):
        log_action(f"ACTION_{i}", f"tool_{i}", "INFO", f"detail {i}", log_file=log_file)

    recent = get_recent_logs(max_lines=3, log_file=log_file)
    assert len(recent) == 3
    assert "ACTION_7" in recent[0]
    assert "ACTION_8" in recent[1]
    assert "ACTION_9" in recent[2]


def test_clear_logs(tmp_path):
    log_file = tmp_path / "test_activity.log"
    log_action("TEST_ACTION", "kicad", "INFO", "Initial", log_file=log_file)
    assert len(get_recent_logs(log_file=log_file)) == 1

    success = clear_logs(log_file=log_file)
    assert success is True
    assert len(get_recent_logs(log_file=log_file)) == 0


def test_installer_records_log(tmp_path):
    log_file = tmp_path / "activity.log"
    tools = {
        "ghdl": ToolDefinition(
            key="ghdl",
            name="GHDL",
            description="VHDL",
            category="hdl",
            executable="ghdl",
            version_command=("ghdl", "--version"),
            additional_paths=(),
            minimum_version="1.0.0",
            installation={"strategy": "apt"},
            dependencies={},
        )
    }

    mock_backend = MagicMock()
    mock_backend.is_available.return_value = True
    mock_backend.install.return_value = MagicMock(
        success=True, command="apt-get install ghdl", detail="Dry run", exit_code=0, stderr=""
    )

    with patch.dict("os.environ", {"ESIM_TOOLS_LOG_DIR": str(tmp_path)}):
        installer = ToolInstaller(tools, backends={"apt": mock_backend})
        installer.install("ghdl", dry_run=True)

        logs = get_recent_logs(log_file=log_file)
        assert any("INSTALL_DRY_RUN" in line and "ghdl" in line for line in logs)


def test_cli_log_command(capsys, tmp_path):
    log_file = tmp_path / "activity.log"
    with patch.dict("os.environ", {"ESIM_TOOLS_LOG_DIR": str(tmp_path)}):
        # Empty log
        exit_code = main(["log"])
        assert exit_code == 0
        captured = capsys.readouterr().out
        assert "No action log entries found" in captured

        # Populate entry
        log_action("TEST_CLI", "ngspice", "SUCCESS", "CLI log test", log_file=log_file)
        exit_code = main(["log"])
        assert exit_code == 0
        captured = capsys.readouterr().out
        assert "TEST_CLI" in captured
        assert "ngspice" in captured

        # Clear log
        exit_code = main(["log", "--clear"])
        assert exit_code == 0
        captured = capsys.readouterr().out
        assert "Action log cleared" in captured

