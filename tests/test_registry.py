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


def test_registry_loads_dependencies(tmp_path):
    config = {
        "tool_a": {
            "name": "Tool A",
            "description": "Composite tool",
            "category": "simulation",
            "executable": "tool_a",
            "version_command": ["tool_a", "--version"],
            "dependencies": {"ghdl": "1.0.0", "ngspice": None},
        },
        "tool_b": {
            "name": "Tool B",
            "description": "List deps",
            "category": "eda",
            "executable": "tool_b",
            "version_command": ["tool_b", "--version"],
            "dependencies": ["tool_a"],
        },
    }
    path = tmp_path / "tools.json"
    path.write_text(json.dumps(config), encoding="utf-8")

    tools = ToolRegistry(path).load()
    assert tools["tool_a"].dependencies == {"ghdl": "1.0.0", "ngspice": None}
    assert tools["tool_b"].dependencies == {"tool_a": None}
