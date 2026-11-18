import json
from unittest.mock import MagicMock

from tool_manager.dependency import (
    DependencyValidator,
    detect_cycles,
    is_version_compatible,
    parse_version_tuple,
)
from tool_manager.models import (
    DependencyStatus,
    ToolDefinition,
    ToolResult,
    ToolStatus,
)


def make_tool(key: str, name: str, deps: dict | None = None) -> ToolDefinition:
    return ToolDefinition(
        key=key,
        name=name,
        description=f"{name} description",
        category="eda",
        executable=key,
        version_command=(key, "--version"),
        additional_paths=(),
        minimum_version=None,
        installation={},
        dependencies=deps or {},
    )


def test_parse_version_tuple():
    assert parse_version_tuple("5.0.1") == (5, 0, 1)
    assert parse_version_tuple("ngspice-38") == (38,)
    assert parse_version_tuple("v2.10.4-rc1") == (2, 10, 4, 1)
    assert parse_version_tuple("no-version") == (0,)


def test_is_version_compatible():
    assert is_version_compatible("5.0.1", "1.0.0") is True
    assert is_version_compatible("1.0.0", "1.0.0") is True
    assert is_version_compatible("0.9.9", "1.0.0") is False
    assert is_version_compatible("38", "26.0") is True
    assert is_version_compatible("2.0", "10.0") is False


def test_dependencies_all_satisfied():
    tools = {
        "ghdl": make_tool("ghdl", "GHDL"),
        "ngspice": make_tool("ngspice", "Ngspice"),
        "nghdl": make_tool(
            "nghdl", "NGHDL", deps={"ghdl": "1.0.0", "ngspice": "26.0"}
        ),
    }

    def mock_inspector(tool: ToolDefinition) -> ToolResult:
        if tool.key == "ghdl":
            return ToolResult(tool=tool, status=ToolStatus.INSTALLED, version="5.0.1")
        if tool.key == "ngspice":
            return ToolResult(tool=tool, status=ToolStatus.INSTALLED, version="38.0")
        return ToolResult(tool=tool, status=ToolStatus.NOT_FOUND)

    validator = DependencyValidator(tools=tools, inspector=mock_inspector)
    checks = validator.validate_tool("nghdl")

    assert len(checks) == 2
    assert all(c.status == DependencyStatus.SATISFIED for c in checks)


def test_dependencies_missing_tool():
    tools = {
        "ghdl": make_tool("ghdl", "GHDL"),
        "ngspice": make_tool("ngspice", "Ngspice"),
        "nghdl": make_tool(
            "nghdl", "NGHDL", deps={"ghdl": "1.0.0", "ngspice": "26.0"}
        ),
    }

    def mock_inspector(tool: ToolDefinition) -> ToolResult:
        if tool.key == "ghdl":
            return ToolResult(tool=tool, status=ToolStatus.INSTALLED, version="5.0.1")
        return ToolResult(tool=tool, status=ToolStatus.NOT_FOUND)

    validator = DependencyValidator(tools=tools, inspector=mock_inspector)
    checks = validator.validate_tool("nghdl")

    ngspice_check = next(c for c in checks if c.dependency_key == "ngspice")
    assert ngspice_check.status == DependencyStatus.MISSING
    assert "not installed" in ngspice_check.detail


def test_dependencies_version_mismatch():
    tools = {
        "ghdl": make_tool("ghdl", "GHDL"),
        "nghdl": make_tool("nghdl", "NGHDL", deps={"ghdl": "5.0.0"}),
    }

    def mock_inspector(tool: ToolDefinition) -> ToolResult:
        return ToolResult(tool=tool, status=ToolStatus.INSTALLED, version="4.1.0")

    validator = DependencyValidator(tools=tools, inspector=mock_inspector)
    checks = validator.validate_tool("nghdl")

    assert len(checks) == 1
    assert checks[0].status == DependencyStatus.VERSION_MISMATCH
    assert "does not satisfy minimum required" in checks[0].detail


def test_detect_cycles():
    tools = {
        "tool_a": make_tool("tool_a", "Tool A", deps={"tool_b": None}),
        "tool_b": make_tool("tool_b", "Tool B", deps={"tool_a": None}),
    }
    cycles = detect_cycles(tools)
    assert "tool_a" in cycles or "tool_b" in cycles

    validator = DependencyValidator(tools=tools)
    checks = validator.validate_tool("tool_a")
    assert any(c.status == DependencyStatus.CIRCULAR for c in checks)


def test_report_json_export():
    tools = {
        "ghdl": make_tool("ghdl", "GHDL"),
        "nghdl": make_tool("nghdl", "NGHDL", deps={"ghdl": "1.0.0"}),
    }

    def mock_inspector(tool: ToolDefinition) -> ToolResult:
        return ToolResult(tool=tool, status=ToolStatus.INSTALLED, version="5.0.1")

    validator = DependencyValidator(tools=tools, inspector=mock_inspector)
    report = validator.validate_all()

    data = report.to_dict()
    assert data["valid"] is True
    assert data["total_checks"] == 1
    assert data["checks"][0]["status"] == "satisfied"
    assert data["checks"][0]["required_version"] == "1.0.0"
    assert data["checks"][0]["detected_version"] == "5.0.1"

    # Verify JSON serializability
    json_str = json.dumps(data)
    assert "satisfied" in json_str

def test_ngveri_verilator_dependency():
    tools = {
        "verilator": make_tool("verilator", "Verilator"),
        "ngspice": make_tool("ngspice", "Ngspice"),
        "ngveri": make_tool(
            "ngveri", "NgVeri", deps={"verilator": "4.0", "ngspice": "26.0"}
        ),
    }

    def mock_inspector(tool: ToolDefinition) -> ToolResult:
        if tool.key == "verilator":
            return ToolResult(tool=tool, status=ToolStatus.INSTALLED, version="4.228")
        if tool.key == "ngspice":
            return ToolResult(tool=tool, status=ToolStatus.INSTALLED, version="38.0")
        return ToolResult(tool=tool, status=ToolStatus.NOT_FOUND)

    validator = DependencyValidator(tools=tools, inspector=mock_inspector)
    checks = validator.validate_tool("ngveri")

    assert len(checks) == 2
    assert all(c.status == DependencyStatus.SATISFIED for c in checks)
