import os
from datetime import datetime
from pathlib import Path
from typing import Optional


def get_log_dir() -> Path:
    """Resolve directory where action and audit logs are persisted."""
    custom_dir = os.environ.get("ESIM_TOOLS_LOG_DIR")
    if custom_dir:
        path = Path(custom_dir).expanduser()
    else:
        path = Path.home() / ".config" / "esim-tools" / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_log_file_path() -> Path:
    """Get absolute path to activity.log."""
    return get_log_dir() / "activity.log"


def log_action(
    action: str,
    tool: str = "-",
    status: str = "INFO",
    details: str = "",
    log_file: Optional[Path] = None,
) -> str:
    """Record a structured action or audit event to activity.log."""
    target_file = log_file or get_log_file_path()
    target_file.parent.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    action_clean = action.upper().strip()
    status_clean = status.upper().strip()
    details_clean = f" | {details}" if details else ""

    entry = f"[{timestamp}] [{status_clean:<7}] [{action_clean:<18}] tool={tool:<12}{details_clean}\n"

    try:
        with open(target_file, "a", encoding="utf-8") as f:
            f.write(entry)
    except OSError:
        pass

    return entry.strip()


def get_recent_logs(max_lines: int = 50, log_file: Optional[Path] = None) -> list[str]:
    """Retrieve the most recent log entries."""
    target_file = log_file or get_log_file_path()
    if not target_file.exists():
        return []

    try:
        with open(target_file, "r", encoding="utf-8") as f:
            lines = [line.rstrip("\n") for line in f if line.strip()]
        return lines[-max_lines:]
    except OSError:
        return []


def clear_logs(log_file: Optional[Path] = None) -> bool:
    """Clear all entries in activity.log."""
    target_file = log_file or get_log_file_path()
    if not target_file.exists():
        return True

    try:
        with open(target_file, "w", encoding="utf-8") as f:
            f.write("")
        return True
    except OSError:
        return False

