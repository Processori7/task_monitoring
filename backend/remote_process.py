"""HTTP-сервер для удалённого управления процессами и получения информации о системе.

Запускается на порту 37021, отвечает JSON. Без авторизации —
только для доверенной LAN.
"""
from __future__ import annotations

import json
import os
import platform

from .system_info import get_system_snapshot
import signal
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List

import psutil


API_PORT = 37021


def _get_process_list() -> List[Dict[str, Any]]:
    procs: List[Dict[str, Any]] = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "username", "create_time"]):
        try:
            info = p.info
            procs.append({
                "pid": info["pid"],
                "name": info["name"] or "",
                "cpu_percent": round(info["cpu_percent"] or 0.0, 1),
                "memory_percent": round(info["memory_percent"] or 0.0, 1),
                "username": info["username"] or "",
                "started": int(info["create_time"]) if info["create_time"] else 0,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda x: (x["cpu_percent"], x["memory_percent"]), reverse=True)
    return procs


def _kill_process(pid: int) -> Dict[str, Any]:
    try:
        p = psutil.Process(pid)
        name = p.name()
        if platform.system() == "Windows":
            p.terminate()
        else:
            p.terminate()
        return {"ok": True, "pid": pid, "name": name, "message": f"PID {pid} ({name}) завершён"}
    except psutil.NoSuchProcess:
        return {"ok": False, "pid": pid, "message": "Процесс не найден"}
    except psutil.AccessDenied:
        return {"ok": False, "pid": pid, "message": "Недостаточно прав"}
    except Exception as e:
        return {"ok": False, "pid": pid, "message": str(e)}


class _Handler(BaseHTTPRequestHandler):
    """Обработчик HTTP-запросов для управления процессами."""

    # silence stderr log
    def log_message(self, format, *args):
        pass

    def _json(self, data: Any, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/processes":
            # не используем psutil.cpu_percent с интервалом — используем 0.1s для быстроты
            for _ in range(2):
                psutil.cpu_percent(interval=0.05)
            self._json({"ok": True, "processes": _get_process_list()})
        elif self.path == "/snapshot":
            self._json({"ok": True, "snapshot": get_system_snapshot()})
        else:
            self._json({"ok": False, "message": "Not found"}, 404)

    def do_POST(self) -> None:
        if self.path == "/kill":
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw)
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._json({"ok": False, "message": "Invalid JSON"}, 400)
                return
            pid = data.get("pid")
            if not isinstance(pid, int):
                self._json({"ok": False, "message": "pid required"}, 400)
                return
            result = _kill_process(pid)
            self._json(result, 200 if result["ok"] else 403)
        else:
            self._json({"ok": False, "message": "Not found"}, 404)

    do_PUT = do_POST


class RemoteProcessServer:
    """Фоновый HTTP-сервер для удалённого управления процессами."""

    def __init__(self, port: int = API_PORT) -> None:
        self.port = port
        self._server: HTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._server = HTTPServer(("0.0.0.0", self.port), _Handler)
        self._server.timeout = 1.0
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True, name="process-api")
        self._thread.start()

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def wait_ready(self, timeout: float = 2.0) -> None:
        import time
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            s = socket.socket()
            try:
                s.settimeout(0.1)
                s.connect(("127.0.0.1", self.port))
                s.close()
                return
            except (OSError, ConnectionRefusedError):
                s.close()
                time.sleep(0.1)
