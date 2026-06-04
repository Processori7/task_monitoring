"""P2P обнаружение ПК в локальной сети по UDP-бродкасту."""
from __future__ import annotations

import ipaddress
import json
import socket
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

import psutil

BROADCAST_PORT = 37020
BROADCAST_INTERVAL = 5.0
PEER_TIMEOUT = 15.0

_FALLBACK_BC = [
    "255.255.255.255",
    "192.168.1.255",
    "192.168.0.255",
]


def _get_subnet_broadcasts() -> List[str]:
    """Вычисляет broadcast-адрес для каждого НЕ-APIPA интерфейса."""
    addrs: List[str] = []
    for name, ifaces in psutil.net_if_addrs().items():
        for a in ifaces:
            if a.family != socket.AF_INET:
                continue
            ip = a.address or ""
            mask = a.netmask or ""
            if not ip or not mask:
                continue
            if ip.startswith("127.") or ip.startswith("169.254."):
                continue
            try:
                net = ipaddress.IPv4Network(f"{ip}/{mask}", strict=False)
                bc = str(net.broadcast_address)
                if bc not in addrs:
                    addrs.append(bc)
            except Exception:
                pass
    return addrs


def _find_free_port() -> int:
    """Возвращает свободный UDP-порт."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Discovery:
    """Слушает и рассылает статус ПК в локальной сети.

    ОДИН сокет на 0.0.0.0, шлёт на все возможные broadcast-адреса.
    """

    def __init__(
        self,
        pc_name: str,
        status_provider: Callable[[], Dict[str, Any]],
        port: int = BROADCAST_PORT,
    ) -> None:
        self.pc_name = pc_name
        self.pc_id = f"{pc_name}-{uuid.getnode()}"
        self.port = port
        self._status_provider = status_provider
        self._peers: Dict[str, Dict[str, Any]] = {}
        self._peers_lock = threading.RLock()
        self._stop = threading.Event()
        self._rx_thread: Optional[threading.Thread] = None
        self._tx_thread: Optional[threading.Thread] = None
        self._sock: Optional[socket.socket] = None
        self._port_bound = False
        self._any_packet_received = False
        self._sent_packets = 0

    def start(self) -> None:
        if self._rx_thread and self._rx_thread.is_alive():
            return
        self._stop.clear()

        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            self._sock.bind(("", self.port))
            self._port_bound = True
        except OSError:
            self._port_bound = False
        self._sock.settimeout(1.0)

        self._rx_thread = threading.Thread(target=self._rx_loop, daemon=True, name="discovery-rx")
        self._tx_thread = threading.Thread(target=self._tx_loop, daemon=True, name="discovery-tx")
        self._rx_thread.start()
        self._tx_thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        for t in (self._rx_thread, self._tx_thread):
            if t and t.is_alive():
                t.join(timeout=2)

    # ---------- TX ----------
    def _tx_loop(self) -> None:
        while not self._stop.is_set():
            try:
                data = self._build_payload()
                self._send_broadcasts(data)
            except Exception:
                pass
            self._stop.wait(BROADCAST_INTERVAL)

    def _build_payload(self) -> bytes:
        """Собирает JSON с LAN-адресом отправителя."""
        payload = {
            "id": self.pc_id,
            "name": self.pc_name,
            "ts": time.time(),
            "status": self._status_provider(),
        }
        # Кладём реальный LAN IP, чтобы получатель знал, куда отвечать
        from backend.compat import get_lan_ip  # local import
        lan_ip = get_lan_ip()
        if lan_ip:
            payload["lan_ip"] = lan_ip
        return json.dumps(payload).encode("utf-8")

    def _send_broadcasts(self, data: bytes) -> None:
        """Шлёт через self._sock на все broadcast-адреса."""
        if not self._sock:
            return
        seen = set()
        for bc in _get_subnet_broadcasts() + _FALLBACK_BC:
            if bc in seen:
                continue
            seen.add(bc)
            try:
                self._sock.sendto(data, (bc, self.port))
                self._sent_packets += 1
            except OSError:
                pass

    # ---------- RX ----------
    def _rx_loop(self) -> None:
        last_cleanup = 0.0
        while not self._stop.is_set():
            try:
                if self._sock:
                    data, addr = self._sock.recvfrom(4096)
                    self._any_packet_received = True
                    self._ingest_packet(data, addr)
            except socket.timeout:
                pass
            except OSError:
                continue
            now = time.time()
            if now - last_cleanup >= 5.0:
                self._cleanup_stale()
                last_cleanup = now

    def _ingest_packet(self, data: bytes, addr: tuple) -> None:
        try:
            payload = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return
        if payload.get("id") == self.pc_id:
            return
        # Используем lan_ip из payload если есть, иначе source address
        payload["ip"] = payload.pop("lan_ip", addr[0])
        payload["last_seen"] = time.time()
        with self._peers_lock:
            self._peers[payload["id"]] = payload

    def _cleanup_stale(self) -> None:
        cutoff = time.time() - PEER_TIMEOUT
        with self._peers_lock:
            stale = [k for k, v in self._peers.items() if v.get("last_seen", 0) < cutoff]
            for k in stale:
                self._peers.pop(k, None)

    # ---------- API ----------
    def get_peers(self) -> List[Dict[str, Any]]:
        self._cleanup_stale()
        with self._peers_lock:
            peers = list(self._peers.values())
        peers.sort(key=lambda p: p.get("name", ""))
        return peers

    def debug_info(self) -> Dict[str, Any]:
        ifaces = []
        for name, addrs in psutil.net_if_addrs().items():
            for a in addrs:
                if a.family == socket.AF_INET:
                    ifaces.append({"name": name, "ip": a.address, "netmask": a.netmask})
        broadcasts = _get_subnet_broadcasts()
        return {
            "pc_id": self.pc_id,
            "socket_ok": self._sock is not None,
            "port_bound": self._port_bound,
            "any_packet_received": self._any_packet_received,
            "sent_packets": self._sent_packets,
            "rx_alive": self._rx_thread is not None and self._rx_thread.is_alive(),
            "tx_alive": self._tx_thread is not None and self._tx_thread.is_alive(),
            "peers": self.get_peers(),
            "interfaces": ifaces,
            "broadcasts": broadcasts,
        }
