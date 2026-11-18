import json
import os
import sys
from pathlib import Path

from .detection import inspect_tool
from .logger import log_action
from .models import (
    ConfigValidationResult,
    ConfigValidationStatus,
    ToolDefinition,
    ToolStatus,
)


def default_user_config_path() -> Path:
    return Path.home() / ".config" / "esim-tools" / "config.json"


def is_file_executable(candidate: Path) -> bool:
    """Check if file exists and has executable permissions across platforms."""
    if not candidate.is_file():
        return False
    if sys.platform == "win32":
        pathext = os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD;.VBS;.JS;.WSF;.WSH;.MSI").upper().split(";")
        return candidate.suffix.upper() in pathext
    return os.access(candidate, os.X_OK)


class ConfigManager:
    """Manages persistent user configuration for custom tool paths and environment variables."""

    def __init__(self, config_path: str | Path | None = None):
        self.config_path = Path(config_path) if config_path else default_user_config_path()

    def load(self) -> dict:
        if not self.config_path.is_file():
            return {"custom_paths": {}, "environment": {}}
        try:
            raw = json.loads(self.config_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return {"custom_paths": {}, "environment": {}}
            raw.setdefault("custom_paths", {})
            raw.setdefault("environment", {})
            return raw
        except (OSError, json.JSONDecodeError):
            return {"custom_paths": {}, "environment": {}}

    def save(self, data: dict) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def get_custom_paths(self) -> dict[str, str]:
        return dict(self.load().get("custom_paths", {}))

    def get_custom_path(self, tool_key: str) -> str | None:
        return self.get_custom_paths().get(tool_key)

    def set_custom_path(self, tool_key: str, path: str | Path) -> None:
        data = self.load()
        resolved_path = str(Path(path).expanduser().resolve())
        data["custom_paths"][tool_key] = resolved_path
        self.save(data)
        log_action("CONFIG_SET_PATH", tool_key, "SAVED", resolved_path)

    def remove_custom_path(self, tool_key: str) -> bool:
        data = self.load()
        if tool_key in data["custom_paths"]:
            del data["custom_paths"][tool_key]
            self.save(data)
            log_action("CONFIG_RESET_PATH", tool_key, "RESET")
            return True
        return False

    def get_environment(self) -> dict[str, str]:
        return dict(self.load().get("environment", {}))

    def set_environment_variable(self, key: str, value: str) -> None:
        data = self.load()
        data["environment"][key] = str(value)
        self.save(data)
        log_action("CONFIG_SET_ENV", key, "SAVED", str(value))

    def remove_environment_variable(self, key: str) -> bool:
        data = self.load()
        if key in data["environment"]:
            del data["environment"][key]
            self.save(data)
            log_action("CONFIG_UNSET_ENV", key, "REMOVED")
            return True
        return False

    def validate_configuration(
        self,
        tools: dict[str, ToolDefinition],
    ) -> list[ConfigValidationResult]:
        results: list[ConfigValidationResult] = []
        custom_paths = self.get_custom_paths()
        env = self.get_environment()

        for tool_key, path_str in custom_paths.items():
            candidate = Path(path_str).expanduser()

            if not candidate.is_file():
                results.append(
                    ConfigValidationResult(
                        tool_key=tool_key,
                        path=path_str,
                        status=ConfigValidationStatus.NOT_FOUND,
                        detail="Configured file does not exist or is not a regular file.",
                    )
                )
                continue

            if not is_file_executable(candidate):
                results.append(
                    ConfigValidationResult(
                        tool_key=tool_key,
                        path=path_str,
                        status=ConfigValidationStatus.NOT_EXECUTABLE,
                        detail="Configured file is not marked as executable.",
                    )
                )
                continue

            if tool_key in tools:
                tool = tools[tool_key]
                inspect_res = inspect_tool(tool, custom_path=str(candidate), env=env)
                if inspect_res.status == ToolStatus.INSTALLED:
                    results.append(
                        ConfigValidationResult(
                            tool_key=tool_key,
                            path=path_str,
                            status=ConfigValidationStatus.VALID,
                            detected_version=inspect_res.version,
                            detail=f"Valid executable (detected version: {inspect_res.version}).",
                        )
                    )
                else:
                    results.append(
                        ConfigValidationResult(
                            tool_key=tool_key,
                            path=path_str,
                            status=ConfigValidationStatus.PROBE_FAILED,
                            detail=f"Executable found but version probe failed: {inspect_res.detail}",
                        )
                    )
            else:
                results.append(
                    ConfigValidationResult(
                        tool_key=tool_key,
                        path=path_str,
                        status=ConfigValidationStatus.VALID,
                        detail="File exists and is executable (tool not in current registry).",
                    )
                )

        return results

