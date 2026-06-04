"""Тесты backend.ssh_ftp: проверка запуска внешних команд (моки)."""
import sys
from unittest.mock import MagicMock, patch

import pytest

from backend import ssh_ftp


def test_is_openssh_installed_windows_via_service(monkeypatch):
    monkeypatch.setattr(ssh_ftp, "OS_NAME", "windows")
    with patch.object(ssh_ftp, "_run", return_value={"ok": True, "stdout": "Running", "stderr": ""}) as m:
        assert ssh_ftp.is_openssh_installed() is True
        assert m.called


def test_is_openssh_installed_linux_via_which(monkeypatch):
    monkeypatch.setattr(ssh_ftp, "OS_NAME", "linux")
    monkeypatch.setattr(ssh_ftp.shutil, "which", lambda x: "/usr/sbin/sshd" if x == "sshd" else None)
    assert ssh_ftp.is_openssh_installed() is True


def test_install_openssh_uses_apt(monkeypatch):
    # OS_NAME зафиксирован в момент импорта модуля, патчим его напрямую
    monkeypatch.setattr(ssh_ftp, "OS_NAME", "linux")
    monkeypatch.setattr(ssh_ftp.shutil, "which", lambda x: "/usr/bin/apt" if x == "apt" else None)
    called = {}
    def fake_run(cmd, shell=False):
        called["cmd"] = cmd
        return {"ok": True, "stdout": "", "stderr": ""}
    monkeypatch.setattr(ssh_ftp, "_run", fake_run)
    res = ssh_ftp.install_openssh()
    assert res["ok"] is True
    assert "apt-get" in called["cmd"]


def test_ensure_ssh_already_installed(monkeypatch):
    monkeypatch.setattr(ssh_ftp, "is_openssh_installed", lambda: True)
    monkeypatch.setattr(ssh_ftp, "start_ssh_service", lambda: {"ok": True, "stdout": "", "stderr": ""})
    monkeypatch.setattr(ssh_ftp, "set_user_password", lambda p: True)
    info = ssh_ftp.ensure_ssh("p")
    assert info["installed"] is True
    assert info["started"] is True
    assert info["password_set"] is True
