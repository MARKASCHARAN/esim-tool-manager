import platform

from .backends import AptBackend, PackageManagerBackend, WingetBackend
from .detection import inspect_tool
from .logger import log_action
from .models import InstallationResult, ToolDefinition


class InstallationError(Exception):
    """Raised when an installation operation cannot be started."""


class ToolInstaller:
    def __init__(
        self,
        tools: dict[str, ToolDefinition],
        backends: dict[str, PackageManagerBackend] | None = None,
    ):
        self.tools = tools
        self.backends: dict[str, PackageManagerBackend] = backends or {
            "apt": AptBackend(),
            "winget": WingetBackend(),
        }

    def install(
        self,
        tool_key: str,
        dry_run: bool = False,
        backend_name: str | None = None,
    ) -> InstallationResult:
        if tool_key not in self.tools:
            return InstallationResult(
                tool_key=tool_key,
                success=False,
                detail=f"Tool '{tool_key}' is not defined in the registry.",
            )

        tool = self.tools[tool_key]
        installation_info = tool.installation or {}

        # Resolve platform-appropriate strategy
        strategy = backend_name
        package_name = None

        if not strategy:
            is_windows = platform.system() == "Windows"
            if is_windows and "winget_id" in installation_info:
                strategy = "winget"
                package_name = installation_info["winget_id"]
            else:
                strategy = installation_info.get("strategy")
                package_name = installation_info.get("package_name", tool.executable)

        if not package_name:
            if strategy == "winget" and "winget_id" in installation_info:
                package_name = installation_info["winget_id"]
            else:
                package_name = installation_info.get("package_name", tool.executable)

        if not strategy:
            res = InstallationResult(
                tool_key=tool_key,
                success=False,
                detail=f"No installation strategy defined for '{tool.name}'.",
            )
            log_action("INSTALL", tool_key, "FAILED", res.detail)
            return res

        if strategy not in self.backends:
            notes = installation_info.get("notes", "")
            detail = f"Unsupported installation strategy '{strategy}' for '{tool.name}'."
            if notes:
                detail += f" Policy note: {notes}"
            res = InstallationResult(
                tool_key=tool_key,
                success=False,
                detail=detail,
            )
            log_action("INSTALL", tool_key, "BLOCKED", res.detail)
            return res

        backend = self.backends[strategy]
        if not backend.is_available() and not dry_run:
            res = InstallationResult(
                tool_key=tool_key,
                success=False,
                detail=f"Backend '{strategy}' is not available on this platform.",
            )
            log_action("INSTALL", tool_key, "FAILED", res.detail)
            return res

        result = backend.install(package_name=package_name, dry_run=dry_run)

        if dry_run:
            res = InstallationResult(
                tool_key=tool_key,
                success=result.success,
                dry_run=True,
                command=result.command,
                detail=result.detail,
            )
            log_action("INSTALL_DRY_RUN", tool_key, "SUCCESS" if res.success else "FAILED", res.detail)
            return res

        if not result.success:
            err_msg = result.detail or result.stderr or f"Exit code {result.exit_code}"
            res = InstallationResult(
                tool_key=tool_key,
                success=False,
                command=result.command,
                detail=f"Installation failed: {err_msg}",
            )
            log_action("INSTALL", tool_key, "FAILED", res.detail)
            return res

        # Verification step
        verification = inspect_tool(tool)
        if verification.status.value == "installed":
            res = InstallationResult(
                tool_key=tool_key,
                success=True,
                command=result.command,
                detail=f"Successfully installed and verified ({verification.version} at {verification.executable_path})",
                verification_result=verification,
            )
            log_action("INSTALL", tool_key, "SUCCESS", res.detail)
            return res

        res = InstallationResult(
            tool_key=tool_key,
            success=False,
            command=result.command,
            detail=f"Package installed but verification failed: {verification.detail or 'executable not found'}",
            verification_result=verification,
        )
        log_action("INSTALL", tool_key, "FAILED", res.detail)
        return res
