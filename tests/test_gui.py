from unittest.mock import MagicMock, patch

import pytest

from tool_manager.config_manager import ConfigManager
from tool_manager.gui import ESimToolManagerGUI, is_gui_available, launch_gui
from tool_manager.models import ToolDefinition


def make_dummy_tools():
    return {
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
        ),
        "nghdl": ToolDefinition(
            key="nghdl",
            name="NGHDL",
            description="NGHDL",
            category="simulation",
            executable="nghdl",
            version_command=("nghdl", "--version"),
            additional_paths=(),
            minimum_version=None,
            installation={"strategy": "esim_nghdl"},
            dependencies={"ghdl": "1.0.0"},
        ),
    }


def test_is_gui_available_no_display():
    with patch("sys.platform", "linux"), patch.dict("os.environ", {}, clear=True):
        available, msg = is_gui_available()
        assert available is False
        assert "No graphical display detected" in msg


def test_launch_gui_when_unavailable():
    with patch("tool_manager.gui.is_gui_available", return_value=(False, "Mocked headless server")):
        tools = make_dummy_tools()
        cfg_mgr = MagicMock(spec=ConfigManager)
        exit_code = launch_gui(tools, cfg_mgr)
        assert exit_code == 1


def test_gui_class_methods(tmp_path):
    mock_root = MagicMock()
    vars_store = {}
    mock_root.tk.globalsetvar = lambda name, value: vars_store.__setitem__(name, value)
    mock_root.tk.globalgetvar = lambda name: vars_store.get(name, "")

    tools = make_dummy_tools()
    cfg_mgr = ConfigManager(tmp_path / "cfg.json")

    with patch("tool_manager.gui.inspect_tool") as mock_inspect:
        from tool_manager.models import ToolResult, ToolStatus

        mock_inspect.return_value = ToolResult(
            tool=tools["ghdl"],
            status=ToolStatus.INSTALLED,
            executable_path="/usr/bin/ghdl",
            version="5.0.1",
        )

        app = ESimToolManagerGUI(mock_root, tools, cfg_mgr)
        app.on_scan_tools()

        assert app.card_vars["total"].get() == "2"
        assert app.card_vars["found"].get() == "2"
        assert app.card_vars["missing"].get() == "0"

