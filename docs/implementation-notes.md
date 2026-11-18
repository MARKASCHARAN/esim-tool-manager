# Implementation Notes

## Milestone 1 — Detection and Registry Prototype

1. **Safety Boundaries**: Milestone 1 is read-only; it does not install, remove, or modify tools.
2. **Path Discovery**: Ngspice's NGHDL installation path (`~/.nghdl/install_dir/bin/ngspice`) is inspected explicitly because it may not be on standard `PATH`.
3. **Status Distinction**: Missing binaries are reported as `not_found`, not conclusively uninstalled.
4. **Conservative Parsing**: Version probe regex extracts semantic versions without assuming a single output format.

## Milestone 2 — Package Manager Abstraction & APT Backend

1. **Package Manager Abstraction**:
   - `PackageManagerBackend` defines a platform-agnostic interface (`install`, `is_installed`, `is_available`).
   - `AptBackend` implements Debian/Ubuntu operations via `apt-get` and `dpkg-query`.
2. **Safe Dry-Run Support**:
   - Supports `--dry-run` simulation to inspect commands without modifying the host system.
   - Enables development and validation on non-Debian environments (e.g. macOS).
3. **Safety & Policy Guardrails**:
   - Ngspice uses strategy `esim_nghdl` and is blocked from generic APT installation to avoid breaking eSim's custom NGHDL setup.
4. **Post-Installation Verification**:
   - Following package manager execution, the installer automatically triggers `inspect_tool()` to ensure the executable exists and successfully answers version probes.

## Milestone 4 — Dependency Validation Service

1. **Inter-Tool Relationships**:
   - Defines tool prerequisites directly in `tools.json` and `ToolDefinition`. For example, mixed-mode simulation via `nghdl` requires both `ghdl` and `ngspice`.
2. **Semantic Version Compatibility**:
   - Compares detected versions against minimum version constraints using numerical component parsing.
3. **Graph Cycle Prevention**:
   - Depth-first cycle detector identifies circular dependencies (e.g., A -> B -> A) before running tool verification.
4. **Structured JSON & CLI Reporting**:
   - `esim-tools deps` supports human-readable terminal output and `--json` for programmatic integration by eSim's GUI frontend.
