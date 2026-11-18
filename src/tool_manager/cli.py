import argparse
from pathlib import Path

from .detection import inspect_tool
from .installer import ToolInstaller
from .registry import RegistryError, ToolRegistry


def default_registry_path() -> Path:
    return Path(__file__).resolve().parents[2] / "config" / "tools.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="esim-tools",
        description="Inspect and manage external tools used by eSim.",
    )
    parser.add_argument(
        "--registry",
        type=Path,
        default=default_registry_path(),
        help="Path to the tools JSON registry.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("list", help="List tools in the registry.")
    subparsers.add_parser("check", help="Detect tools and print their versions.")

    install_parser = subparsers.add_parser("install", help="Install a tool using its configured backend.")
    install_parser.add_argument("tool", help="Key of the tool to install (e.g. ghdl).")
    install_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate the installation without modifying system packages.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        tools = ToolRegistry(args.registry).load()
    except RegistryError as exc:
        print(f"Registry error: {exc}")
        return 2

    if args.command == "list":
        for key, tool in tools.items():
            print(f"{key:10} {tool.name:12} [{tool.category}]")
        return 0

    if args.command == "check":
        failures = 0
        for tool in tools.values():
            result = inspect_tool(tool)
            if result.status.value == "installed":
                print(f"[FOUND]   {tool.name}: {result.version} ({result.executable_path})")
            elif result.status.value == "not_found":
                print(f"[MISSING] {tool.name}: executable not found")
                failures += 1
            else:
                print(f"[ERROR]   {tool.name}: {result.detail}")
                failures += 1
        return 1 if failures else 0

    if args.command == "install":
        installer = ToolInstaller(tools)
        result = installer.install(args.tool, dry_run=args.dry_run)
        if result.dry_run:
            print(result.detail)
            return 0
        if result.success:
            print(f"[INSTALLED] {result.detail}")
            return 0
        print(f"[FAILED]    {result.detail}")
        return 1

    return 2
