"""Тесты backend.settings: чтение/запись, дефолты, обновление."""
from backend.settings import Settings, get_data_dir


def test_defaults_created(tmp_data_dir):
    s = Settings()
    assert s.theme == "dark"
    assert s.ssh_password == "LAB209!"
    assert s.has_user is False
    assert s.pc_name
    assert s.pc_ip
    assert s.pc_mac


def test_persistence(tmp_data_dir):
    s1 = Settings()
    s1.set_user("bob", "abc123hash")
    s1.set_theme("light")
    s1.set_ssh_password("newpass")

    # новый инстанс читает с диска
    s2 = Settings()
    assert s2.username == "bob"
    assert s2.password_hash == "abc123hash"
    assert s2.theme == "light"
    assert s2.ssh_password == "newpass"


def test_mac_format():
    mac = Settings().pc_mac
    parts = mac.split(":")
    assert len(parts) == 6
    for p in parts:
        assert len(p) == 2
        int(p, 16)
