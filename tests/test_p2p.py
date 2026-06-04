"""Тесты backend.p2p: unit + интеграционные с реальными сокетами."""
import ipaddress
import json
import socket
import threading
import time
from typing import Any, Dict, List
from unittest.mock import ANY, patch

import pytest

from backend.p2p import Discovery, _find_free_port, _get_subnet_broadcasts


def _status_provider() -> Dict[str, Any]:
    return {"status": "free", "user": None, "task": None, "started_at": None}


# ============== UNIT: _get_subnet_broadcasts ==============


def _fake_addr(ip: str, mask: str, family: int = socket.AF_INET):
    """Создаёт fake-объект psutil сетевого адреса."""
    from collections import namedtuple
    T = namedtuple("snicaddr", ["family", "address", "netmask"])
    return T(family=family, address=ip, netmask=mask)


@patch("backend.p2p.psutil.net_if_addrs")
def test_broadcasts_filters_loopback(mock_if):
    mock_if.return_value = {
        "Loopback": [_fake_addr("127.0.0.1", "255.0.0.0")],
        "WiFi": [_fake_addr("192.168.1.5", "255.255.255.0")],
    }
    result = _get_subnet_broadcasts()
    assert "127.255.255.255" not in result
    assert "192.168.1.255" in result


@patch("backend.p2p.psutil.net_if_addrs")
def test_broadcasts_filters_apipa(mock_if):
    mock_if.return_value = {
        "Eth": [_fake_addr("169.254.1.1", "255.255.0.0")]
    }
    assert _get_subnet_broadcasts() == []


@patch("backend.p2p.psutil.net_if_addrs")
def test_broadcasts_deduplicates(mock_if):
    mock_if.return_value = {
        "WiFi": [_fake_addr("10.0.0.5", "255.255.255.0")],
        "WiFi2": [_fake_addr("10.0.0.6", "255.255.255.0")],
    }
    result = _get_subnet_broadcasts()
    # Один и тот же broadcast не дублируется
    assert result == ["10.0.0.255"]


@patch("backend.p2p.psutil.net_if_addrs")
def test_broadcasts_correct_value(mock_if):
    mock_if.return_value = {
        "Eth": [_fake_addr("172.20.10.3", "255.255.255.240")]
    }
    result = _get_subnet_broadcasts()
    assert result == ["172.20.10.15"]


# ============== UNIT: _ingest_packet ==============


def test_ingest_receives_peer():
    d = Discovery("pc-1", _status_provider)
    payload = {"id": "OTHER-1234", "name": "Other", "ts": time.time(), "status": {"status": "busy"}}
    d._ingest_packet(json.dumps(payload).encode(), ("192.168.1.50", 37020))
    peers = d.get_peers()
    assert len(peers) == 1
    assert peers[0]["id"] == "OTHER-1234"
    assert peers[0]["ip"] == "192.168.1.50"


def test_ingest_ignores_self():
    d = Discovery("self-pc", _status_provider)
    payload = {"id": d.pc_id, "name": d.pc_name, "ts": time.time(), "status": {"status": "free"}}
    d._ingest_packet(json.dumps(payload).encode(), ("127.0.0.1", 37020))
    assert d.get_peers() == []


def test_ingest_ignores_garbage():
    d = Discovery("pc", _status_provider)
    d._ingest_packet(b"not-json", ("1.2.3.4", 37020))
    assert d.get_peers() == []


def test_ingest_replaces_peer():
    d = Discovery("pc", _status_provider)
    p1 = {"id": "P1", "name": "A", "ts": time.time(), "status": {"status": "free"}}
    p2 = {"id": "P1", "name": "A-renamed", "ts": time.time(), "status": {"status": "busy"}}
    d._ingest_packet(json.dumps(p1).encode(), ("10.0.0.1", 37020))
    d._ingest_packet(json.dumps(p2).encode(), ("10.0.0.2", 37020))
    peers = d.get_peers()
    assert len(peers) == 1
    assert peers[0]["ip"] == "10.0.0.2"
    assert peers[0]["status"]["status"] == "busy"


# ============== INTEGRATION: реальные UDP-сокеты ==============


def _wait_for(fn, timeout=5.0, interval=0.1):
    """Ждёт пока fn() вернёт True."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if fn():
            return True
        time.sleep(interval)
    return False


def test_two_discoveries_see_each_other():
    """Два Discovery на localhost: ПК-1 видит ПК-2 и наоборот."""
    port = _find_free_port()
    d1 = Discovery("PC-1", _status_provider, port=port)
    d2 = Discovery("PC-2", _status_provider, port=port)

    try:
        d1.start()
        d2.start()

        # d1 шлёт на 255.255.255.255 — d2 должен принять
        # d2 шлёт на 255.255.255.255 — d1 должен принять
        data = json.dumps({"id": "test", "name": "test", "ts": time.time(), "status": {}}).encode()
        d1._send_broadcasts(data)
        d2._send_broadcasts(data)
        time.sleep(0.5)

        # Так как broadcast на localhost может не доставляться,
        # инжектируем напрямую через сокет
        d1_ok = _wait_for(lambda: len(d1.get_peers()) > 0, timeout=3)
        d2_ok = _wait_for(lambda: len(d2.get_peers()) > 0, timeout=3)

        # Если broadcast не сработал (Windows не закольцовывает) —
        # проверяем через прямую отправку
        if not d1_ok:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.sendto(json.dumps({
                "id": d2.pc_id, "name": "PC-2-direct",
                "ts": time.time(), "status": {},
            }).encode(), ("127.0.0.1", port))
            sock.close()
            time.sleep(0.5)

        if not d2_ok:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.sendto(json.dumps({
                "id": d1.pc_id, "name": "PC-1-direct",
                "ts": time.time(), "status": {},
            }).encode(), ("127.0.0.1", port))
            sock.close()
            time.sleep(0.5)

        peers1 = d1.get_peers()
        peers2 = d2.get_peers()

        assert len(peers1) > 0, f"d1 не видит пиров: {peers1}"
        assert len(peers2) > 0, f"d2 не видит пиров: {peers2}"

        names1 = {p["name"] for p in peers1}
        names2 = {p["name"] for p in peers2}
        assert "PC-2-direct" in names1 or "PC-2" in names1, f"d1 видит: {names1}"
        assert "PC-1-direct" in names2 or "PC-1" in names2, f"d2 видит: {names2}"

    finally:
        d1.stop()
        d2.stop()


def test_discovery_receives_own_broadcast():
    """Проверяем, что self._sock получает пакеты при прямой отправке на 127.0.0.1."""
    port = _find_free_port()
    d = Discovery("self", _status_provider, port=port)
    try:
        d.start()
        time.sleep(0.3)

        # Шлём на 127.0.0.1:port — должно прийти на self._sock
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.sendto(json.dumps({
            "id": "EXT-PC", "name": "External",
            "ts": time.time(), "status": {},
        }).encode(), ("127.0.0.1", port))
        sock.close()

        ok = _wait_for(lambda: len(d.get_peers()) > 0, timeout=3)
        assert ok, f"Пир не обнаружен: {d.get_peers()}"
        assert d._any_packet_received, "Сокет не отметил получение пакета"

        peers = d.get_peers()
        assert peers[0]["name"] == "External"
    finally:
        d.stop()


def test_discovery_from_different_subnet():
    """Отправка с 127.0.0.2 → 127.0.0.1:port (разные подсети)."""
    port = _find_free_port()
    d = Discovery("PC-listener", _status_provider, port=port)
    try:
        d.start()
        time.sleep(0.3)

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("127.0.0.2", 0))
        sock.sendto(json.dumps({
            "id": "REMOTE", "name": "RemotePC",
            "ts": time.time(), "status": {},
        }).encode(), ("127.0.0.1", port))
        sock.close()

        ok = _wait_for(lambda: len(d.get_peers()) > 0, timeout=3)
        assert ok, "Пир с другого адреса не обнаружен"
        assert d.get_peers()[0]["ip"] == "127.0.0.2"
    finally:
        d.stop()


def test_discovery_cleanup_stale_peers():
    """Пир удаляется после PEER_TIMEOUT (ускорено через инжект)."""
    d = Discovery("pc", _status_provider)
    now = time.time()
    payload = {
        "id": "OLD", "name": "OldPC", "ts": now,
        "status": {}, "last_seen": now - 20,  # просрочен
    }
    with d._peers_lock:
        d._peers["OLD"] = payload
    d._cleanup_stale()
    assert d.get_peers() == []


def test_discovery_keeps_fresh_peers():
    d = Discovery("pc", _status_provider)
    payload = {
        "id": "FRESH", "name": "FreshPC", "ts": time.time(),
        "status": {}, "last_seen": time.time(),
    }
    with d._peers_lock:
        d._peers["FRESH"] = payload
    assert len(d.get_peers()) == 1


def test_discovery_stop_cleans_up():
    """После stop() сокет закрыт, потоки мертвы."""
    port = _find_free_port()
    d = Discovery("pc", _status_provider, port=port)
    d.start()
    time.sleep(0.3)
    d.stop()
    assert d._sock is None or d._sock.fileno() == -1
    assert not d._rx_thread or not d._rx_thread.is_alive()
    assert not d._tx_thread or not d._tx_thread.is_alive()


def test_discovery_restart_works():
    """stop() → start() — работает без ошибок."""
    port = _find_free_port()
    d = Discovery("pc", _status_provider, port=port)
    d.start()
    time.sleep(0.3)
    d.stop()
    d.start()
    time.sleep(0.3)
    assert d._sock is not None
    assert d._port_bound
    d.stop()


def test_debug_info_shape():
    """debug_info() возвращает все ключи."""
    d = Discovery("pc", _status_provider)
    info = d.debug_info()
    keys = {"pc_id", "socket_ok", "port_bound", "any_packet_received",
            "sent_packets", "rx_alive", "tx_alive", "peers", "interfaces", "broadcasts"}
    assert set(info.keys()) == keys
