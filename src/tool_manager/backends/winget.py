import re
import shutil
import subprocess

from .base import BackendExecutionResult, PackageManagerBackend

_WINGET_VERSION_REGEX = re.compile(r"Version:\s*([^\r\n]+)")


class WingetBackend(PackageManagerBackend):
    """Windows Package Manager (winget) backend."""

    def __init__(self, binary: str | None = None):
        self._binary = binary

    @property
    def name(self) -> str:
        return "winget"

    def _get_winget_binary(self) -> str | None:
        if self._binary:
            return self._binary
        return shutil.which("winget.exe") or shutil.which("winget")

    def is_available(self) -> bool:
        return self._get_winget_binary() is not None

    def install(
        self,
        package_name: str,
        dry_run: bool = False,
        timeout: int = 600,
    ) -> BackendExecutionResult:
        winget_bin = self._get_winget_binary()
        if not winget_bin and not dry_run:
            return BackendExecutionResult(
                success=False,
                command=(),
                exit_code=-1,
                detail="Windows Package Manager (winget) is not available on this system.",
            )

        cmd = [
            winget_bin or "winget",
            "install",
            "--id",
            package_name,
            "-e",
            "--silent",
            "--accept-source-agreements",
            "--accept-package-agreements",
        ]
        command_tuple = tuple(cmd)

        if dry_run:
            return BackendExecutionResult(
                success=True,
                command=command_tuple,
                exit_code=0,
                dry_run=True,
                detail=f"[DRY RUN] Would execute: {' '.join(command_tuple)}",
            )

        try:
            completed = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            success = completed.returncode == 0
            detail = None if success else f"winget install exited with code {completed.returncode}"
            return BackendExecutionResult(
                success=success,
                command=command_tuple,
                exit_code=completed.returncode,
                stdout=completed.stdout,
                stderr=completed.stderr,
                dry_run=False,
                detail=detail,
            )
        except subprocess.TimeoutExpired:
            return BackendExecutionResult(
                success=False,
                command=command_tuple,
                exit_code=-1,
                detail=f"Installation timed out after {timeout} seconds.",
            )
        except OSError as exc:
            return BackendExecutionResult(
                success=False,
                command=command_tuple,
                exit_code=-1,
                detail=f"Failed to execute winget command: {exc}",
            )

    def update(
        self,
        package_name: str,
        dry_run: bool = False,
        timeout: int = 600,
    ) -> BackendExecutionResult:
        winget_bin = self._get_winget_binary()
        if not winget_bin and not dry_run:
            return BackendExecutionResult(
                success=False,
                command=(),
                exit_code=-1,
                detail="Windows Package Manager (winget) is not available on this system.",
            )

        cmd = [
            winget_bin or "winget",
            "upgrade",
            "--id",
            package_name,
            "-e",
            "--silent",
            "--accept-source-agreements",
            "--accept-package-agreements",
        ]
        command_tuple = tuple(cmd)

        if dry_run:
            return BackendExecutionResult(
                success=True,
                command=command_tuple,
                exit_code=0,
                dry_run=True,
                detail=f"[DRY RUN] Would execute: {' '.join(command_tuple)}",
            )

        try:
            completed = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            success = completed.returncode == 0
            detail = None if success else f"winget upgrade exited with code {completed.returncode}"
            return BackendExecutionResult(
                success=success,
                command=command_tuple,
                exit_code=completed.returncode,
                stdout=completed.stdout,
                stderr=completed.stderr,
                dry_run=False,
                detail=detail,
            )
        except subprocess.TimeoutExpired:
            return BackendExecutionResult(
                success=False,
                command=command_tuple,
                exit_code=-1,
                detail=f"Update timed out after {timeout} seconds.",
            )
        except OSError as exc:
            return BackendExecutionResult(
                success=False,
                command=command_tuple,
                exit_code=-1,
                detail=f"Failed to execute winget update command: {exc}",
            )

    def is_installed(self, package_name: str) -> bool:
        winget_bin = self._get_winget_binary()
        if not winget_bin:
            return False
        try:
            result = subprocess.run(
                [winget_bin, "list", "--id", package_name, "-e"],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            return result.returncode == 0 and package_name.lower() in result.stdout.lower()
        except (subprocess.SubprocessError, OSError):
            return False

    def get_candidate_version(self, package_name: str) -> str | None:
        winget_bin = self._get_winget_binary()
        if not winget_bin:
            return None
        try:
            result = subprocess.run(
                [winget_bin, "show", "--id", package_name, "-e", "--accept-source-agreements"],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            if result.returncode != 0:
                return None
            match = _WINGET_VERSION_REGEX.search(result.stdout)
            if match:
                return match.group(1).strip()
            return None
        except (subprocess.SubprocessError, OSError):
            return None

