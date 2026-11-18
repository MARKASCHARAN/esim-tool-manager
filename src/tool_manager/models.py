from dataclasses import dataclass, field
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
    dependencies: dict[str, str | None] = field(default_factory=dict)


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


class DependencyStatus(str, Enum):
    SATISFIED = "satisfied"
    MISSING = "missing"
    VERSION_MISMATCH = "version_mismatch"
    CIRCULAR = "circular"
    ERROR = "error"


@dataclass(frozen=True)
class DependencyCheck:
    tool_key: str
    dependency_key: str
    status: DependencyStatus
    required_version: str | None = None
    detected_version: str | None = None
    detail: str | None = None

    def to_dict(self) -> dict:
        return {
            "tool": self.tool_key,
            "dependency": self.dependency_key,
            "status": self.status.value,
            "required_version": self.required_version,
            "detected_version": self.detected_version,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class DependencyValidationReport:
    checks: tuple[DependencyCheck, ...] = ()
    has_issues: bool = False

    def to_dict(self) -> dict:
        return {
            "valid": not self.has_issues,
            "total_checks": len(self.checks),
            "checks": [c.to_dict() for c in self.checks],
        }
