# Architecture & Design Document: Automated Tool Manager for eSim

**FOSSEE — IIT Bombay | eSim Winter Internship 2026**  
**Task 5: Tool Manager (CSE and related fields)**  
**Author:** Marka Sai Charan  
**Repository:** [https://github.com/MARKASCHARAN/esim-tool-manager](https://github.com/MARKASCHARAN/esim-tool-manager)  
**Version:** 1.0.0  

---

## 1. Executive Summary

eSim is an open-source Electronic Design Automation (EDA) suite developed by FOSSEE at IIT Bombay. It integrates complex external simulation, modeling, and layout engines—such as Ngspice, KiCad, GHDL, Verilator, NGHDL, NgVeri, and OpenModelica—to deliver an integrated circuit design workflow. Managing these heterogeneous external tools across operating systems (Linux, Windows, macOS) is challenging due to varying package managers, complex co-simulation dependencies (e.g., mixed-mode VHDL and Verilog simulation), custom compile configurations, and environment variable paths.

The **eSim Automated Tool Manager** is an enterprise-grade, extensible Python solution engineered to manage the complete lifecycle of eSim's external toolchain:
- **Automated Detection & Health Probing:** Dynamic discovery across custom overrides, system `PATH`, and tool-specific directories.
- **Cross-Platform Package Management:** Native package backend abstractions for Linux (`apt`) and Windows (`winget`), with dry-run simulation for non-native environments.
- **Mixed-Signal Dependency Validation:** Cycle-safe directed dependency graph analysis ensuring compiler and simulation version compatibility for composite workflows like NGHDL (VHDL + Ngspice) and NgVeri (Verilog + Ngspice).
- **Conservative Update Management:** Upstream candidate inspection and non-destructive in-place upgrades.
- **User Configuration & Environment Management:** Persistent configuration storage with subshell environment variable injection and path validation.
- **Dual User Interface:** A complete Command-Line Interface (CLI) and a native Graphical User Interface (GUI) desktop dashboard with real-time health metrics.

---

## 2. Requirements Traceability Matrix

The FOSSEE Task 5 screening criteria required meeting **at least two** requirements from the problem statement. The implemented system fulfills **all core requirements and all optional features**:

| Requirement | Internship Specification | Implementation Component | Verification Test Suite |
| :--- | :--- | :--- | :--- |
| **1. Tool Installation Management** | Auto-download/install required tools (Ngspice, KiCad, GHDL, etc.), environment compatibility (Linux/Windows), version control. | `src/tool_manager/installer.py`, `backends/apt.py`, `backends/winget.py` | `tests/test_installer.py`, `tests/test_backends.py`, `tests/test_winget.py` |
| **2. Update and Upgrade System** | Check upstream tool updates, minimal manual intervention upgrade. | `src/tool_manager/updater.py`, `backends/base.py` | `tests/test_updater.py` |
| **3. Configuration Handling** | Path management, environment variable injection, user settings persistence. | `src/tool_manager/config_manager.py`, `src/tool_manager/detection.py` | `tests/test_config.py` |
| **4. Dependency Checker** | Check interdependent tool prerequisites, numerical version validation, missing/incompatible feedback. | `src/tool_manager/dependency.py` | `tests/test_dependency.py` |
| **5. User Interface** | Simple, user-friendly CLI and GUI, installed tool viewer, version auditor, operation logs. | `src/tool_manager/cli.py`, `src/tool_manager/gui.py` | `tests/test_gui.py`, `tests/test_config.py` |
| **Optional 1: Cross-Platform Support** | Multi-OS support across Linux (Debian/Ubuntu), Windows, and macOS. | Native dispatch in `installer.py`, `detection.py`, `.exe` resolution | GitHub Actions Multi-OS CI Matrix |
| **Optional 2: Package Managers** | Integration with standard package managers (`apt`, `winget`). | `AptBackend` (`apt-get`, `dpkg-query`), `WingetBackend` (`winget`) | `tests/test_backends.py`, `tests/test_winget.py` |

---

## 3. High-Level System Architecture

### 3.1. Layered System Architecture

The tool manager employs a modular, layered architecture adhering to the Single Responsibility Principle (SRP) and Dependency Inversion Principle (DIP).

```
                      +-----------------------------------+
                      |         Presentation Layer        |
                      |  +-------------+  +------------+  |
                      |  |     CLI     |  | Desktop GUI|  |
                      |  |  (argparse) |  |  (Tkinter) |  |
                      +--+------+------+--+------+-----+--+
                                |                |
                                v                v
                      +-----------------------------------+
                      |      Application Service Layer    |
                      |  +-----------------------------+  |
                      |  |       ToolInstaller         |  |
                      |  |       ToolUpdater           |  |
                      |  |       DependencyValidator   |  |
                      |  |       ConfigManager         |  |
                      +--+--------------+--------------+--+
                                        |
                 +----------------------+----------------------+
                 |                      |                      |
                 v                      v                      v
      +--------------------+  +--------------------+  +--------------------+
      |  Registry & Models |  |   Path Resolution  |  |  Package Backends  |
      |  (config/tools.json|  |    & Version Probe |  |     (Abstract)     |
      |   models.py)       |  |   (detection.py)   |  |                    |
      +--------------------+  +--------------------+  +----+----------+----+
                                                           |          |
                                                           v          v
                                                    +------------+ +-------------+
                                                    | AptBackend | |WingetBackend|
                                                    | (Linux)    | | (Windows)   |
                                                    +------------+ +-------------+
                                                           |              |
                                                           v              v
                                                    +----------------------------+
                                                    |     External EDA Tools     |
                                                    | Ngspice, KiCad, GHDL,      |
                                                    | Verilator, NGHDL, NgVeri,  |
                                                    | OpenModelica               |
                                                    +----------------------------+
```

### 3.2. Sequence & Component Interaction Flow

The following sequence diagram details the end-to-end execution flow of an installation or update operation, including dependency validation, safety policy enforcement, backend package manager invocation, post-installation verification, and audit logging:

```mermaid
sequenceDiagram
    autonumber
    actor User as "User (CLI / GUI)"
    participant App as "ToolInstaller / ToolUpdater"
    participant Dep as "DependencyValidator"
    participant Log as "Action Logger"
    participant Back as "PackageManagerBackend"
    participant Detect as "detection.inspect_tool"
    participant OS as "System OS / PATH"

    User->>App: install(tool_key, dry_run)
    App->>Log: log_action("INSTALL_ATTEMPT", tool_key)

    alt Strategy is Protected (e.g., esim_nghdl)
        App->>Log: log_action("INSTALL", tool_key, "BLOCKED")
        App-->>User: Abort - Custom build protected from overwrite
    else Valid Strategy (apt / winget)
        App->>Dep: validate_dependencies(tool_key)
        Dep->>Detect: inspect prerequisites
        Detect-->>Dep: Prerequisite status and version
        Dep-->>App: DependencyReport

        alt Dependencies Missing or Incompatible
            App->>Log: log_action("INSTALL", tool_key, "ABORTED")
            App-->>User: Report missing prerequisites and version constraints
        else Dry-Run Mode Enabled
            App->>Back: install(package_name, dry_run=True)
            Back-->>App: Simulated command string
            App->>Log: log_action("INSTALL_DRY_RUN", tool_key, "SUCCESS")
            App-->>User: "[DRY RUN] Would execute command"
        else Live Installation Execution
            App->>Back: install(package_name, dry_run=False)
            Back->>OS: Subprocess exec (apt-get / winget)
            OS-->>Back: Exit code and stdout/stderr
            Back-->>App: InstallationResult

            alt Backend Execution Failed
                App->>Log: log_action("INSTALL", tool_key, "FAILED")
                App-->>User: Installation failed with package manager error
            else Backend Execution Succeeded
                App->>Detect: inspect_tool(tool)
                Detect->>OS: Execute version probe (e.g., ghdl --version)
                OS-->>Detect: Version output stream
                Detect-->>App: ToolResult (INSTALLED / NOT_FOUND)

                alt Functional Probe Succeeded
                    App->>Log: log_action("INSTALL", tool_key, "SUCCESS")
                    App-->>User: Successfully installed and verified
                else Functional Probe Failed
                    App->>Log: log_action("INSTALL", tool_key, "FAILED")
                    App-->>User: Package installed but functional probe failed
                end
            end
        end
    end
```

---

## 4. Module Breakdown & Component Design

### 4.1. Domain Models (`src/tool_manager/models.py`)
Encapsulates strongly typed dataclasses and enumeration types:
- `ToolDefinition`: Declarative representation of an external EDA tool (key, executable binary, version probe flags, minimum version constraint, package manager installation strategy, inter-tool dependencies).
- `ToolStatus`: State enumeration (`INSTALLED`, `NOT_FOUND`, `VERSION_MISMATCH`).
- `ToolResult`: Detection result holding runtime executable path and parsed version string.
- `DependencyStatus` & `DependencyReport`: Audit status (`SATISFIED`, `MISSING`, `INCOMPATIBLE`, `CIRCULAR_DEPENDENCY`).
- `ToolUpdateStatus` & `UpdateReport`: Update evaluation (`UP_TO_DATE`, `UPDATE_AVAILABLE`, `NOT_INSTALLED`, `UNSUPPORTED_STRATEGY`).
- `ConfigValidationResult`: Path validation report (`VALID`, `NOT_FOUND`, `NOT_EXECUTABLE`, `VERSION_ERROR`).

### 4.2. Declarative Tool Registry (`src/tool_manager/registry.py`)
Loads tool definitions from `config/tools.json`. Isolates tool metadata from application code, allowing new EDA tools (such as Magic, Netgen, or Xyce) to be registered by adding JSON schema definitions without modifying Python source files.

**Supported Tools in Registry:**
1. **Ngspice:** Circuit simulation engine.
2. **KiCad:** Schematic capture and PCB layout suite.
3. **GHDL:** VHDL simulator and compiler.
4. **NGHDL:** Mixed-signal VHDL co-simulation engine for eSim.
5. **Verilator:** High-performance Verilog/SystemVerilog simulator.
6. **NgVeri:** Mixed-signal Verilog co-simulation modeler for eSim.
7. **OpenModelica (`omc`):** Multi-domain physical modeling and simulation engine.

#### 4.2.1. JSON Registry Schema & Extension Guide

The tool registry uses a declarative JSON schema defined in `config/tools.json`. Each entry defines metadata, discovery paths, version probe commands, cross-platform package manager IDs, and inter-tool dependencies:

```json
{
  "key": "verilator",
  "name": "Verilator",
  "description": "High-performance open-source Verilog and SystemVerilog simulator.",
  "category": "hdl",
  "executable": "verilator",
  "version_command": ["verilator", "--version"],
  "additional_paths": [
    "/usr/local/bin",
    "/usr/bin"
  ],
  "minimum_version": "4.0.0",
  "installation": {
    "strategy": "apt",
    "package_name": "verilator",
    "winget_id": "Verilator.Verilator"
  },
  "dependencies": {}
}
```

**Step-by-Step: Adding a New Tool (e.g. `xyce` or `magic`) in Under 30 Seconds**
A FOSSEE maintainer can add support for a new EDA tool without writing a single line of Python:
1. Open `config/tools.json`.
2. Append a new JSON block with the tool's binary name, probe command, and package manager targets:
   ```json
   "magic": {
     "key": "magic",
     "name": "Magic VLSI",
     "description": "Open-source VLSI layout and DRC tool.",
     "category": "layout",
     "executable": "magic",
     "version_command": ["magic", "--version"],
     "additional_paths": ["/usr/local/bin"],
     "minimum_version": "8.3.0",
     "installation": {
       "strategy": "apt",
       "package_name": "magic"
     },
     "dependencies": {}
   }
   ```
3. Run `esim-tools list` or `esim-tools check`. The tool manager automatically detects `magic`, probes its version, audits dependencies, and enables `install`/`update` commands immediately.

### 4.3. Detection & Version Extraction (`src/tool_manager/detection.py`)
Implements a 3-tier executable search hierarchy:
1. **User Custom Override:** Evaluated first via `ConfigManager.get_custom_path(tool_key)`.
2. **System Environment `PATH`:** Evaluated via `shutil.which()`.
3. **Known Fallback Directories:** Tool-specific locations (e.g., `~/.nghdl/install_dir/bin/ngspice`, `/usr/local/bin`).
4. **Windows Suffix Resolution:** Automatically appends and tests `.exe` on Windows if absent.

**Semantic Version Parsing:** Executes the tool's configured version probe (e.g., `ngspice --version`) in a sandboxed subprocess and applies regex matching (`r"(\d+\.\d+(?:\.\d+)?)"`) to extract standardized version strings.

### 4.4. Package Manager Abstraction (`src/tool_manager/backends/`)
Defines the `PackageManagerBackend` abstract base class with a uniform lifecycle interface:
- `is_available() -> bool`
- `is_installed(pkg_name: str) -> bool`
- `install(pkg_name: str, dry_run: bool = False) -> InstallationResult`
- `update(pkg_name: str, dry_run: bool = False) -> UpdateResult`
- `get_candidate_version(pkg_name: str) -> Optional[str]`

#### Concrete Implementations:
- **`AptBackend` (Linux):** Interfaces with `apt-get` and `dpkg-query`. Enforces non-interactive execution (`DEBIAN_FRONTEND=noninteractive`). Checks updates via `apt-cache policy`. Enforces safe updates via `apt-get install --only-upgrade -y <pkg>`.
- **`WingetBackend` (Windows):** Interfaces with Windows Package Manager CLI. Runs silent unattended operations (`--silent --accept-package-agreements --accept-source-agreements`). Maps official IDs (e.g., `KiCad.KiCad`, `GHDL.GHDL`, `OpenModelica.OpenModelica`).

### 4.5. Safe Installation Engine (`src/tool_manager/installer.py`)
Coordinates tool installation with safety policies:
- **Platform-Aware Auto-Selection:** Selects `AptBackend` on Linux, `WingetBackend` on Windows, and dry-run simulation mode on macOS.
- **Safety Guardrails for Custom Builds:** Blocks generic overwrite of `esim_nghdl` custom Ngspice builds to prevent breaking eSim's co-simulation harness.
- **Post-Installation Verification:** Immediately invokes `inspect_tool()` upon package manager completion to verify that the executable was properly created and responds to version commands.

### 4.6. Mixed-Signal Dependency Validator (`src/tool_manager/dependency.py`)
eSim features complex multi-domain simulation:
- **VHDL Mixed-Signal Flow (NGHDL):** Requires `ghdl >= 1.0.0` and `ngspice >= 26.0`.
- **Verilog Mixed-Signal Flow (NgVeri):** Requires `verilator >= 4.0` and `ngspice >= 26.0`.

**Key Capabilities:**
- **Numerical Semantic Version Parsing:** Decomposes versions into integer tuples `(major, minor, patch)` to evaluate `>=` constraints accurately (preventing alphabetical string errors like `"26.0" < "9.0"`).
- **Cycle Detection:** Implements a Depth-First Search (DFS) graph cycle traversal to identify circular dependencies before verification.
- **Structured Reporting:** Produces both formatted terminal tables and machine-readable JSON exports.

### 4.7. Update & Upgrade Management (`src/tool_manager/updater.py`)
- **Upstream Discovery:** Queries backend repository caches (`apt-cache policy` / `winget show`) to compare installed versions against upstream candidates.
- **Controlled Upgrades:** Uses conservative upgrade flags (`--only-upgrade`) to ensure uninstalled packages are not accidentally pulled into the system.
- **Post-Upgrade Functional Check:** Verifies executable health after upgrades.

### 4.8. User Configuration & Environment Persistence (`src/tool_manager/config_manager.py`)
- **Storage:** Persists custom configuration in `~/.config/esim-tools/config.json`.
- **Environment Variable Injection:** Allows users to define environment variables (such as `GHDL_PREFIX` or `SPICE_LIB_DIR`) that are automatically injected into tool subshells.
- **Path Validation:** `validate_configuration()` audits custom binary overrides for existence, file executable permissions (`os.X_OK`), and version output compatibility.

### 4.9. Desktop Graphical User Interface (`src/tool_manager/gui.py`)
A desktop dashboard built with native Python Tkinter/ttk (zero external pip GUI dependencies):
- **Live Metric Cards:** Instant count of Total Registered Tools, Installed Tools, Missing Tools, and Updates Ready.
- **Tab 1: Tool Inspection & Package Operations:** Live tabular treeview of all EDA tools, detection status, installed versions, upstream versions, and simulation buttons (`Simulate Installation`, `Simulate Upgrade`).
- **Tab 2: Mixed-Signal Workflows:** Visual audit of NGHDL (VHDL) and NgVeri (Verilog) co-simulation prerequisites with clear status badges.
- **Tab 3: Configuration & Custom Paths:** Dropdown selector and file dialog browser (`Browse...`) to set custom paths, validate executable binaries, and reset to defaults.
- **Headless Protection:** Detects headless Linux servers and prints clear guidance to use CLI mode.
- **Isolated Variable Master Binding:** All widgets and `StringVar` instances explicitly bind to the root window to ensure clean unit test mockability without requiring an active display.

### 4.10. Unified Command-Line Interface (`src/tool_manager/cli.py`)
Provides an intuitive command structure:
- `esim-tools list`: List registered tools and installation strategies.
- `esim-tools check`: Detect installed tools, binary paths, and versions.
- `esim-tools deps [--json]`: Audit inter-tool dependencies and mixed-signal workflows.
- `esim-tools updates`: Scan package repositories for available updates.
- `esim-tools update <tool> [--dry-run]`: Upgrade an installed tool.
- `esim-tools install <tool> [--dry-run]`: Install a missing tool.
- `esim-tools config [show|set-path|set-env|validate|reset]`: Manage configuration overrides.
- `esim-tools log [-n N] [--clear]`: View or clear system action and audit logs.
- `esim-tools gui`: Launch the desktop dashboard.

### 4.11. Action & Audit Logging Architecture (`src/tool_manager/logger.py`)

Requirement 5 explicitly specifies: *"Provide a log of actions taken (e.g., installations, updates, errors)."*

The logging subsystem persists chronological, structured audit events to `~/.config/esim-tools/logs/activity.log` (configurable via `ESIM_TOOLS_LOG_DIR`).

**Log Entry Format:**
```
[YYYY-MM-DD HH:MM:SS] [STATUS ] [ACTION            ] tool=tool_key     | Details
```

**Log Levels & Statuses:**
- `SUCCESS`: Successful installation, update, or verification.
- `FAILED`: Execution error, broken probe, or package manager failure.
- `BLOCKED`: Prevented by safety policy (e.g., preservation of custom NGHDL Ngspice).
- `SAVED` / `RESET` / `REMOVED`: Configuration and environment mutations.
- `INFO`: Discovery probes, dry-run simulations, and cache inspections.

**Audit Inspection:**
Users and evaluators can inspect recent activity directly from the CLI without parsing raw files:
```bash
# View last 25 operations
esim-tools log

# View last 50 operations
esim-tools log -n 50

# Truncate / reset log
esim-tools log --clear
```

---

## 5. Security & Safety Principles

1. **Non-Destructive Simulation (`--dry-run`):** Every mutation operation (installation, upgrade) supports dry-run mode, enabling safe preview and execution in testing/development environments.
2. **Preservation of Custom eSim Artifacts:** The manager explicitly enforces safety policies prohibiting generic package manager updates on custom-compiled components like eSim NGHDL Ngspice.
3. **Execution Timeouts:** All external subprocess probes enforce a default 10-second timeout to prevent deadlocks from interactive tool prompts.
4. **Least-Privilege Environment Injection:** Custom environment variables are scoped exclusively to the subprocess subshells executing tool probes, preventing host environment contamination.

---

## 6. Testing & Quality Assurance Strategy

The project includes an automated test suite with **61 unit and mock tests** achieving comprehensive test coverage:

- **Registry & Detection Tests (`tests/test_registry.py`, `tests/test_detection.py`):** Schema validation, 3-tier path precedence, fallback paths, version regex extraction.
- **Package Backend Tests (`tests/test_backends.py`, `tests/test_winget.py`):** APT and Winget command line generation, exit code handling, candidate version parsing, timeout handling.
- **Installation & Update Tests (`tests/test_installer.py`, `tests/test_updater.py`):** Strategy enforcement, safety policy protection, post-operation verification.
- **Dependency & Cycle Tests (`tests/test_dependency.py`):** Semantic version comparisons, missing prerequisite handling, DFS cycle detection, NgVeri/NGHDL composite requirements.
- **Configuration Tests (`tests/test_config.py`):** Persistence, path overrides, environment variable injection, path validation.
- **Action & Audit Logger Tests (`tests/test_logger.py`):** Log format validation, recent line slicing, file truncation, CLI command execution.
- **GUI Tests (`tests/test_gui.py`):** Headless display detection, exit codes, mock state synchronization.

### Continuous Integration Matrix (`.github/workflows/ci.yml`)
The GitHub Actions workflow runs automated testing on every push and pull request across:
- **Operating Systems:** `ubuntu-latest`, `windows-latest`, `macos-latest`
- **Python Versions:** `3.10`, `3.11`, `3.12`
- **Smoke Tests:** Full CLI command suite validation across all matrix targets.

---

## 7. Conclusion

The eSim Automated Tool Manager provides an architecturally rigorous, cross-platform foundation for automating EDA external dependencies. By combining robust package manager abstractions, safe version validation, co-simulation dependency analysis, persistent configuration, and dual CLI/GUI interfaces, it directly solves the operational challenges faced by eSim engineers and researchers.

