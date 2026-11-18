# eSim Tool Manager

A Python CLI tool for detecting, verifying, and managing external EDA tools used by eSim.

## Features

- **Registry & Detection**: JSON-driven registry for tools like Ngspice, GHDL, KiCad, and NGHDL.
- **Path Resolution**: Discovers binaries across standard `PATH` and tool-specific locations (e.g. `~/.nghdl`).
- **Dependency Validation**: Validates inter-tool dependencies (e.g. NGHDL requiring GHDL and Ngspice), checks version constraints, and detects circular dependencies.
- **Package Manager Abstraction**: Architecture for system package operations with extensible backends.
- **APT Backend & Dry-Run**: Supports simulated (`--dry-run`) and automated package installation for Debian/Ubuntu systems.
- **Update Management**: Inspects upstream repositories for candidate versions and upgrades tools with `--only-upgrade`.
- **Safety Guardrails**: Prevents destructive actions (e.g. preserves custom NGHDL Ngspice builds over generic APT packages).
- **Post-Operation Verification**: Automatically executes functional version probes after installation or upgrades.

## Requirements

- Python 3.10+
- Primary target: Ubuntu 24.04 LTS
- Supported for cross-platform development: macOS / Linux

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
