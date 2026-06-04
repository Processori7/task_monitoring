"""Тесты backend.remote_process: HTTP-сервер и клиент."""
import json
from http.server import HTTPServer
from unittest.mock import MagicMock, patch

import pytest

from backend.remote_process import RemoteProcessServer, _get_process_list, _kill_process
from backend.remote_client import fetch_processes, kill_process


def test_get_process_list_returns_list():
    procs = _get_process_list()
    assert isinstance(procs, list)
    if procs:
        p = procs[0]
        assert "pid" in p
        assert "name" in p
        assert "cpu_percent" in p
        assert "memory_percent" in p


def test_get_process_list_sorted_by_cpu():
    procs = _get_process_list()
    for i in range(len(procs) - 1):
        assert procs[i]["cpu_percent"] >= procs[i + 1]["cpu_percent"]


def test_kill_nonexistent_pid():
    result = _kill_process(-9999999)
    assert result["ok"] is False
    assert result["message"]


def test_server_start_stop():
    server = RemoteProcessServer(port=0)
    server.start()
    assert server._server is not None
    assert server._thread is not None
    server.stop()


def test_server_accepts_request():
    # поднимаем сервер на случайном порту
    import socket
    s = socket.socket()
    s.bind(("", 0))
    port = s.getsockname()[1]
    s.close()

    server = RemoteProcessServer(port=port)
    server.start()
    server.wait_ready(timeout=3)

    import urllib.request
    r = urllib.request.urlopen(f"http://127.0.0.1:{port}/processes", timeout=3)
    data = json.loads(r.read().decode("utf-8"))
    assert data["ok"] is True
    assert "processes" in data
    assert isinstance(data["processes"], list)

    server.stop()


def test_fetch_processes_via_client():
    import socket
    s = socket.socket()
    s.bind(("", 0))
    port = s.getsockname()[1]
    s.close()

    server = RemoteProcessServer(port=port)
    server.start()
    server.wait_ready()

    result = fetch_processes("127.0.0.1", port=port)
    assert result["ok"] is True
    assert len(result["processes"]) > 0

    result = fetch_processes("127.0.0.1", port=1, timeout=1)
    assert result["ok"] is False

    server.stop()


def test_kill_via_client():
    import socket
    s = socket.socket()
    s.bind(("", 0))
    port = s.getsockname()[1]
    s.close()

    server = RemoteProcessServer(port=port)
    server.start()
    server.wait_ready()

    result = kill_process("127.0.0.1", -9999999, port=port)
    assert result["ok"] is False

    server.stop()
