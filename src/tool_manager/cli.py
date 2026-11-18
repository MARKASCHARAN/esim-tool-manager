import argparse
import json
from pathlib import Path

from .dependency import DependencyValidator
from .detection import inspect_tool
from .installer import ToolInstaller
from .models import DependencyStatus, DependencyValidationReport, ToolUpdateStatus
from .registry import RegistryError, ToolRegistry
from .updater import ToolUpdater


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

    updates_parser = subparsers.add_parser("updates", help="Check for available upstream updates.")
    updates_parser.add_argument("tool", nargs="?", default=None, help="Optional specific tool key to check.")
    updates_parser.add_argument("--json", action="store_true", help="Output update report in JSON format.")

    update_parser = subparsers.add_parser("update", help="Update an installed tool.")
    update_parser.add_argument("tool", help="Key of the tool to update (e.g. ghdl).")
    update_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate the update without modifying system packages.",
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

    if args.command == "updates":
        updater = ToolUpdater(tools)
        if args.tool:
            if args.tool not in tools:
                print(f"Error: Tool '{args.tool}' not found in registry.")
                return 2
            single_check = updater.check_update(args.tool)
            checks = (single_check,)
        else:
            checks = updater.check_all_updates().checks

        if args.json:
            out = {
                "updates_available": sum(1 for c in checks if c.status == ToolUpdateStatus.UPDATE_AVAILABLE),
                "total_checked": len(checks),
                "checks": [c.to_dict() for c in checks],
            }
            print(json.dumps(out, indent=2))
            return 0

        print("eSim Tool Update Status Report")
        print("=" * 64)
        print(f"{'Tool':12} {'Status':18} {'Installed':14} {'Candidate':14}")
        print("-" * 64)
        for c in checks:
            tag = {
                ToolUpdateStatus.UP_TO_DATE: "Up to date",
                ToolUpdateStatus.UPDATE_AVAILABLE: "UPDATE AVAILABLE",
                ToolUpdateStatus.NOT_INSTALLED: "Not installed",
                ToolUpdateStatus.UNSUPPORTED: "Unsupported",
                ToolUpdateStatus.UNKNOWN: "Unknown",
            }.get(c.status, c.status.value)

            inst = c.installed_version or "-"
            cand = c.candidate_version or "-"
            print(f"{c.tool_name:12} {tag:18} {inst:14} {cand:14}")

        print("=" * 64)
        avail = sum(1 for c in checks if c.status == ToolUpdateStatus.UPDATE_AVAILABLE)
        if avail > 0:
            print(f"{avail} update(s) available. Run 'esim-tools update <tool>' to upgrade.")
        else:
            print("All installed tools are up to date.")
        return 0

    if args.command == "update":
        updater = ToolUpdater(tools)
        result = updater.update(args.tool, dry_run=args.dry_run)
        if result.dry_run:
            print(result.detail)
            return 0
        if result.success:
            print(f"[UPDATED]   {result.detail}")
            return 0
        print(f"[FAILED]    {result.detail}")
        return 1

    return 2
