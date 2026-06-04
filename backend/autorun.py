"""Автозагрузка: Windows (Startup shortcut) и Linux (.desktop autostart)."""
from __future__ import annotations

import os
import platform
import sys
from pathlib import Path


def _get_exe_path() -> str:
    """Путь к запускаемому файлу (main.py или main.exe при Nuitka)."""
    return str(Path(sys.argv[0]).resolve())


def _is_nuitka() -> bool:
    return bool(sys.argv[0].endswith(".exe"))


def _pythonw_cmd() -> str:
    """Команда для запуска без консоли (через pythonw или напрямую exe)."""
    if _is_nuitka():
        return _get_exe_path()
    # fallback: pythonw main.py
    root = Path(__file__).resolve().parent.parent
    return f'{sys.executable.replace("python.exe", "pythonw.exe")} "{root / "main.py"}"'


def is_enabled() -> bool:
    system = platform.system()
    if system == "Windows":
        return _is_windows_autorun()
    elif system == "Linux":
        return _is_linux_autorun()
    return False


def enable() -> bool:
    system = platform.system()
    if system == "Windows":
        return _enable_windows()
    elif system == "Linux":
        return _enable_linux()
    return False


def disable() -> bool:
    system = platform.system()
    if system == "Windows":
        return _disable_windows()
    elif system == "Linux":
        return _disable_linux()
    return False


# ─── Windows: Startup folder shortcut ───────────────────────────────────

def _startup_dir() -> Path:
    return Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _shortcut_path() -> Path:
    return _startup_dir() / "Monitoring System.lnk"


def _is_windows_autorun() -> bool:
    return _shortcut_path().exists()


def _enable_windows() -> bool:
    """Создаёт .lnk ярлык в Startup через PowerShell (без окон)."""
    try:
        _startup_dir().mkdir(parents=True, exist_ok=True)
        target = _pythonw_cmd()
        ps = (
            f"$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{_shortcut_path()}'); "
            f"$s.TargetPath = '{target}'; "
            f"$s.WorkingDirectory = '{Path(target).parent}'; "
            f"$s.Description = 'Monitoring System'; "
            f"$s.Save()"
        )
        import subprocess
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, timeout=30,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return _shortcut_path().exists()
    except Exception:
        return False


def _disable_windows() -> bool:
    try:
        if _shortcut_path().exists():
            _shortcut_path().unlink()
        return True
    except Exception:
        return False


# ─── Linux: .desktop autostart ──────────────────────────────────────────

def _autostart_dir() -> Path:
    return Path.home() / ".config" / "autostart"


def _desktop_file() -> Path:
    return _autostart_dir() / "monitoring-system.desktop"


def _is_linux_autorun() -> bool:
    return _desktop_file().exists()


def _enable_linux() -> bool:
    try:
        d = _autostart_dir()
        d.mkdir(parents=True, exist_ok=True)
        cmd = _pythonw_cmd()
        desktop = (
            "[Desktop Entry]\n"
            f"Name=Monitoring System\n"
            f"Comment=Система мониторинга ПК\n"
            f"Exec={cmd}\n"
            "Type=Application\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n"
        )
        _desktop_file().write_text(desktop, encoding="utf-8")
        _desktop_file().chmod(0o755)
        return True
    except Exception:
        return False


def _disable_linux() -> bool:
    try:
        if _desktop_file().exists():
            _desktop_file().unlink()
        return True
    except Exception:
        return False
