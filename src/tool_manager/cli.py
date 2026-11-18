import argparse
import json
from pathlib import Path

from .dependency import DependencyValidator
from .detection import inspect_tool
from .installer import ToolInstaller
from .models import DependencyStatus, DependencyValidationReport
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

    deps_parser = subparsers.add_parser("deps", help="Validate inter-tool dependencies and version constraints.")
    deps_parser.add_argument("tool", nargs="?", default=None, help="Optional specific tool key to check.")
    deps_parser.add_argument("--json", action="store_true", help="Output results in JSON format.")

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

    if args.command == "deps":
        validator = DependencyValidator(tools)
        if args.tool:
            if args.tool not in tools:
                print(f"Error: Tool '{args.tool}' not found in registry.")
                return 2
            checks = validator.validate_tool(args.tool)
            report = DependencyValidationReport(
                checks=tuple(checks),
                has_issues=any(c.status != DependencyStatus.SATISFIED for c in checks),
            )
        else:
            report = validator.validate_all()

        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
            return 1 if report.has_issues else 0

        if not report.checks:
            print("No dependencies configured for the selected tool(s).")
            return 0

        print("eSim Toolchain Dependency Validation Report")
        print("=" * 56)
        for check in report.checks:
            status_tag = {
                DependencyStatus.SATISFIED: "[OK]      ",
                DependencyStatus.MISSING: "[MISSING] ",
                DependencyStatus.VERSION_MISMATCH: "[MISMATCH]",
                DependencyStatus.CIRCULAR: "[CYCLIC]  ",
                DependencyStatus.ERROR: "[ERROR]   ",
            }.get(check.status, "[UNKNOWN] ")

            ver_info = f"(required: {check.required_version or 'any'})"
            if check.detected_version:
                ver_info = f"(detected: {check.detected_version}, required: {check.required_version or 'any'})"

            print(f"{status_tag} {check.tool_key} -> {check.dependency_key} {ver_info}")
            if check.status != DependencyStatus.SATISFIED and check.detail:
                print(f"           Detail: {check.detail}")

        print("=" * 56)
        if report.has_issues:
            print("Dependency validation: issues detected.")
            return 1

        print("Dependency validation: all requirements satisfied.")
        return 0

    return 2
