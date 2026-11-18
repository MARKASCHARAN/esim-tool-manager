import json
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

from tool_manager.cli import main
from tool_manager.config_manager import ConfigManager
from tool_manager.detection import find_executable, inspect_tool
from tool_manager.models import (
    ConfigValidationStatus,
    ToolDefinition,
    ToolResult,
    ToolStatus,
)


def make_sample_tool(key: str = "ghdl") -> ToolDefinition:
    return ToolDefinition(
        key=key,
        name=key.upper(),
        description="description",
        category="eda",
        executable=key,
        version_command=(key, "--version"),
        additional_paths=(),
        minimum_version=None,
        installation={},
        dependencies={},
    )


def test_config_manager_load_save(tmp_path):
    cfg_file = tmp_path / "config.json"
    mgr = ConfigManager(cfg_file)

    assert mgr.get_custom_paths() == {}
    assert mgr.get_environment() == {}

    mgr.set_custom_path("ghdl", "/usr/local/bin/ghdl")
    mgr.set_environment_variable("GHDL_PREFIX", "/opt/ghdl")

    mgr2 = ConfigManager(cfg_file)
    assert mgr2.get_custom_path("ghdl") == str(Path("/usr/local/bin/ghdl").resolve())
    assert mgr2.get_environment() == {"GHDL_PREFIX": "/opt/ghdl"}


def test_config_manager_remove_path_and_env(tmp_path):
    cfg_file = tmp_path / "config.json"
    mgr = ConfigManager(cfg_file)

    mgr.set_custom_path("ngspice", "/usr/bin/ngspice")
    mgr.set_environment_variable("SPICE_LIB_DIR", "/usr/share/ngspice")

    assert mgr.remove_custom_path("ngspice") is True
    assert mgr.remove_custom_path("ngspice") is False
    assert mgr.get_custom_path("ngspice") is None

    assert mgr.remove_environment_variable("SPICE_LIB_DIR") is True
    assert mgr.remove_environment_variable("SPICE_LIB_DIR") is False
    assert "SPICE_LIB_DIR" not in mgr.get_environment()


def test_find_executable_custom_path_precedence(tmp_path):
    custom_bin = tmp_path / "custom_ghdl"
    custom_bin.write_text("#!/bin/sh\n")
    custom_bin.chmod(0o755)

    tool = make_sample_tool("ghdl")

    # With custom_path provided, it returns the custom executable
    found = find_executable(tool, custom_path=str(custom_bin))
    assert found == str(custom_bin.resolve())


def test_validate_configuration_not_found(tmp_path):
    cfg_file = tmp_path / "config.json"
    mgr = ConfigManager(cfg_file)
    mgr.set_custom_path("ghdl", str(tmp_path / "nonexistent_binary"))

    tools = {"ghdl": make_sample_tool("ghdl")}
    results = mgr.validate_configuration(tools)

    assert len(results) == 1
    assert results[0].status == ConfigValidationStatus.NOT_FOUND


def test_validate_configuration_not_executable(tmp_path):
    non_exec = tmp_path / "not_exec.txt"
    non_exec.write_text("text file")
    non_exec.chmod(0o644)

    cfg_file = tmp_path / "config.json"
    mgr = ConfigManager(cfg_file)
    mgr.set_custom_path("ghdl", str(non_exec))

    tools = {"ghdl": make_sample_tool("ghdl")}
    results = mgr.validate_configuration(tools)

    assert len(results) == 1
    assert results[0].status == ConfigValidationStatus.NOT_EXECUTABLE


def test_validate_configuration_valid_executable(tmp_path):
    import sys

    cfg_file = tmp_path / "config.json"
    mgr = ConfigManager(cfg_file)
    mgr.set_custom_path("ghdl", sys.executable)

    tools = {
        "ghdl": ToolDefinition(
            key="ghdl",
            name="GHDL",
            description="VHDL",
            category="hdl",
            executable="ghdl",
            version_command=(sys.executable, "--version"),
            additional_paths=(),
            minimum_version="1.0.0",
            installation={"strategy": "apt"},
            dependencies={},
        )
    }
    results = mgr.validate_configuration(tools)

    assert len(results) == 1
    assert results[0].status == ConfigValidationStatus.VALID
    assert results[0].detected_version is not None


def test_cli_config_commands(tmp_path, capsys):
    cfg_file = tmp_path / "user_config.json"
    tools_file = tmp_path / "tools.json"
    tools_file.write_text(json.dumps({"ghdl": {
        "name": "GHDL",
        "description": "VHDL",
        "category": "hdl",
        "executable": "ghdl",
        "version_command": ["ghdl", "--version"]
    }}))

    # set-path
    exit_code = main(["--registry", str(tools_file), "--config", str(cfg_file), "config", "set-path", "ghdl", "/bin/sh"])
    assert exit_code == 0
    capsys.readouterr()

    # show
    exit_code = main(["--registry", str(tools_file), "--config", str(cfg_file), "config", "show"])
    assert exit_code == 0
    captured = capsys.readouterr().out
    assert "ghdl" in captured

    # reset
    exit_code = main(["--registry", str(tools_file), "--config", str(cfg_file), "config", "reset", "ghdl"])
    assert exit_code == 0
    capsys.readouterr()

    # show after reset
    exit_code = main(["--registry", str(tools_file), "--config", str(cfg_file), "config", "show", "--json"])
    assert exit_code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["custom_paths"] == {}
