from dataclasses import dataclass
from enum import Enum


class ToolStatus(str, Enum):
    INSTALLED = "installed"
    NOT_FOUND = "not_found"
    VERSION_CHECK_FAILED = "version_check_failed"


@dataclass(frozen=True)
class ToolDefinition:
    key: str
    name: str
    description: str
    category: str
    executable: str
    version_command: tuple[str, ...]
    additional_paths: tuple[str, ...]
    minimum_version: str | None
    installation: dict


@dataclass(frozen=True)
class ToolResult:
    tool: ToolDefinition
    status: ToolStatus
    executable_path: str | None = None
    version: str | None = None
    detail: str | None = None


@dataclass(frozen=True)
class InstallationResult:
    tool_key: str
    success: bool
    dry_run: bool = False
    command: tuple[str, ...] | None = None
    detail: str | None = None
    verification_result: ToolResult | None = None
