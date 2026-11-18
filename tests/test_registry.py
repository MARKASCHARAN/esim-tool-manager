import json
from pathlib import Path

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


def test_registry_loads_production_tools_json():
    tools_path = Path(__file__).resolve().parents[1] / "config" / "tools.json"
    tools = ToolRegistry(tools_path).load()

    expected_tools = {
        "ngspice",
        "ghdl",
        "kicad",
        "nghdl",
        "verilator",
        "ngveri",
        "openmodelica",
    }
    assert expected_tools.issubset(set(tools.keys()))

    # Check NgVeri dependency structure
    assert "verilator" in tools["ngveri"].dependencies
    assert "ngspice" in tools["ngveri"].dependencies

    # Check OpenModelica properties
    assert tools["openmodelica"].executable == "omc"
    assert tools["openmodelica"].category == "modeling"
