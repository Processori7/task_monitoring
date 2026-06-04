"""Сбор данных о системе: CPU, GPU, RAM, сервисы/порты, IP, MAC."""
from __future__ import annotations

import json as _json
import platform
import socket
import subprocess
import sys as _sys
from typing import Any, Dict, List

import psutil

from .compat import subprocess_kwargs
from .settings import get_local_ip, get_mac_address, get_pc_name

_kw = subprocess_kwargs()


def _get_cpu_model() -> str:
    """Возвращает название процессора (кроссплатформенно)."""
    if _sys.platform == "win32":
        try:
            out = subprocess.check_output(
                ["wmic", "cpu", "get", "name"],
                encoding="utf-8", timeout=3, **_kw,
            )
            for line in out.strip().split("\n"):
                line = line.strip()
                if line and "Name" not in line:
                    return line
        except Exception:
            pass
    else:
        try:
            with open("/proc/cpuinfo") as f:
                for line in f:
                    if line.startswith("model name"):
                        return line.split(":", 1)[1].strip()
        except Exception:
            pass
    return platform.processor() or "unknown"


def get_cpu_info() -> Dict[str, Any]:
    freq = psutil.cpu_freq()
    return {
        "model": _get_cpu_model(),
        "percent": psutil.cpu_percent(interval=0.3),
        "cores_physical": psutil.cpu_count(logical=False) or 0,
        "cores_logical": psutil.cpu_count(logical=True) or 0,
        "frequency_mhz": round(freq.current, 1) if freq else 0,
        "arch": platform.machine() or "unknown",
    }


def get_memory_info() -> Dict[str, Any]:
    mem = psutil.virtual_memory()
    return {
        "total": mem.total,
        "used": mem.used,
        "percent": mem.percent,
        "available": mem.available,
    }


def get_disk_info() -> Dict[str, Any]:
    disks = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        disks.append({
            "device": part.device,
            "mountpoint": part.mountpoint,
            "fstype": part.fstype,
            "total": usage.total,
            "used": usage.used,
            "percent": usage.percent,
        })
    return {"disks": disks}


def get_listening_ports() -> List[Dict[str, Any]]:
    """Список открытых LISTEN-портов (локальные сервисы)."""
    ports: List[Dict[str, Any]] = []
    try:
        connections = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, OSError):
        return ports
    seen = set()
    for conn in connections:
        if conn.status != psutil.CONN_LISTEN:
            continue
        laddr = conn.laddr
        if not laddr:
            continue
        key = (laddr.ip, laddr.port)
        if key in seen:
            continue
        seen.add(key)
        try:
            service = socket.getservbyport(laddr.port) if laddr.port else "unknown"
        except (OSError, OverflowError):
            service = "unknown"
        try:
            proc_name = conn.pid and (psutil.Process(conn.pid).name()) or "system"
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            proc_name = "system"
        ports.append({
            "ip": laddr.ip,
            "port": laddr.port,
            "service": service,
            "process": proc_name,
        })
    ports.sort(key=lambda p: p["port"])
    return ports


def get_gpu_info() -> Dict[str, Any]:
    """Информация о видеокартах: имя, память, загрузка (%)."""
    gpus: list[dict] = []
    error: str | None = None

    # --- nvidia-smi (NVIDIA, Windows + Linux) ---
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi", "--query-gpu=index,name,memory.total,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            encoding="utf-8", timeout=5, **_kw,
        )
        for line in out.strip().split("\n"):
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 4:
                gpus.append({
                    "name": parts[1],
                    "memory_mb": int(float(parts[2])) if parts[2].replace(".", "").isdigit() else 0,
                    "load_percent": round(float(parts[3]), 1) if parts[3].replace(".", "").isdigit() else 0.0,
                    "vendor": "NVIDIA",
                })
    except (FileNotFoundError, subprocess.TimeoutExpired, subprocess.CalledProcessError, OSError):
        pass

    # --- Windows: WMI через PowerShell (для любых GPU, если nvidia-smi не сработал) ---
    if not gpus and _sys.platform == "win32":
        try:
            ps_cmd = (
                "Get-CimInstance Win32_VideoController "
                "| Select-Object Name, AdapterRAM "
                "| ConvertTo-Json"
            )
            result = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                encoding="utf-8", timeout=10, **_kw,
            )
            data = _json.loads(result)
            if isinstance(data, dict):
                data = [data]
            for gpu in data:
                name = gpu.get("Name", "Unknown GPU")
                ram_bytes = gpu.get("AdapterRAM") or 0
                ram_mb = ram_bytes // (1024 * 1024) if ram_bytes else 0
                gpus.append({
                    "name": name.strip(),
                    "memory_mb": ram_mb,
                    "load_percent": 0.0,
                    "vendor": "Other",
                })

            # GPU load via Performance Counters (Windows 10+)
            if gpus:
                ps_perf = (
                    "$samples = Get-Counter '\\GPU(*)\\*' -SampleInterval 0 -MaxSamples 1 -ErrorAction SilentlyContinue; "
                    "if ($samples) { "
                    "  $samples.CounterSamples "
                    "  | Where-Object { $_.Path -like '*% GPU Time*' -and $_.Status -eq 0 } "
                    "  | Select-Object @{N='i';E={[int]($_.Path -split '#|_')[1]}}, @{N='load';E={[math]::Round($_.CookedValue,1)}} "
                    "  | ConvertTo-Json "
                    "}"
                )
                perf_out = subprocess.check_output(
                    ["powershell", "-NoProfile", "-Command", ps_perf],
                    encoding="utf-8", timeout=10, **_kw,
                )
                perf_data = _json.loads(perf_out) if perf_out.strip() else []
                if isinstance(perf_data, dict):
                    perf_data = [perf_data]
                for p in perf_data:
                    idx = p.get("i", 0)
                    load = p.get("load", 0.0)
                    if idx < len(gpus):
                        gpus[idx]["load_percent"] = float(load)
        except Exception:
            pass

    return {"gpus": gpus, "error": error}


def get_network_info() -> Dict[str, str]:
    return {
        "hostname": get_pc_name(),
        "ip": get_local_ip(),
        "mac": get_mac_address(),
    }


def get_system_snapshot() -> Dict[str, Any]:
    return {
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "disk": get_disk_info(),
        "gpu": get_gpu_info(),
        "ports": get_listening_ports(),
        "network": get_network_info(),
        "platform": platform.system(),
        "os_version": platform.version(),
    }
