import json
from pathlib import Path

from .models import ToolDefinition


class RegistryError(Exception):
    """Raised when the tool registry is invalid or unavailable."""


class ToolRegistry:
    def __init__(self, config_path: str | Path):
        self.config_path = Path(config_path)

    def load(self) -> dict[str, ToolDefinition]:
        try:
            raw = json.loads(self.config_path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise RegistryError(f"Cannot read registry: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise RegistryError(f"Invalid JSON registry: {exc}") from exc

        if not isinstance(raw, dict):
            raise RegistryError("Registry root must be a JSON object.")

        tools = {}
        for key, item in raw.items():
            try:
                raw_deps = item.get("dependencies", {})
                if isinstance(raw_deps, list):
                    parsed_deps = {dep: None for dep in raw_deps}
                elif isinstance(raw_deps, dict):
                    parsed_deps = dict(raw_deps)
                else:
                    parsed_deps = {}

                tools[key] = ToolDefinition(
                    key=key,
                    name=item["name"],
                    description=item["description"],
                    category=item["category"],
                    executable=item["executable"],
                    version_command=tuple(item["version_command"]),
                    additional_paths=tuple(item.get("additional_paths", [])),
                    minimum_version=item.get("minimum_version"),
                    installation=item.get("installation", {}),
                    dependencies=parsed_deps,
                )
            except (KeyError, TypeError) as exc:
                raise RegistryError(f"Invalid definition for '{key}': {exc}") from exc
        return tools
