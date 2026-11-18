import re
from typing import Callable

from .detection import inspect_tool
from .models import (
    DependencyCheck,
    DependencyStatus,
    DependencyValidationReport,
    ToolDefinition,
    ToolResult,
    ToolStatus,
)


def parse_version_tuple(version_str: str) -> tuple[int, ...]:
    """Extract numeric components from a version string."""
    nums = re.findall(r"\d+", version_str)
    return tuple(int(n) for n in nums) if nums else (0,)


def is_version_compatible(detected: str, required: str) -> bool:
    """Return True if detected version is greater than or equal to required version."""
    d_tuple = parse_version_tuple(detected)
    r_tuple = parse_version_tuple(required)
    max_len = max(len(d_tuple), len(r_tuple))
    d_padded = d_tuple + (0,) * (max_len - len(d_tuple))
    r_padded = r_tuple + (0,) * (max_len - len(r_tuple))
    return d_padded >= r_padded


def detect_cycles(tools: dict[str, ToolDefinition]) -> dict[str, list[str]]:
    """Detect circular dependencies in the tools registry."""
    cycles: dict[str, list[str]] = {}

    def dfs(current: str, path: list[str], visited: set[str]):
        if current in path:
            cycle_start = path.index(current)
            cycle_path = path[cycle_start:] + [current]
            cycles[current] = cycle_path
            return

        if current not in tools:
            return

        for dep in tools[current].dependencies:
            dfs(dep, path + [current], visited)

    for tool_key in tools:
        dfs(tool_key, [], set())

    return cycles


class DependencyValidator:
    """Validates prerequisite tools and version requirements across the toolchain."""

    def __init__(
        self,
        tools: dict[str, ToolDefinition],
        inspector: Callable[[ToolDefinition], ToolResult] | None = None,
    ):
        self.tools = tools
        self.inspector = inspector or inspect_tool

    def validate_tool(
        self,
        tool_key: str,
        cache: dict[str, ToolResult] | None = None,
    ) -> list[DependencyCheck]:
        if tool_key not in self.tools:
            return [
                DependencyCheck(
                    tool_key=tool_key,
                    dependency_key="",
                    status=DependencyStatus.ERROR,
                    detail=f"Tool '{tool_key}' not found in registry.",
                )
            ]

        tool = self.tools[tool_key]
        if not tool.dependencies:
            return []

        if cache is None:
            cache = {}

        cycles = detect_cycles(self.tools)
        checks: list[DependencyCheck] = []

        for dep_key, required_version in tool.dependencies.items():
            if tool_key in cycles and dep_key in cycles[tool_key]:
                checks.append(
                    DependencyCheck(
                        tool_key=tool_key,
                        dependency_key=dep_key,
                        status=DependencyStatus.CIRCULAR,
                        required_version=required_version,
                        detail=f"Circular dependency detected: {' -> '.join(cycles[tool_key])}",
                    )
                )
                continue

            if dep_key not in self.tools:
                checks.append(
                    DependencyCheck(
                        tool_key=tool_key,
                        dependency_key=dep_key,
                        status=DependencyStatus.ERROR,
                        required_version=required_version,
                        detail=f"Prerequisite tool '{dep_key}' is not defined in the registry.",
                    )
                )
                continue

            dep_tool = self.tools[dep_key]
            if dep_key not in cache:
                cache[dep_key] = self.inspector(dep_tool)
            res = cache[dep_key]

            if res.status != ToolStatus.INSTALLED:
                checks.append(
                    DependencyCheck(
                        tool_key=tool_key,
                        dependency_key=dep_key,
                        status=DependencyStatus.MISSING,
                        required_version=required_version,
                        detail=f"Prerequisite tool '{dep_tool.name}' is not installed ({res.detail or 'executable not found'}).",
                    )
                )
                continue

            if required_version:
                detected = res.version or "0.0.0"
                if is_version_compatible(detected, required_version):
                    checks.append(
                        DependencyCheck(
                            tool_key=tool_key,
                            dependency_key=dep_key,
                            status=DependencyStatus.SATISFIED,
                            required_version=required_version,
                            detected_version=detected,
                            detail="Prerequisite satisfied.",
                        )
                    )
                else:
                    checks.append(
                        DependencyCheck(
                            tool_key=tool_key,
                            dependency_key=dep_key,
                            status=DependencyStatus.VERSION_MISMATCH,
                            required_version=required_version,
                            detected_version=detected,
                            detail=f"Detected version {detected} does not satisfy minimum required {required_version}.",
                        )
                    )
            else:
                checks.append(
                    DependencyCheck(
                        tool_key=tool_key,
                        dependency_key=dep_key,
                        status=DependencyStatus.SATISFIED,
                        required_version=None,
                        detected_version=res.version,
                        detail="Prerequisite satisfied (no version requirement).",
                    )
                )

        return checks

    def validate_all(self) -> DependencyValidationReport:
        cache: dict[str, ToolResult] = {}
        all_checks: list[DependencyCheck] = []
        has_issues = False

        for tool_key in self.tools:
            checks = self.validate_tool(tool_key, cache=cache)
            for c in checks:
                all_checks.append(c)
                if c.status != DependencyStatus.SATISFIED:
                    has_issues = True

        return DependencyValidationReport(
            checks=tuple(all_checks),
            has_issues=has_issues,
        )

