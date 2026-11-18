from .apt import AptBackend
from .base import BackendExecutionResult, PackageManagerBackend
from .winget import WingetBackend

__all__ = ["PackageManagerBackend", "BackendExecutionResult", "AptBackend", "WingetBackend"]
