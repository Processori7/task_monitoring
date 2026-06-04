"""Управление settings.ini: пользователь, пароль (SHA256), тема."""
from __future__ import annotations

import configparser
import os
import platform
import socket
import sys
import uuid
from pathlib import Path
from typing import Optional


def get_app_root() -> Path:
    """Папка, в которой лежит запускаемый файл (main.py / main.exe).

    При сборке Nuitka sys.argv[0] указывает на .exe, при python main.py —
    на main.py. Папка рядом с ним — корень приложения.
    """
    try:
        return Path(sys.argv[0]).resolve().parent
    except Exception:
        return Path.cwd()


def get_settings_path() -> Path:
    """settings.ini лежит рядом с main.py / main.exe (не в подпапке)."""
    return get_app_root() / "settings.ini"


def get_data_dir() -> Path:
    """Папка для второстепенных данных (tasks.json) — data/ рядом с приложением."""
    base = get_app_root() / "data"
    try:
        base.mkdir(parents=True, exist_ok=True)
    except OSError:
        base = Path(os.path.expanduser("~")) / ".monitoring_system"
        base.mkdir(parents=True, exist_ok=True)
    return base


def get_pc_name() -> str:
    return platform.node() or socket.gethostname() or "PC"


def get_mac_address() -> str:
    """Возвращает MAC-адрес в формате XX:XX:XX:XX:XX:XX."""
    mac_int = uuid.getnode()
    return ":".join(f"{(mac_int >> i) & 0xFF:02X}" for i in range(40, -1, -8))


def get_local_ip() -> str:
    """Возвращает LAN IP (исключая VPN, 127.0.0.1)."""
    from .compat import get_lan_ip
    lan = get_lan_ip()
    if lan:
        return lan
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    finally:
        sock.close()
    return ip


def get_local_ips() -> list[str]:
    """Возвращает список всех LAN IP узла (исключая VPN и 127.0.0.1)."""
    from .compat import get_lan_interfaces
    return sorted({iface["ip"] for iface in get_lan_interfaces()})


class Settings:
    """Обёртка над settings.ini."""

    DEFAULT_THEME = "dark"
    DEFAULT_SSH_PASSWORD = "LAB209!"

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path else get_settings_path()
        self._parser = configparser.ConfigParser()
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            self._parser.read(self.path, encoding="utf-8")
        self._ensure_defaults()

    def _ensure_defaults(self) -> None:
        if "user" not in self._parser:
            self._parser["user"] = {
                "username": "",
                "password_hash": "",
            }
        if "theme" not in self._parser:
            self._parser["theme"] = {"name": self.DEFAULT_THEME}
        if "autorun" not in self._parser:
            self._parser["autorun"] = {"enabled": "false"}
        if "lang" not in self._parser:
            self._parser["lang"] = {"name": "ru"}
        if "system" not in self._parser:
            self._parser["system"] = {
                "pc_name": get_pc_name(),
                "ip": get_local_ip(),
                "mac": get_mac_address(),
                "ssh_password": self.DEFAULT_SSH_PASSWORD,
            }

    def save(self) -> None:
        with self.path.open("w", encoding="utf-8") as fp:
            self._parser.write(fp)

    # ---------- USER ----------
    @property
    def has_user(self) -> bool:
        return bool(self.get("user", "username") and self.get("user", "password_hash"))

    @property
    def username(self) -> str:
        return self.get("user", "username")

    @property
    def password_hash(self) -> str:
        return self.get("user", "password_hash")

    def set_user(self, username: str, password_hash: str) -> None:
        self._parser["user"]["username"] = username
        self._parser["user"]["password_hash"] = password_hash
        self.save()

    # ---------- THEME ----------
    @property
    def theme(self) -> str:
        return self.get("theme", "name", fallback=self.DEFAULT_THEME)

    def set_theme(self, name: str) -> None:
        self._parser["theme"]["name"] = name
        self.save()

    # ---------- SYSTEM ----------
    @property
    def pc_name(self) -> str:
        return self.get("system", "pc_name", fallback=get_pc_name())

    @property
    def pc_ip(self) -> str:
        return self.get("system", "ip", fallback=get_local_ip())

    @property
    def pc_mac(self) -> str:
        return self.get("system", "mac", fallback=get_mac_address())

    @property
    def ssh_password(self) -> str:
        return self.get("system", "ssh_password", fallback=self.DEFAULT_SSH_PASSWORD)

    def set_ssh_password(self, password: str) -> None:
        self._parser["system"]["ssh_password"] = password
        self.save()

    # ---------- AUTORUN ----------
    @property
    def autorun_enabled(self) -> bool:
        return self.get("autorun", "enabled", fallback="false").lower() == "true"

    def set_autorun(self, enabled: bool) -> None:
        self._parser["autorun"]["enabled"] = "true" if enabled else "false"
        self.save()

    # ---------- LANGUAGE ----------
    @property
    def lang(self) -> str:
        return self.get("lang", "name", fallback="ru")

    def set_lang(self, name: str) -> None:
        self._parser["lang"]["name"] = name
        self.save()

    # ---------- helpers ----------
    def get(self, section: str, option: str, fallback: str = "") -> str:
        return self._parser.get(section, option, fallback=fallback)

    def to_dict(self) -> dict:
        return {s: dict(self._parser.items(s)) for s in self._parser.sections()}
