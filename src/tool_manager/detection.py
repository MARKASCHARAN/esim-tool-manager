import os
import platform
import re
import shutil
import subprocess
from pathlib import Path

from .models import ToolDefinition, ToolResult, ToolStatus

_VERSION_PATTERN = re.compile(r"(?<!\d)(\d+\.\d+(?:\.\d+)?(?:[-+._][0-9A-Za-z.-]+)?)")


def _check_file_with_windows_ext(path_obj: Path) -> Path | None:
    """Helper to check if a path or path.exe exists as a file."""
    if path_obj.is_file():
        return path_obj
    if platform.system() == "Windows" or os.name == "nt":
        exe_path = path_obj.with_suffix(".exe")
        if exe_path.is_file():
            return exe_path
    return None


def find_executable(tool: ToolDefinition, custom_path: str | None = None) -> str | None:
    """Find a tool executable using precedence: custom path -> PATH -> additional paths."""
    if custom_path:
        candidate = Path(custom_path).expanduser()
        valid_file = _check_file_with_windows_ext(candidate)
        if valid_file:
            return str(valid_file.resolve())

    found = shutil.which(tool.executable)
    if found:
        return found

    for configured_path in tool.additional_paths:
        candidate = Path(configured_path).expanduser()
        valid_file = _check_file_with_windows_ext(candidate)
        if valid_file:
            return str(valid_file.resolve())
    return None


def extract_version(output: str) -> str | None:
    match = _VERSION_PATTERN.search(output)
    return match.group(1) if match else None


def inspect_tool(
    tool: ToolDefinition,
    timeout: int = 8,
    custom_path: str | None = None,
    env: dict[str, str] | None = None,
) -> ToolResult:
    executable_path = find_executable(tool, custom_path=custom_path)
    if executable_path is None:
        return ToolResult(tool=tool, status=ToolStatus.NOT_FOUND)

    command = list(tool.version_command)
    command[0] = executable_path

    run_env = os.environ.copy()
    if env:
        run_env.update(env)

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=run_env,
        )
    except subprocess.TimeoutExpired:
        return ToolResult(
            tool=tool,
            status=ToolStatus.VERSION_CHECK_FAILED,
            executable_path=executable_path,
            detail=f"Version command timed out after {timeout} seconds.",
        )
    except OSError as exc:
        return ToolResult(
            tool=tool,
            status=ToolStatus.VERSION_CHECK_FAILED,
            executable_path=executable_path,
            detail=str(exc),
        )

    output = "\n".join(part for part in (completed.stdout, completed.stderr) if part).strip()
    version = extract_version(output)

    if completed.returncode != 0 or version is None:
        detail = f"Version command exited with code {completed.returncode}."
        if output:
            detail += f" Output: {output[:300]}"
        return ToolResult(
            tool=tool,
            status=ToolStatus.VERSION_CHECK_FAILED,
            executable_path=executable_path,
            detail=detail,
        )

    return ToolResult(
        tool=tool,
        status=ToolStatus.INSTALLED,
        executable_path=executable_path,
        version=version,
    )
