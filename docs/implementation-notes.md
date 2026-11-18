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

## Milestone 5 — Package Update Management

1. **Candidate Version Discovery**:
   - `AptBackend.get_candidate_version()` queries `apt-cache policy <pkg>` to detect the newest candidate version available upstream.
2. **Installed vs. Candidate Comparison**:
   - Evaluates whether installed tools are up-to-date or if an upgrade is pending (`UPDATE_AVAILABLE`).
3. **Controlled Upgrades**:
   - Upgrades use `apt-get install --only-upgrade -y <pkg>` to prevent accidental installation of missing tools during an update command.
4. **Automated Verification**:
   - Following any package update, `inspect_tool()` executes immediately to verify tool integrity and updated binary output.

## Milestone 6 — Tool Configuration Management

1. **User-Level Persistence**:
   - Persistent configuration stored in `~/.config/esim-tools/config.json` (or customizable via `--config`).
2. **Path Resolution Precedence**:
   - Executable lookup follows a strict hierarchy: `User-Configured Custom Path` -> `System PATH` -> `Configured Additional Fallback Paths`.
3. **Environment Injection**:
   - Allows users to bind environment variables (e.g. `GHDL_PREFIX`, `SPICE_LIB_DIR`) specifically for EDA tool probe and execution subshells.
4. **Configuration Validation Audit**:
   - `esim-tools config validate` checks whether custom paths exist, verifies executable permissions (`os.X_OK`), and runs live version probes.


## Expanded Tool Registry — Real-World eSim Toolchain

1. **NgVeri & Verilator Integration**:
   - Added `verilator` (open-source Verilog simulator) and `ngveri` (eSim Verilog-to-Ngspice integration modeler).
   - Validates composite dependency: `ngveri` requires `verilator >= 4.0` and `ngspice >= 26.0`.
2. **OpenModelica (`omc`) Integration**:
   - Added `openmodelica` for multi-domain physical simulation and controller modeling within eSim.


## Windows Support — WingetBackend Architecture

1. **Windows Package Manager (`winget`) Abstraction**:
   - Implements `WingetBackend` supporting silent, unattended installations and upgrades (`--silent --accept-package-agreements`).
   - Automatically maps official Windows IDs (e.g. `KiCad.KiCad`, `GHDL.GHDL`, `OpenModelica.OpenModelica`).
2. **Platform-Aware Auto-Selection**:
   - `ToolInstaller` and `ToolUpdater` automatically choose `AptBackend` on Linux and `WingetBackend` on Windows based on runtime `platform.system()`.
3. **Executable Suffix Resolution**:
   - Binary resolution automatically probes `.exe` suffixes on Windows platforms if candidate paths do not specify an explicit extension.


## Desktop Graphical User Interface (GUI) Architecture

1. **Lightweight Native Dashboard (`src/tool_manager/gui.py`)**:
   - Built using Python's standard `tkinter` and `ttk` libraries for cross-platform visual management without third-party dependencies.
   - Includes real-time summary cards (Total Tools, Installed, Missing, Updates Ready).
2. **Interactive EDA Workflow Tabs**:
   - Tab 1: Live Tool Inspection & Simulation (`on_simulate_install`, `on_simulate_upgrade`).
   - Tab 2: Mixed-Signal Dependency Graph Auditor for VHDL (NGHDL) and Verilog (NgVeri) workflows.
   - Tab 3: Configuration & Custom Paths Manager with file dialog browser and live validation.
3. **Headless Execution Guard**:
   - Detects headless server/CI environments (absence of `$DISPLAY` on Linux) and provides actionable guidance to use CLI mode.
