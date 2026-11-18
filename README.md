# eSim Tool Manager

A Python CLI tool for detecting, verifying, and managing external EDA tools used by eSim.

## Features

- **Registry & Detection**: JSON-driven registry for tools like Ngspice, GHDL, and KiCad.
- **Path Resolution**: Discovers binaries across standard `PATH` and tool-specific locations (e.g. `~/.nghdl`).
- **Package Manager Abstraction**: Architecture for system package operations with extensible backends.
- **APT Backend & Dry-Run**: Supports simulated (`--dry-run`) and automated package installation for Debian/Ubuntu systems.
- **Safety Guardrails**: Prevents destructive actions (e.g. preserves custom NGHDL Ngspice builds over generic APT packages).
- **Post-Install Verification**: Automatically executes functional version probes after package installation.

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

### Simulate tool installation (Dry Run)
```bash
esim-tools install ghdl --dry-run
```

### Install tool
```bash
esim-tools install ghdl
```

## Testing

Run the test suite:
```bash
pytest -v
```
