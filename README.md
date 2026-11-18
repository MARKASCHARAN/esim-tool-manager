# eSim Tool Manager

A robust, cross-platform foundation for automating the detection, dependency validation, configuration, updating, and installation of external EDA tools integrated into eSim.

[![Cross-Platform CI](https://github.com/MARKASCHARAN/esim-tool-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/MARKASCHARAN/esim-tool-manager/actions/workflows/ci.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

---

## Features

- **Declarative Registry & Detection:** JSON-driven registry for tools like Ngspice, GHDL, KiCad, NGHDL, Verilator, NgVeri, and OpenModelica.
- **Path Resolution Precedence:** 3-tier lookup hierarchy: User-Configured Custom Path -> System `PATH` -> Known Fallback Directories (with automatic `.exe` resolution on Windows).
- **Configuration Management:** Persistent user overrides (`~/.config/esim-tools/config.json`) with subshell environment variable injection and executable path validation.
- **Mixed-Signal Dependency Validation:** Validates composite workflows (VHDL mixed-mode via NGHDL, Verilog mixed-mode via NgVeri) with numerical semantic versioning and DFS circular dependency detection.
- **Interactive Desktop GUI:** Modern graphical dashboard (`esim-tools gui`) built with standard Python Tkinter/ttk featuring live stat cards, tabbed workflow inspection, and simulation triggers.
- **Cross-Platform Package Backends:** Extensible backend architecture supporting native Linux APT (`AptBackend`) and Windows Package Manager (`WingetBackend`), with `--dry-run` simulation on all operating systems.
- **Update Management:** Upstream candidate inspection via package repository caches and non-destructive in-place upgrades (`--only-upgrade`).
- **Action & Audit Logging:** Persistent chronological audit trail of all installations, updates, configuration changes, and errors saved to `~/.config/esim-tools/logs/activity.log`.
- **Safety Guardrails:** Enforces policies preserving custom-compiled builds (e.g., custom NGHDL Ngspice co-simulation harnesses are protected from generic package manager overwrites).

---

## Project Structure

```
esim-tool-manager/
├── .github/
│   └── workflows/
│       └── ci.yml               # Multi-OS CI matrix (Ubuntu, Windows, macOS)
├── config/
│   └── tools.json               # Declarative tool registry & dependency schema
├── docs/
│   ├── design-document.md       # Formal architecture & design document
│   ├── eSim_Tool_Manager_Design_Report.pdf # Evaluator PDF report
│   ├── implementation-notes.md  # Milestone engineering notes
│   └── images/                  # Desktop GUI screenshots
│       ├── gui_dashboard.jpg
│       ├── gui_workflows.jpg
│       └── gui_config.jpg
├── src/
│   └── tool_manager/
│       ├── backends/            # Package manager abstractions
│       │   ├── base.py          # Abstract PackageManagerBackend
│       │   ├── apt.py           # Linux Debian/Ubuntu APT backend
│       │   └── winget.py        # Windows Package Manager backend
│       ├── cli.py               # Unified CLI dispatcher
│       ├── config_manager.py    # Persistent JSON user configuration
│       ├── dependency.py        # Directed graph dependency validator
│       ├── detection.py         # Path resolution & version extractor
│       ├── gui.py               # Native Tkinter desktop dashboard
│       ├── installer.py         # Platform-aware safe installer
│       ├── logger.py            # Action & audit event logging
│       ├── models.py            # Strongly-typed domain dataclasses
│       ├── registry.py          # JSON registry loader
│       └── updater.py           # Upgrade discovery & executor
├── tests/                       # 61 automated unit and mock tests
├── LICENSE                      # GNU General Public License v3.0
├── pyproject.toml               # Package build metadata & dependencies
└── README.md                    # Project documentation & execution guide
```

---

## Requirements

- Python 3.10+
- Primary targets: Ubuntu 24.04 LTS & Windows 10/11
- Supported environments: Ubuntu / Debian / Windows / macOS / GitHub Codespaces

---

## Setup & Installation

### Linux / macOS / GitHub Codespaces:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
```

### Windows (PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -e ".[dev]"
```

---

## CLI Usage & Expected Outputs

### 1. Check System Tool Status
Scans system PATH, custom overrides, and fallback directories:
```bash
esim-tools check
```
**Sample Output:**
```
[FOUND]   Ngspice: 42 (C:\Program Files\Spice\ngspice.exe)
[FOUND]   GHDL: 5.0.1 (/usr/bin/ghdl)
[FOUND]   KiCad: 8.0.2 (/usr/bin/kicad)
[MISSING] NGHDL: executable not found
[MISSING] Verilator: executable not found
[MISSING] NgVeri: executable not found
[MISSING] OpenModelica: executable not found
```

### 2. Validate Mixed-Signal Dependencies
Audits interdependent workflows (VHDL / NGHDL and Verilog / NgVeri):
```bash
esim-tools deps
```
**Sample Output:**
```
====================================================================================================
eSim Mixed-Signal Workflow Dependency Audit
====================================================================================================
Tool       Status     Prerequisite Required   Detected   Detail
----------------------------------------------------------------------------------------------------
NGHDL      SATISFIED  GHDL         >= 1.0.0   5.0.1      Dependency satisfied.
NGHDL      SATISFIED  Ngspice      >= 26.0    42         Dependency satisfied.
NgVeri     MISSING    Verilator    >= 4.0     -          Prerequisite tool 'Verilator' is not installed
NgVeri     SATISFIED  Ngspice      >= 26.0    42         Dependency satisfied.
====================================================================================================
```
Or export as machine-readable JSON for eSim frontends:
```bash
esim-tools deps --json
```

### 3. Check for Upstream Updates
Queries package manager repository caches:
```bash
esim-tools updates
```

### 4. Safe Installation & Updates (with Dry-Run)
```bash
# Preview installation command without making changes
esim-tools install ghdl --dry-run

# Execute live installation
esim-tools install ghdl

# Preview upgrade command
esim-tools update ghdl --dry-run

# Execute live upgrade
esim-tools update ghdl
```

### 5. Custom Path & Environment Variable Configuration
```bash
# Set custom executable override
esim-tools config set-path ngspice /opt/custom/bin/ngspice

# Set environment variable for tool subshells
esim-tools config set-env GHDL_PREFIX /opt/ghdl

# Audit and validate all configured paths
esim-tools config validate

# View active configuration
esim-tools config show

# Reset path override back to system defaults
esim-tools config reset ngspice
```

### 6. Action & Audit Logging
Inspect the chronological record of installations, upgrades, config changes, and errors:
```bash
# Display the last 25 operations
esim-tools log

# Display the last 50 operations
esim-tools log -n 50

# Truncate / clear the action log
esim-tools log --clear
```

---

## Desktop Graphical Dashboard (GUI)

Launch the desktop interface:
```bash
esim-tools gui
```

### Dashboard Screenshots

#### Tab 1: Live Tool Inspection & Simulation Controls
![Desktop Dashboard - Tool Inspection](docs/images/gui_dashboard.jpg)

#### Tab 2: Mixed-Signal Dependency Graph Auditor
![Desktop Dashboard - Workflows](docs/images/gui_workflows.jpg)

#### Tab 3: Configuration & Custom Paths Manager
![Desktop Dashboard - Configuration](docs/images/gui_config.jpg)

---

## Testing & Quality Assurance

Run the complete automated test suite:
```bash
pytest -v
```

> [!NOTE]
> All **61 tests pass 100%** across Linux, Windows, macOS, and headless environments (such as GitHub Codespaces and GitHub Actions CI). The GUI test suite uses isolated variable master binding to run without requiring a physical graphical display.

---

## Design Document & Deliverables

- Detailed Architecture Specification: [docs/design-document.md](docs/design-document.md)
- Evaluator Submission Report (PDF): [docs/eSim_Tool_Manager_Design_Report.pdf](docs/eSim_Tool_Manager_Design_Report.pdf)

---

## License

This project is open-source software licensed under the **GNU General Public License v3.0 (GPLv3)** to align directly with the FOSSEE / IIT Bombay eSim ecosystem. See the [LICENSE](LICENSE) file for complete details.
