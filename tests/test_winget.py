from unittest.mock import MagicMock, patch

from tool_manager.backends.winget import WingetBackend
from tool_manager.detection import find_executable
from tool_manager.installer import ToolInstaller
from tool_manager.models import ToolDefinition
from tool_manager.updater import ToolUpdater


def test_winget_name():
    backend = WingetBackend()
    assert backend.name == "winget"


def test_winget_dry_run_install():
    backend = WingetBackend(binary="C:\\Windows\\System32\\winget.exe")
    result = backend.install("KiCad.KiCad", dry_run=True)

    assert result.success is True
    assert result.dry_run is True
    assert "--id" in result.command
    assert "KiCad.KiCad" in result.command
    assert "[DRY RUN]" in result.detail


def test_winget_dry_run_update():
    backend = WingetBackend(binary="winget")
    result = backend.update("GHDL.GHDL", dry_run=True)

    assert result.success is True
    assert result.dry_run is True
    assert "upgrade" in result.command
    assert "GHDL.GHDL" in result.command


@patch("subprocess.run")
def test_winget_install_success(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="Successfully installed", stderr="")
    backend = WingetBackend(binary="winget")
    result = backend.install("KiCad.KiCad", dry_run=False)

    assert result.success is True
    assert result.exit_code == 0


@patch("subprocess.run")
def test_winget_install_failure(mock_run):
    mock_run.return_value = MagicMock(returncode=1603, stdout="", stderr="Fatal error during installation")
    backend = WingetBackend(binary="winget")
    result = backend.install("KiCad.KiCad", dry_run=False)

    assert result.success is False
    assert result.exit_code == 1603
    assert "code 1603" in result.detail


@patch("subprocess.run")
def test_winget_get_candidate_version(mock_run):
    sample_show = """Found KiCad [KiCad.KiCad]
Version: 8.0.2
Publisher: KiCad Developers
Author: KiCad
"""
    mock_run.return_value = MagicMock(returncode=0, stdout=sample_show)
    backend = WingetBackend(binary="winget")
    version = backend.get_candidate_version("KiCad.KiCad")

    assert version == "8.0.2"


@patch("subprocess.run")
def test_winget_is_installed(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="KiCad.KiCad 8.0.1 winget")
    backend = WingetBackend(binary="winget")
    assert backend.is_installed("KiCad.KiCad") is True

    mock_run.return_value = MagicMock(returncode=1, stdout="No package found")
    assert backend.is_installed("Nonexistent.Package") is False


def test_installer_with_winget_backend():
    tool = ToolDefinition(
        key="kicad",
        name="KiCad",
        description="EDA",
        category="eda",
        executable="kicad-cli",
        version_command=("kicad-cli", "version"),
        additional_paths=(),
        minimum_version=None,
        installation={"strategy": "apt", "winget_id": "KiCad.KiCad"},
    )
    installer = ToolInstaller(tools={"kicad": tool})
    res = installer.install("kicad", dry_run=True, backend_name="winget")

    assert res.success is True
    assert res.dry_run is True
    assert "KiCad.KiCad" in res.command
    assert "winget" in res.command[0]


def test_updater_with_winget_backend():
    tool = ToolDefinition(
        key="kicad",
        name="KiCad",
        description="EDA",
        category="eda",
        executable="kicad-cli",
        version_command=("kicad-cli", "version"),
        additional_paths=(),
        minimum_version=None,
        installation={"strategy": "apt", "winget_id": "KiCad.KiCad"},
    )
    updater = ToolUpdater(tools={"kicad": tool})
    res = updater.update("kicad", dry_run=True, backend_name="winget")

    assert res.success is True
    assert res.dry_run is True
    assert "upgrade" in res.command
    assert "KiCad.KiCad" in res.command


def test_find_executable_with_exe_suffix(tmp_path):
    exe_file = tmp_path / "mock_tool.exe"
    exe_file.write_text("binary content")

    tool = ToolDefinition(
        key="mock",
        name="Mock",
        description="test",
        category="eda",
        executable="mock_tool",
        version_command=("mock_tool", "--version"),
        additional_paths=(str(tmp_path / "mock_tool"),),
        minimum_version=None,
        installation={},
    )

    with patch("platform.system", return_value="Windows"):
        found = find_executable(tool)
        assert found == str(exe_file.resolve())

