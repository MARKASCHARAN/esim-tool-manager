import re
import shutil
import subprocess
from pathlib import Path

from .models import ToolDefinition, ToolResult, ToolStatus


_VERSION_PATTERN = re.compile(r"(?<!\d)(\d+\.\d+(?:\.\d+)?(?:[-+._][0-9A-Za-z.-]+)?)")


def find_executable(tool: ToolDefinition) -> str | None:
    """Find a tool on PATH, then check its configured additional locations."""
    found = shutil.which(tool.executable)
    if found:
        return found

    for configured_path in tool.additional_paths:
        candidate = Path(configured_path).expanduser()
        if candidate.is_file():
            return str(candidate.resolve())
    return None


def extract_version(output: str) -> str | None:
    match = _VERSION_PATTERN.search(output)
    return match.group(1) if match else None


def inspect_tool(tool: ToolDefinition, timeout: int = 8) -> ToolResult:
    executable_path = find_executable(tool)
    if executable_path is None:
        return ToolResult(tool=tool, status=ToolStatus.NOT_FOUND)

    command = list(tool.version_command)
    command[0] = executable_path

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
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
