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


class ToolUpdateStatus(str, Enum):
    UP_TO_DATE = "up_to_date"
    UPDATE_AVAILABLE = "update_available"
    NOT_INSTALLED = "not_installed"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ToolUpdateCheck:
    tool_key: str
    tool_name: str
    status: ToolUpdateStatus
    installed_version: str | None = None
    candidate_version: str | None = None
    detail: str | None = None

    def to_dict(self) -> dict:
        return {
            "tool": self.tool_key,
            "name": self.tool_name,
            "status": self.status.value,
            "installed_version": self.installed_version,
            "candidate_version": self.candidate_version,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class UpdateReport:
    checks: tuple[ToolUpdateCheck, ...] = ()

    @property
    def updates_available_count(self) -> int:
        return sum(1 for c in self.checks if c.status == ToolUpdateStatus.UPDATE_AVAILABLE)

    def to_dict(self) -> dict:
        return {
            "updates_available": self.updates_available_count,
            "total_checked": len(self.checks),
            "checks": [c.to_dict() for c in self.checks],
        }


class ConfigValidationStatus(str, Enum):
    VALID = "valid"
    NOT_FOUND = "not_found"
    NOT_EXECUTABLE = "not_executable"
    PROBE_FAILED = "probe_failed"


@dataclass(frozen=True)
class ConfigValidationResult:
    tool_key: str
    path: str
    status: ConfigValidationStatus
    detected_version: str | None = None
    detail: str | None = None

    def to_dict(self) -> dict:
        return {
            "tool": self.tool_key,
            "path": self.path,
            "status": self.status.value,
            "detected_version": self.detected_version,
            "detail": self.detail,
        }
