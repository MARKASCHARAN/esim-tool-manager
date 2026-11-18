import re
import shutil
import subprocess

from .base import BackendExecutionResult, PackageManagerBackend

_CANDIDATE_REGEX = re.compile(r"Candidate:\s*([^\s]+)")


class AptBackend(PackageManagerBackend):
    """Debian/Ubuntu APT package manager backend."""

    def __init__(
        self,
        binary: str | None = None,
        cache_binary: str | None = None,
        sudo: bool = True,
    ):
        self._binary = binary
        self._cache_binary = cache_binary
        self._sudo = sudo

    @property
    def name(self) -> str:
        return "apt"

    def _get_apt_binary(self) -> str | None:
        if self._binary:
            return self._binary
        return shutil.which("apt-get") or shutil.which("apt")

    def _get_apt_cache_binary(self) -> str | None:
        if self._cache_binary:
            return self._cache_binary
        return shutil.which("apt-cache")

    def is_available(self) -> bool:
        return self._get_apt_binary() is not None

    def install(
        self,
        package_name: str,
        dry_run: bool = False,
        timeout: int = 300,
    ) -> BackendExecutionResult:
        apt_bin = self._get_apt_binary()
        if not apt_bin and not dry_run:
            return BackendExecutionResult(
                success=False,
                command=(),
                exit_code=-1,
                detail="APT package manager (apt-get) is not available on this system.",
            )

        cmd = []
        if self._sudo:
            cmd.append("sudo")
        cmd.extend([apt_bin or "apt-get", "install", "-y", package_name])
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
            detail = None if success else f"APT exited with code {completed.returncode}"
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
                detail=f"Failed to execute APT command: {exc}",
            )

    def update(
        self,
        package_name: str,
        dry_run: bool = False,
        timeout: int = 300,
    ) -> BackendExecutionResult:
        apt_bin = self._get_apt_binary()
        if not apt_bin and not dry_run:
            return BackendExecutionResult(
                success=False,
                command=(),
                exit_code=-1,
                detail="APT package manager (apt-get) is not available on this system.",
            )

        cmd = []
        if self._sudo:
            cmd.append("sudo")
        cmd.extend([apt_bin or "apt-get", "install", "--only-upgrade", "-y", package_name])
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
            detail = None if success else f"APT update exited with code {completed.returncode}"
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
                detail=f"Failed to execute APT update command: {exc}",
            )

    def is_installed(self, package_name: str) -> bool:
        dpkg_bin = shutil.which("dpkg-query")
        if not dpkg_bin:
            return False
        try:
            result = subprocess.run(
                [dpkg_bin, "-W", "-f=${Status}", package_name],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            return "install ok installed" in result.stdout
        except (subprocess.SubprocessError, OSError):
            return False

    def get_candidate_version(self, package_name: str) -> str | None:
        cache_bin = self._get_apt_cache_binary()
        if not cache_bin:
            return None
        try:
            result = subprocess.run(
                [cache_bin, "policy", package_name],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if result.returncode != 0:
                return None
            match = _CANDIDATE_REGEX.search(result.stdout)
            if match:
                val = match.group(1).strip()
                return val if val != "(none)" else None
            return None
        except (subprocess.SubprocessError, OSError):
            return None
