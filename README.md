# eSim Tool Manager

A Python CLI tool for detecting, verifying, and managing external EDA tools used by eSim.

## Features

- **Registry & Detection**: JSON-driven registry for tools like Ngspice, GHDL, KiCad, NGHDL, Verilator, NgVeri, and OpenModelica.
- **Path Resolution**: Discovers binaries across standard `PATH` and tool-specific locations (e.g. `~/.nghdl`).
- **Configuration Management**: Persistent user overrides for custom executable paths and environment variables with full validation.
- **Dependency Validation**: Validates inter-tool dependencies (e.g. NGHDL requiring GHDL and Ngspice), checks version constraints, and detects circular dependencies.
- **Interactive Desktop GUI**: Built-in graphical dashboard (`esim-tools gui`) using native Tkinter with real-time metric cards, dependency auditing, and simulation controls.
- **Cross-Platform Package Managers**: Extensible architecture supporting Linux APT (`AptBackend`) and Windows Package Manager (`WingetBackend`) with dry-run support on all platforms.
- **Update Management**: Inspects upstream repositories for candidate versions and upgrades tools with `--only-upgrade`.
- **Safety Guardrails**: Prevents destructive actions (e.g. preserves custom NGHDL Ngspice builds over generic APT packages).
- **Post-Operation Verification**: Automatically executes functional version probes after installation or upgrades.

## Requirements

- Python 3.10+
- Primary target: Ubuntu 24.04 LTS & Windows 10/11
- Supported for cross-platform execution: Ubuntu / Debian / Windows / macOS

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
```

## CLI Usage

### List configured tools
```bash
esim-tools list
```

### Check installed tools and versions
```bash
esim-tools check
```

### Launch Desktop Graphical Dashboard (GUI)
```bash
# Opens the interactive desktop dashboard
esim-tools gui
```

### Configure custom paths and environment
```bash
# View active custom configuration
esim-tools config show

# Set custom executable path for a tool
esim-tools config set-path ngspice /opt/custom/bin/ngspice

# Reset tool path override back to defaults
esim-tools config reset ngspice

# Set custom environment variable for tool execution
esim-tools config set-env GHDL_PREFIX /opt/ghdl

# Remove environment variable
esim-tools config unset-env GHDL_PREFIX

# Audit and validate all configured custom paths
esim-tools config validate
```

### Validate toolchain dependencies
```bash
# Validate dependencies across all configured tools
esim-tools deps

# Validate dependencies for a specific tool (e.g. nghdl)
esim-tools deps nghdl

# Output machine-readable JSON for eSim frontend
esim-tools deps --json
```

### Check for available updates
```bash
# View update status table for all tools
esim-tools updates

# Output update status in machine-readable JSON format
esim-tools updates --json
```

### Simulate and execute tool installation
```bash
# Dry run simulation
esim-tools install ghdl --dry-run

# Real installation
esim-tools install ghdl
```

### Simulate and execute tool updates
```bash
# Dry run simulation
esim-tools update ghdl --dry-run

# Upgrade installed tool
esim-tools update ghdl
```

## Testing

Run the complete test suite:
```bash
pytest -v
```
