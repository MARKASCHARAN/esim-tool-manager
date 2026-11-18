import argparse
import json
from pathlib import Path

from .config_manager import ConfigManager
from .dependency import DependencyValidator
from .detection import inspect_tool
from .installer import ToolInstaller
from .models import (
    ConfigValidationStatus,
    DependencyStatus,
    DependencyValidationReport,
    ToolUpdateStatus,
)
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
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to custom user configuration file.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # list & check
    subparsers.add_parser("list", help="List tools in the registry.")
    subparsers.add_parser("check", help="Detect tools and print their versions.")

    # install
    install_parser = subparsers.add_parser("install", help="Install a tool using its configured backend.")
    install_parser.add_argument("tool", help="Key of the tool to install (e.g. ghdl).")
    install_parser.add_argument(
        "--backend",
        choices=["apt", "winget"],
        default=None,
        help="Explicitly choose package manager backend (default: auto-detected based on OS).",
    )
    install_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate the installation without modifying system packages.",
    )

    # deps
    deps_parser = subparsers.add_parser("deps", help="Validate inter-tool dependencies and version constraints.")
    deps_parser.add_argument("tool", nargs="?", default=None, help="Optional specific tool key to check.")
    deps_parser.add_argument("--json", action="store_true", help="Output results in JSON format.")

    # updates & update
    updates_parser = subparsers.add_parser("updates", help="Check for available upstream updates.")
    updates_parser.add_argument("tool", nargs="?", default=None, help="Optional specific tool key to check.")
    updates_parser.add_argument("--json", action="store_true", help="Output update report in JSON format.")

    update_parser = subparsers.add_parser("update", help="Update an installed tool.")
    update_parser.add_argument("tool", help="Key of the tool to update (e.g. ghdl).")
    update_parser.add_argument(
        "--backend",
        choices=["apt", "winget"],
        default=None,
        help="Explicitly choose package manager backend (default: auto-detected based on OS).",
    )
    update_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate the update without modifying system packages.",
    )

    # config
    config_parser = subparsers.add_parser("config", help="Manage custom tool paths and environment settings.")
    config_sub = config_parser.add_subparsers(dest="config_command", required=True)

    show_p = config_sub.add_parser("show", help="Show current user configuration.")
    show_p.add_argument("--json", action="store_true", help="Output configuration in JSON format.")

    set_path_p = config_sub.add_parser("set-path", help="Set custom executable path for a tool.")
    set_path_p.add_argument("tool", help="Key of the tool (e.g. ngspice).")
    set_path_p.add_argument("path", help="Absolute or relative path to executable.")

    reset_p = config_sub.add_parser("reset", help="Reset custom path for a tool to default search paths.")
    reset_p.add_argument("tool", help="Key of the tool to reset.")

    set_env_p = config_sub.add_parser("set-env", help="Set an environment variable for tool execution.")
    set_env_p.add_argument("key", help="Environment variable name.")
    set_env_p.add_argument("value", help="Environment variable value.")

    unset_env_p = config_sub.add_parser("unset-env", help="Remove an environment variable setting.")
    unset_env_p.add_argument("key", help="Environment variable name.")

    val_p = config_sub.add_parser("validate", help="Validate configured custom paths and probes.")
    val_p.add_argument("--json", action="store_true", help="Output validation results in JSON format.")

    # gui
    subparsers.add_parser("gui", help="Launch interactive desktop graphical dashboard.")

    # log
    log_parser = subparsers.add_parser("log", help="Inspect action and audit history log.")
    log_parser.add_argument(
        "-n", "--lines",
        type=int,
        default=25,
        help="Number of recent log lines to display (default: 25).",
    )
    log_parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear action log file.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        tools = ToolRegistry(args.registry).load()
    except RegistryError as exc:
        print(f"Registry error: {exc}")
        return 2

    config_mgr = ConfigManager(args.config)
    custom_paths = config_mgr.get_custom_paths()
    env = config_mgr.get_environment()

    def configured_inspector(tool):
        return inspect_tool(tool, custom_path=custom_paths.get(tool.key), env=env)

    if args.command == "list":
        for key, tool in tools.items():
            print(f"{key:10} {tool.name:12} [{tool.category}]")
        return 0

    if args.command == "check":
        failures = 0
        for tool in tools.values():
            result = configured_inspector(tool)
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
        result = installer.install(args.tool, dry_run=args.dry_run, backend_name=args.backend)
        if result.dry_run:
            print(result.detail)
            return 0
        if result.success:
            print(f"[INSTALLED] {result.detail}")
            return 0
        print(f"[FAILED]    {result.detail}")
        return 1

    if args.command == "deps":
        validator = DependencyValidator(tools, inspector=configured_inspector)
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
        updater = ToolUpdater(tools, inspector=configured_inspector)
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
        updater = ToolUpdater(tools, inspector=configured_inspector)
        result = updater.update(args.tool, dry_run=args.dry_run, backend_name=args.backend)
        if result.dry_run:
            print(result.detail)
            return 0
        if result.success:
            print(f"[UPDATED]   {result.detail}")
            return 0
        print(f"[FAILED]    {result.detail}")
        return 1

    if args.command == "config":
        if args.config_command == "show":
            cfg = config_mgr.load()
            if args.json:
                print(json.dumps(cfg, indent=2))
            else:
                print(f"Configuration file: {config_mgr.config_path}")
                print("Custom Tool Paths:")
                paths = cfg.get("custom_paths", {})
                if not paths:
                    print("  (None configured)")
                else:
                    for k, v in paths.items():
                        print(f"  {k:12} -> {v}")
                print("\nEnvironment Variables:")
                env_cfg = cfg.get("environment", {})
                if not env_cfg:
                    print("  (None configured)")
                else:
                    for k, v in env_cfg.items():
                        print(f"  {k:16} = {v}")
            return 0

        if args.config_command == "set-path":
            config_mgr.set_custom_path(args.tool, args.path)
            print(f"Set custom path for '{args.tool}': {args.path}")
            return 0

        if args.config_command == "reset":
            if config_mgr.remove_custom_path(args.tool):
                print(f"Removed custom path override for '{args.tool}'.")
            else:
                print(f"No custom path was configured for '{args.tool}'.")
            return 0

        if args.config_command == "set-env":
            config_mgr.set_environment_variable(args.key, args.value)
            print(f"Set environment variable: {args.key}={args.value}")
            return 0

        if args.config_command == "unset-env":
            if config_mgr.remove_environment_variable(args.key):
                print(f"Removed environment variable: {args.key}")
            else:
                print(f"Environment variable '{args.key}' was not set.")
            return 0

        if args.config_command == "validate":
            results = config_mgr.validate_configuration(tools)
            if args.json:
                print(json.dumps([r.to_dict() for r in results], indent=2))
                return 1 if any(r.status != ConfigValidationStatus.VALID for r in results) else 0

            if not results:
                print("No custom tool paths configured to validate.")
                return 0

            print("User Configuration Path Validation Report")
            print("=" * 64)
            has_error = False
            for r in results:
                tag = {
                    ConfigValidationStatus.VALID: "[VALID]       ",
                    ConfigValidationStatus.NOT_FOUND: "[NOT FOUND]   ",
                    ConfigValidationStatus.NOT_EXECUTABLE: "[NOT EXEC]    ",
                    ConfigValidationStatus.PROBE_FAILED: "[PROBE FAILED]",
                }.get(r.status, "[UNKNOWN]     ")

                if r.status != ConfigValidationStatus.VALID:
                    has_error = True

                print(f"{tag} {r.tool_key:10} -> {r.path}")
                print(f"               Detail: {r.detail}")

            print("=" * 64)
            if has_error:
                print("Validation detected issues in configured paths.")
                return 1
            print("All configured paths are valid and executable.")
            return 0

    if args.command == "gui":
        from .gui import launch_gui
        return launch_gui(tools, config_mgr)

    if args.command == "log":
        from .logger import clear_logs, get_log_file_path, get_recent_logs

        if args.clear:
            if clear_logs():
                print(f"Action log cleared ({get_log_file_path()}).")
                return 0
            print("Failed to clear action log.")
            return 1

        logs = get_recent_logs(max_lines=args.lines)
        if not logs:
            print(f"No action log entries found at {get_log_file_path()}.")
            return 0

        print(f"eSim Tool Manager — Recent Action Log ({get_log_file_path()}):")
        print("=" * 80)
        for line in logs:
            print(line)
        print("=" * 80)
        return 0

    return 2
