import json

from tool_manager.registry import ToolRegistry


def test_registry_loads_three_tools(tmp_path):
    config = {
        key: {
            "name": key,
            "description": "test tool",
            "category": "test",
            "executable": key,
            "version_command": [key, "--version"],
        }
        for key in ("ngspice", "ghdl", "kicad")
    }
    path = tmp_path / "tools.json"
    path.write_text(json.dumps(config), encoding="utf-8")

    tools = ToolRegistry(path).load()

    assert set(tools) == {"ngspice", "ghdl", "kicad"}
    assert tools["ghdl"].version_command == ("ghdl", "--version")
