"""Кроссплатформенные утилиты: скрытие окон subprocess, поиск Chrome, сетевые интерфейсы."""
from __future__ import annotations

import os
import platform
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def subprocess_kwargs() -> Dict[str, Any]:
    """Дополнительные kwargs для subprocess, скрывающие окно CMD на Windows."""
    if platform.system() == "Windows":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def find_chrome() -> Optional[str]:
    """Ищет путь к Chrome/Chromium."""
    if platform.system() == "Windows":
        candidates = [
            os.environ.get("LOCALAPPDATA", "") + r"\Google\Chrome\Application\chrome.exe",
            os.environ.get("PROGRAMFILES", "") + r"\Google\Chrome\Application\chrome.exe",
            os.environ.get("PROGRAMFILES(X86)", "") + r"\Google\Chrome\Application\chrome.exe",
            os.environ.get("LOCALAPPDATA", "") + r"\Chromium\Application\chrome.exe",
        ]
    elif platform.system() == "Darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
    else:
        candidates = [
            "/usr/bin/google-chrome",
            "/usr/bin/chromium-browser",
            "/usr/bin/chromium",
        ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def open_app_window(url: str) -> bool:
    """Открывает URL в Chrome app window (отдельное окно, без вкладок)."""
    chrome = find_chrome()
    if chrome:
        kw = subprocess_kwargs()
        try:
            subprocess.Popen(
                [chrome, f"--app={url}", "--new-window"],
                **kw,
            )
            return True
        except Exception:
            pass
    import webbrowser
    webbrowser.open(url)
    return False


# ─── Сетевые интерфейсы ────────────────────────────────────────────────

_VPN_KEYWORDS = ["tun", "tap", "vpn", "utun", "ppp", "wg", "openvpn", "tailscale", "zerotier", "nordlynx"]


def _is_vpn_name(name: str) -> bool:
    name_lower = name.lower()
    return any(kw in name_lower for kw in _VPN_KEYWORDS)


def get_lan_interfaces() -> List[Dict[str, Any]]:
    """Возвращает список LAN-интерфейсов (исключая VPN, loopback, APIPA, WSL)."""
    import psutil
    result: List[Dict[str, Any]] = []
    for name, addrs in psutil.net_if_addrs().items():
        if _is_vpn_name(name):
            continue
        name_lower = name.lower()
        if "wsl" in name_lower or "virtual" in name_lower:
            continue
        for addr in addrs:
            if addr.family != socket.AF_INET:
                continue
            ip = addr.address
            if ip.startswith("127.") or ip.startswith("169.254."):
                continue
            result.append({
                "name": name,
                "ip": ip,
                "netmask": addr.netmask or "255.255.255.0",
            })
    # Сортируем: предпочитаем 192.168.x.x, 10.x.x.x, 172.x.x.x
    def _sort_key(iface: Dict[str, Any]) -> int:
        ip = iface["ip"]
        if ip.startswith("192.168."):
            return 0
        if ip.startswith("10."):
            return 1
        if ip.startswith("172."):
            return 2
        return 3
    result.sort(key=_sort_key)
    return result


def get_all_interfaces() -> List[Dict[str, Any]]:
    """Возвращает ВСЕ интерфейсы (включая VPN), для бродкаста."""
    import psutil
    result: List[Dict[str, Any]] = []
    for name, addrs in psutil.net_if_addrs().items():
        for addr in addrs:
            if addr.family == socket.AF_INET and not addr.address.startswith("127."):
                result.append({
                    "name": name,
                    "ip": addr.address,
                    "netmask": addr.netmask or "255.255.255.0",
                })
    return result


def get_broadcast_addresses() -> List[str]:
    """Возвращает broadcast-адреса для ВСЕХ интерфейсов (включая VPN)."""
    bc: List[str] = []
    for iface in get_all_interfaces():
        ip = iface["ip"]
        mask = iface["netmask"]
        try:
            ip_int = _ip_to_int(ip)
            mask_int = _ip_to_int(mask)
            bc_int = ip_int | (~mask_int & 0xFFFFFFFF)
            bc.append(_int_to_ip(bc_int))
        except Exception:
            continue
    return bc


def get_lan_ip() -> Optional[str]:
    """Возвращает первый LAN IP (исключая VPN), или None."""
    ifaces = get_lan_interfaces()
    if ifaces:
        return ifaces[0]["ip"]
    return None


def _ip_to_int(ip: str) -> int:
    parts = [int(p) for p in ip.split(".")]
    return (parts[0] << 24) | (parts[1] << 16) | (parts[2] << 8) | parts[3]


def _int_to_ip(n: int) -> str:
    return f"{(n >> 24) & 0xFF}.{(n >> 16) & 0xFF}.{(n >> 8) & 0xFF}.{n & 0xFF}"

