# eSim Tool Manager

A Python CLI prototype for detecting and managing external tools used by eSim.

## Current milestone

- Loads a JSON registry for Ngspice, GHDL and KiCad.
- Detects executables using `PATH` and configured additional locations.
- Runs each tool's version probe with a timeout.
- Reports missing tools and version-probe failures separately.

Installation support is not implemented in this milestone. GHDL will be the first APT installation target in a later milestone. Ngspice is deliberately not installed through generic APT because eSim's NGHDL setup can provide a customised Ngspice build.

## Requirements

- Python 3.10+
- Ubuntu 24.04 LTS is the primary target.
- macOS can be used for development.

## Set up on macOS or Ubuntu

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Run

```bash
esim-tools list
esim-tools check
```

Or without installing the console command:

```bash
python -m tool_manager list
python -m tool_manager check
```

## Run tests

```bash
pytest
```

## Notes

- A missing executable does not prove that a package is absent; it may be installed outside `PATH`.
- Version probes are tool-specific and may need adjustment for a particular distribution.
- This prototype does not modify system files, install packages, or request administrator privileges.
