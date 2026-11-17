from tool_manager.detection import extract_version


def test_extract_version():
    assert extract_version("GHDL 5.0.1 (Debian 5.0.1+dfsg-2)") == "5.0.1"


def test_extract_version_returns_none_without_version():
    assert extract_version("version information unavailable") is None
