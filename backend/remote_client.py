"""Клиент для удалённого управления процессами через HTTP API."""
from __future__ import annotations

import json
import urllib.request
from typing import Any, Dict, List

from .remote_process import API_PORT


def _call(host: str, port: int, path: str, data: bytes | None = None, timeout: float = 3.0) -> Dict[str, Any]:
    """Универсальный вызов HTTP API удалённого ПК."""
    url = f"http://{host}:{port}{path}"
    try:
        r = urllib.request.urlopen(url, data=data, timeout=timeout)
        return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"ok": False, "message": str(e)}


def fetch_processes(host: str, port: int = API_PORT, timeout: float = 3.0) -> Dict[str, Any]:
    """Запросить список процессов с удалённого ПК."""
    result = _call(host, port, "/processes", timeout=timeout)
    if "processes" not in result:
        result["processes"] = []
    return result


def kill_process(host: str, pid: int, port: int = API_PORT, timeout: float = 3.0) -> Dict[str, Any]:
    """Убить процесс на удалённом ПК."""
    data = json.dumps({"pid": pid}).encode("utf-8")
    return _call(host, port, "/kill", data=data, timeout=timeout)


def fetch_snapshot(host: str, port: int = API_PORT, timeout: float = 3.0) -> Dict[str, Any]:
    """Запросить снимок системы (CPU, RAM, GPU) с удалённого ПК."""
    return _call(host, port, "/snapshot", timeout=timeout)
