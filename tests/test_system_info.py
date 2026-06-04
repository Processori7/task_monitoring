"""Тесты backend.system_info: smoke-тесты (psutil может быть не установлен — мокаем)."""
import sys
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture()
def mock_psutil(monkeypatch):
    """Подменяем psutil на MagicMock."""
    import backend.system_info as si
    fake = MagicMock()
    fake.cpu_percent.return_value = 12.5
    fake.cpu_count.side_effect = [4, 8]
    fake.cpu_freq.return_value.current = 2400.0
    fake.virtual_memory.return_value = MagicMock(total=16*1024**3, used=4*1024**3, percent=25.0, available=12*1024**3)
    fake.disk_partitions.return_value = []
    fake.net_connections.return_value = []
    # monkeypatch уже загруженный psutil в модуле system_info
    monkeypatch.setattr(si, "psutil", fake)
    yield fake


def test_cpu_info_shape(mock_psutil):
    from backend.system_info import get_cpu_info
    info = get_cpu_info()
    assert info["percent"] == 12.5
    assert info["cores_physical"] == 4
    assert info["cores_logical"] == 8
    assert info["frequency_mhz"] == 2400.0


def test_memory_info_shape(mock_psutil):
    from backend.system_info import get_memory_info
    info = get_memory_info()
    assert info["percent"] == 25.0
    assert info["total"] == 16*1024**3


def test_listening_ports_empty(mock_psutil):
    from backend.system_info import get_listening_ports
    assert get_listening_ports() == []


def test_listening_ports_filters(mock_psutil):
    conn_listen = MagicMock(status="LISTEN", laddr=MagicMock(ip="0.0.0.0", port=80), pid=1234)
    conn_estab = MagicMock(status="ESTABLISHED", laddr=MagicMock(ip="1.2.3.4", port=443), pid=1)
    conn_none = MagicMock(status="LISTEN", laddr=None, pid=None)
    mock_psutil.net_connections.return_value = [conn_listen, conn_estab, conn_none]
    mock_psutil.CONN_LISTEN = "LISTEN"

    # подменяем socket.getservbyport
    import backend.system_info as si
    # гарантируем, что модуль использует именно наш mock
    si.psutil = mock_psutil
    si.socket.getservbyport = lambda p: "http" if p == 80 else "unknown"
    si.psutil.Process = MagicMock(return_value=MagicMock(name="nginx"))
    si.psutil.NoSuchProcess = Exception
    si.psutil.AccessDenied = Exception

    ports = si.get_listening_ports()
    assert len(ports) == 1
    assert ports[0]["port"] == 80
    assert ports[0]["service"] == "http"


def test_gpu_nvidia_smi(monkeypatch):
    """nvidia-smi парсится корректно."""
    monkeypatch.setattr("subprocess.check_output", lambda *a, **kw: "0, NVIDIA GeForce RTX 3080, 10240, 45.2\n1, NVIDIA GeForce RTX 3060, 6144, 12.8\n")
    from backend.system_info import get_gpu_info
    info = get_gpu_info()
    assert len(info["gpus"]) == 2
    assert info["gpus"][0]["name"] == "NVIDIA GeForce RTX 3080"
    assert info["gpus"][0]["memory_mb"] == 10240
    assert info["gpus"][0]["load_percent"] == 45.2
    assert info["gpus"][1]["name"] == "NVIDIA GeForce RTX 3060"
    assert info["gpus"][1]["load_percent"] == 12.8


def test_gpu_empty_when_nvidia_smi_not_found(monkeypatch):
    """Если nvidia-smi не найден и это не Windows — пустой результат."""
    monkeypatch.setattr("subprocess.check_output", MagicMock(side_effect=FileNotFoundError()))
    monkeypatch.setattr("sys.platform", "linux")
    from backend.system_info import get_gpu_info
    info = get_gpu_info()
    assert info["gpus"] == []
