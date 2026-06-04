"""Тесты backend.auth: хэширование, регистрация, вход."""
import hashlib

import pytest

from backend.auth import (
    hash_password,
    verify_password,
    validate_username,
    validate_password,
    register_user,
    login_user,
)
from backend.settings import Settings


def test_hash_password_is_sha256_hex():
    h = hash_password("hello")
    assert h == hashlib.sha256(b"hello").hexdigest()
    assert len(h) == 64
    assert all(c in "0123456789abcdef" for c in h)


def test_hash_password_rejects_none():
    with pytest.raises(ValueError):
        hash_password(None)


def test_verify_password():
    h = hash_password("secret")
    assert verify_password("secret", h) is True
    assert verify_password("wrong", h) is False
    assert verify_password("secret", "") is False
    assert verify_password("secret", None) is False


@pytest.mark.parametrize("name,ok", [
    ("alice", True),
    ("user_1", True),
    ("a.b-c", True),
    ("ab", False),                # слишком короткий
    ("x" * 33, False),            # слишком длинный
    ("имя", False),               # не-ASCII
    ("user 1", False),            # пробел
    ("", False),
])
def test_validate_username(name, ok):
    valid, _ = validate_username(name)
    assert valid is ok


@pytest.mark.parametrize("pwd,ok", [
    ("abcd", True),
    ("x" * 100, True),
    ("abc", False),
    ("", False),
])
def test_validate_password(pwd, ok):
    valid, _ = validate_password(pwd)
    assert valid is ok


def test_register_and_login(tmp_data_dir):
    s = Settings()
    assert s.has_user is False

    ok, msg = register_user(s, "alice", "pa55word")
    assert ok is True, msg
    assert s.has_user is True
    assert s.username == "alice"
    assert s.password_hash == hash_password("pa55word")

    # повторная регистрация запрещена
    ok2, msg2 = register_user(s, "bob", "another")
    assert ok2 is False
    assert "уже" in msg2.lower() or "невозможен" in msg2.lower()

    # логин
    ok, msg = login_user(s, "pa55word")
    assert ok is True
    ok, msg = login_user(s, "wrong")
    assert ok is False


def test_login_without_registration(tmp_data_dir):
    s = Settings()
    ok, msg = login_user(s, "anything")
    assert ok is False
    assert "зарегистрируйтесь" in msg.lower() or "register" in msg.lower()
