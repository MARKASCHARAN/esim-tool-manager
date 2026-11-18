import subprocess
from unittest.mock import MagicMock, patch

from tool_manager.backends.apt import AptBackend
from tool_manager.backends.base import BackendExecutionResult


def test_apt_backend_name():
    backend = AptBackend()
    assert backend.name == "apt"


def test_apt_backend_dry_run():
    backend = AptBackend(binary="/usr/bin/apt-get", sudo=True)
    result = backend.install("ghdl", dry_run=True)

    assert result.dry_run is True
    assert result.success is True
    assert result.command == ("sudo", "/usr/bin/apt-get", "install", "-y", "ghdl")
    assert "[DRY RUN]" in result.detail


@patch("subprocess.run")
def test_apt_backend_install_success(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="Setting up ghdl...", stderr="")
    backend = AptBackend(binary="/usr/bin/apt-get", sudo=False)
    result = backend.install("ghdl", dry_run=False)

    assert result.success is True
    assert result.exit_code == 0
    assert "Setting up ghdl" in result.stdout


@patch("subprocess.run")
def test_apt_backend_install_failure(mock_run):
    mock_run.return_value = MagicMock(returncode=100, stdout="", stderr="E: Unable to locate package")
    backend = AptBackend(binary="/usr/bin/apt-get", sudo=False)
    result = backend.install("nonexistent-pkg", dry_run=False)

    assert result.success is False
    assert result.exit_code == 100
    assert "APT exited with code 100" in result.detail


@patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="apt-get", timeout=30))
def test_apt_backend_install_timeout(mock_run):
    backend = AptBackend(binary="/usr/bin/apt-get", sudo=False)
    result = backend.install("ghdl", dry_run=False, timeout=30)

    assert result.success is False
    assert "timed out after 30 seconds" in result.detail


@patch("shutil.which", return_value="/usr/bin/dpkg-query")
@patch("subprocess.run")
def test_apt_backend_is_installed(mock_run, mock_which):
    mock_run.return_value = MagicMock(returncode=0, stdout="install ok installed")
    backend = AptBackend()
    assert backend.is_installed("ghdl") is True

    mock_run.return_value = MagicMock(returncode=1, stdout="unknown ok not-installed")
    assert backend.is_installed("ghdl") is False


def test_apt_backend_update_dry_run():
    backend = AptBackend(binary="/usr/bin/apt-get", sudo=True)
    result = backend.update("ghdl", dry_run=True)

    assert result.dry_run is True
    assert result.success is True
    assert result.command == ("sudo", "/usr/bin/apt-get", "install", "--only-upgrade", "-y", "ghdl")
    assert "[DRY RUN]" in result.detail


@patch("subprocess.run")
def test_apt_backend_update_success(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="Upgraded ghdl", stderr="")
    backend = AptBackend(binary="/usr/bin/apt-get", sudo=False)
    result = backend.update("ghdl", dry_run=False)

    assert result.success is True
    assert result.exit_code == 0


@patch("subprocess.run")
def test_apt_backend_get_candidate_version(mock_run):
    sample_policy = """ghdl:
  Installed: 4.1.0+dfsg-1
  Candidate: 5.0.1+dfsg-2
  Version table:
     5.0.1+dfsg-2 500
        500 http://archive.ubuntu.com/ubuntu noble/universe amd64 Packages
"""
    mock_run.return_value = MagicMock(returncode=0, stdout=sample_policy)
    backend = AptBackend(cache_binary="/usr/bin/apt-cache")
    candidate = backend.get_candidate_version("ghdl")

    assert candidate == "5.0.1+dfsg-2"


@patch("subprocess.run")
def test_apt_backend_get_candidate_version_none(mock_run):
    sample_policy = """ghdl:
  Installed: (none)
  Candidate: (none)
"""
    mock_run.return_value = MagicMock(returncode=0, stdout=sample_policy)
    backend = AptBackend(cache_binary="/usr/bin/apt-cache")
    assert backend.get_candidate_version("ghdl") is None
