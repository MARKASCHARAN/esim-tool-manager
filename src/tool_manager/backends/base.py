from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class BackendExecutionResult:
    success: bool
    command: tuple[str, ...]
    exit_code: int = 0
    stdout: str = ""
    stderr: str = ""
    dry_run: bool = False
    detail: str | None = None


class PackageManagerBackend(ABC):
    """Abstract base class for system package manager backends."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the package manager."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the package manager binary exists on the system."""
        pass

    @abstractmethod
    def install(
        self,
        package_name: str,
        dry_run: bool = False,
        timeout: int = 300,
    ) -> BackendExecutionResult:
        """Install a package, or simulate installation if dry_run is True."""
        pass

    @abstractmethod
    def update(
        self,
        package_name: str,
        dry_run: bool = False,
        timeout: int = 300,
    ) -> BackendExecutionResult:
        """Upgrade an already installed package."""
        pass

    @abstractmethod
    def is_installed(self, package_name: str) -> bool:
        """Check if a package is recorded as installed by this package manager."""
        pass

    @abstractmethod
    def get_candidate_version(self, package_name: str) -> str | None:
        """Query the candidate (latest available) version of a package."""
        pass
