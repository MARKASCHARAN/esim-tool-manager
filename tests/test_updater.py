from unittest.mock import MagicMock

from tool_manager.backends.base import BackendExecutionResult, PackageManagerBackend
from tool_manager.models import (
    ToolDefinition,
    ToolResult,
    ToolStatus,
    ToolUpdateStatus,
)
from tool_manager.updater import ToolUpdater, is_candidate_newer


def make_tool(key: str, strategy: str = "apt", pkg: str = "ghdl") -> ToolDefinition:
    return ToolDefinition(
        key=key,
        name=key.upper(),
        description="description",
        category="eda",
        executable=key,
        version_command=(key, "--version"),
        additional_paths=(),
        minimum_version=None,
        installation={"strategy": strategy, "package_name": pkg, "notes": "strategy notes"},
    )


def test_is_candidate_newer():
    assert is_candidate_newer("4.1.0", "5.0.1") is True
    assert is_candidate_newer("5.0.1", "5.0.1") is False
    assert is_candidate_newer("5.1.0", "5.0.1") is False
    assert is_candidate_newer("2.0", "10.0") is True


def test_check_update_available():
    tool = make_tool("ghdl")
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.get_candidate_version.return_value = "5.0.1"

    def mock_inspect(t):
        return ToolResult(tool=t, status=ToolStatus.INSTALLED, version="4.1.0")

    updater = ToolUpdater(tools={"ghdl": tool}, backends={"apt": mock_backend}, inspector=mock_inspect)
    check = updater.check_update("ghdl")

    assert check.status == ToolUpdateStatus.UPDATE_AVAILABLE
    assert check.installed_version == "4.1.0"
    assert check.candidate_version == "5.0.1"


def test_check_update_up_to_date():
    tool = make_tool("ghdl")
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.get_candidate_version.return_value = "5.0.1"

    def mock_inspect(t):
        return ToolResult(tool=t, status=ToolStatus.INSTALLED, version="5.0.1")

    updater = ToolUpdater(tools={"ghdl": tool}, backends={"apt": mock_backend}, inspector=mock_inspect)
    check = updater.check_update("ghdl")

    assert check.status == ToolUpdateStatus.UP_TO_DATE
    assert check.installed_version == "5.0.1"


def test_check_update_not_installed():
    tool = make_tool("ghdl")
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.get_candidate_version.return_value = "5.0.1"

    def mock_inspect(t):
        return ToolResult(tool=t, status=ToolStatus.NOT_FOUND)

    updater = ToolUpdater(tools={"ghdl": tool}, backends={"apt": mock_backend}, inspector=mock_inspect)
    check = updater.check_update("ghdl")

    assert check.status == ToolUpdateStatus.NOT_INSTALLED
    assert check.candidate_version == "5.0.1"


def test_check_update_unsupported_strategy():
    tool = make_tool("ngspice", strategy="esim_nghdl")
    updater = ToolUpdater(tools={"ngspice": tool})
    check = updater.check_update("ngspice")

    assert check.status == ToolUpdateStatus.UNSUPPORTED
    assert "strategy notes" in check.detail


def test_update_dry_run():
    tool = make_tool("ghdl")
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.is_available.return_value = True
    mock_backend.update.return_value = BackendExecutionResult(
        success=True,
        command=("sudo", "apt-get", "install", "--only-upgrade", "-y", "ghdl"),
        dry_run=True,
        detail="[DRY RUN] Would execute command",
    )

    updater = ToolUpdater(tools={"ghdl": tool}, backends={"apt": mock_backend})
    res = updater.update("ghdl", dry_run=True)

    assert res.success is True
    assert res.dry_run is True
    assert "--only-upgrade" in res.command
    mock_backend.update.assert_called_once_with(package_name="ghdl", dry_run=True)


def test_update_success_and_verification():
    tool = make_tool("ghdl")
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.is_available.return_value = True
    mock_backend.update.return_value = BackendExecutionResult(
        success=True,
        command=("sudo", "apt-get", "install", "--only-upgrade", "-y", "ghdl"),
        exit_code=0,
    )

    def mock_inspect(t):
        return ToolResult(tool=t, status=ToolStatus.INSTALLED, version="5.0.1", executable_path="/usr/bin/ghdl")

    updater = ToolUpdater(tools={"ghdl": tool}, backends={"apt": mock_backend}, inspector=mock_inspect)
    res = updater.update("ghdl", dry_run=False)

    assert res.success is True
    assert res.verification_result is not None
    assert res.verification_result.version == "5.0.1"
    assert "Successfully updated and verified" in res.detail


def test_update_report_to_dict():
    tool = make_tool("ghdl")
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.get_candidate_version.return_value = "5.0.1"

    def mock_inspect(t):
        return ToolResult(tool=t, status=ToolStatus.INSTALLED, version="4.1.0")

    updater = ToolUpdater(tools={"ghdl": tool}, backends={"apt": mock_backend}, inspector=mock_inspect)
    report = updater.check_all_updates()

    data = report.to_dict()
    assert data["updates_available"] == 1
    assert data["total_checked"] == 1
    assert data["checks"][0]["status"] == "update_available"
    assert data["checks"][0]["installed_version"] == "4.1.0"
    assert data["checks"][0]["candidate_version"] == "5.0.1"

