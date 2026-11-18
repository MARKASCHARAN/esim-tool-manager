from unittest.mock import MagicMock, patch

from tool_manager.backends.base import BackendExecutionResult, PackageManagerBackend
from tool_manager.installer import ToolInstaller
from tool_manager.models import ToolDefinition, ToolResult, ToolStatus


def make_sample_tools():
    return {
        "ghdl": ToolDefinition(
            key="ghdl",
            name="GHDL",
            description="VHDL simulator",
            category="hdl",
            executable="ghdl",
            version_command=("ghdl", "--version"),
            additional_paths=(),
            minimum_version=None,
            installation={"strategy": "apt", "package_name": "ghdl"},
        ),
        "ngspice": ToolDefinition(
            key="ngspice",
            name="Ngspice",
            description="SPICE simulator",
            category="simulation",
            executable="ngspice",
            version_command=("ngspice", "--version"),
            additional_paths=(),
            minimum_version=None,
            installation={
                "strategy": "esim_nghdl",
                "notes": "Do not install generic APT Ngspice by default.",
            },
        ),
    }


def test_installer_tool_not_found():
    installer = ToolInstaller(tools={})
    res = installer.install("unknown_tool")
    assert res.success is False
    assert "not defined in the registry" in res.detail


def test_installer_unsupported_strategy_policy():
    tools = make_sample_tools()
    installer = ToolInstaller(tools=tools)
    res = installer.install("ngspice")

    assert res.success is False
    assert "Unsupported installation strategy 'esim_nghdl'" in res.detail
    assert "Do not install generic APT Ngspice" in res.detail


def test_installer_dry_run():
    tools = make_sample_tools()
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.is_available.return_value = True
    mock_backend.install.return_value = BackendExecutionResult(
        success=True,
        command=("sudo", "apt-get", "install", "-y", "ghdl"),
        dry_run=True,
        detail="[DRY RUN] Would execute command",
    )

    installer = ToolInstaller(tools=tools, backends={"apt": mock_backend})
    res = installer.install("ghdl", dry_run=True)

    assert res.success is True
    assert res.dry_run is True
    assert res.command == ("sudo", "apt-get", "install", "-y", "ghdl")
    mock_backend.install.assert_called_once_with(package_name="ghdl", dry_run=True)


@patch("tool_manager.installer.inspect_tool")
def test_installer_successful_install_and_verification(mock_inspect):
    tools = make_sample_tools()
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.is_available.return_value = True
    mock_backend.install.return_value = BackendExecutionResult(
        success=True,
        command=("sudo", "apt-get", "install", "-y", "ghdl"),
        exit_code=0,
    )

    verified_tool_result = ToolResult(
        tool=tools["ghdl"],
        status=ToolStatus.INSTALLED,
        executable_path="/usr/bin/ghdl",
        version="5.0.1",
    )
    mock_inspect.return_value = verified_tool_result

    installer = ToolInstaller(tools=tools, backends={"apt": mock_backend})
    res = installer.install("ghdl", dry_run=False)

    assert res.success is True
    assert res.verification_result is not None
    assert res.verification_result.version == "5.0.1"
    assert "Successfully installed and verified" in res.detail


@patch("tool_manager.installer.inspect_tool")
def test_installer_post_install_verification_failure(mock_inspect):
    tools = make_sample_tools()
    mock_backend = MagicMock(spec=PackageManagerBackend)
    mock_backend.is_available.return_value = True
    mock_backend.install.return_value = BackendExecutionResult(
        success=True,
        command=("sudo", "apt-get", "install", "-y", "ghdl"),
        exit_code=0,
    )

    mock_inspect.return_value = ToolResult(
        tool=tools["ghdl"],
        status=ToolStatus.NOT_FOUND,
    )

    installer = ToolInstaller(tools=tools, backends={"apt": mock_backend})
    res = installer.install("ghdl", dry_run=False)

    assert res.success is False
    assert "verification failed" in res.detail

