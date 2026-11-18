from typing import Callable

from .backends import AptBackend, PackageManagerBackend
from .dependency import parse_version_tuple
from .detection import inspect_tool
from .models import (
    InstallationResult,
    ToolDefinition,
    ToolResult,
    ToolStatus,
    ToolUpdateCheck,
    ToolUpdateStatus,
    UpdateReport,
)


def is_candidate_newer(installed: str, candidate: str) -> bool:
    """Return True if candidate version is strictly newer than installed version."""
    i_tuple = parse_version_tuple(installed)
    c_tuple = parse_version_tuple(candidate)
    max_len = max(len(i_tuple), len(c_tuple))
    i_padded = i_tuple + (0,) * (max_len - len(i_tuple))
    c_padded = c_tuple + (0,) * (max_len - len(c_tuple))
    return c_padded > i_padded


class ToolUpdater:
    """Manages update discovery and execution for eSim tools."""

    def __init__(
        self,
        tools: dict[str, ToolDefinition],
        backends: dict[str, PackageManagerBackend] | None = None,
        inspector: Callable[[ToolDefinition], ToolResult] | None = None,
    ):
        self.tools = tools
        self.backends: dict[str, PackageManagerBackend] = backends or {
            "apt": AptBackend()
        }
        self.inspector = inspector or inspect_tool

    def check_update(self, tool_key: str) -> ToolUpdateCheck:
        if tool_key not in self.tools:
            return ToolUpdateCheck(
                tool_key=tool_key,
                tool_name=tool_key,
                status=ToolUpdateStatus.UNKNOWN,
                detail=f"Tool '{tool_key}' not defined in registry.",
            )

        tool = self.tools[tool_key]
        inspect_res = self.inspector(tool)
        strategy = tool.installation.get("strategy")

        if not strategy or strategy not in self.backends:
            notes = tool.installation.get("notes", "")
            return ToolUpdateCheck(
                tool_key=tool_key,
                tool_name=tool.name,
                status=ToolUpdateStatus.UNSUPPORTED,
                installed_version=inspect_res.version,
                candidate_version=None,
                detail=f"Update management unsupported for strategy '{strategy}'. {notes}".strip(),
            )

        backend = self.backends[strategy]
        package_name = tool.installation.get("package_name", tool.executable)
        candidate = backend.get_candidate_version(package_name)

        if inspect_res.status != ToolStatus.INSTALLED:
            return ToolUpdateCheck(
                tool_key=tool_key,
                tool_name=tool.name,
                status=ToolUpdateStatus.NOT_INSTALLED,
                installed_version=None,
                candidate_version=candidate,
                detail=f"Tool is not currently installed (candidate available: {candidate or 'unknown'}).",
            )

        installed_ver = inspect_res.version or "0.0.0"

        if candidate and is_candidate_newer(installed_ver, candidate):
            return ToolUpdateCheck(
                tool_key=tool_key,
                tool_name=tool.name,
                status=ToolUpdateStatus.UPDATE_AVAILABLE,
                installed_version=installed_ver,
                candidate_version=candidate,
                detail=f"Update available: {installed_ver} -> {candidate}",
            )

        return ToolUpdateCheck(
            tool_key=tool_key,
            tool_name=tool.name,
            status=ToolUpdateStatus.UP_TO_DATE,
            installed_version=installed_ver,
            candidate_version=candidate or installed_ver,
            detail="Tool is up to date.",
        )

    def check_all_updates(self) -> UpdateReport:
        checks = tuple(self.check_update(k) for k in self.tools)
        return UpdateReport(checks=checks)

    def update(self, tool_key: str, dry_run: bool = False) -> InstallationResult:
        if tool_key not in self.tools:
            return InstallationResult(
                tool_key=tool_key,
                success=False,
                detail=f"Tool '{tool_key}' is not defined in the registry.",
            )

        tool = self.tools[tool_key]
        installation_info = tool.installation or {}
        strategy = installation_info.get("strategy")

        if not strategy or strategy not in self.backends:
            notes = installation_info.get("notes", "")
            return InstallationResult(
                tool_key=tool_key,
                success=False,
                detail=f"Update not supported for strategy '{strategy}'. {notes}".strip(),
            )

        backend = self.backends[strategy]
        if not backend.is_available() and not dry_run:
            return InstallationResult(
                tool_key=tool_key,
                success=False,
                detail=f"Backend '{strategy}' is not available on this platform.",
            )

        package_name = installation_info.get("package_name", tool.executable)
        exec_res = backend.update(package_name=package_name, dry_run=dry_run)

        if dry_run:
            return InstallationResult(
                tool_key=tool_key,
                success=exec_res.success,
                dry_run=True,
                command=exec_res.command,
                detail=exec_res.detail,
            )

        if not exec_res.success:
            return InstallationResult(
                tool_key=tool_key,
                success=False,
                command=exec_res.command,
                detail=f"Update failed: {exec_res.detail or exec_res.stderr}",
            )

        verification = self.inspector(tool)
        if verification.status == ToolStatus.INSTALLED:
            return InstallationResult(
                tool_key=tool_key,
                success=True,
                command=exec_res.command,
                detail=f"Successfully updated and verified ({verification.version} at {verification.executable_path})",
                verification_result=verification,
            )

        return InstallationResult(
            tool_key=tool_key,
            success=False,
            command=exec_res.command,
            detail=f"Package updated but verification failed: {verification.detail or 'executable not found'}",
            verification_result=verification,
        )

