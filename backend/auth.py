"""SHA256-хэширование пароля и логика регистрации/входа."""
from __future__ import annotations

import hashlib
import re
from typing import Tuple

from .settings import Settings


USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.\-]{3,32}$")
MIN_PASSWORD_LEN = 4


def hash_password(password: str) -> str:
    """Возвращает SHA256-хэш пароля в hex-формате."""
    if password is None:
        raise ValueError("Пароль не может быть пустым")
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    if not password_hash:
        return False
    return hash_password(password) == password_hash


def validate_username(username: str) -> Tuple[bool, str]:
    if not username:
        return False, "Имя пользователя не указано"
    if not USERNAME_PATTERN.match(username):
        return False, "Имя пользователя: 3-32 символа, только буквы/цифры/_.-"
    return True, ""


def validate_password(password: str) -> Tuple[bool, str]:
    if not password:
        return False, "Пароль не указан"
    if len(password) < MIN_PASSWORD_LEN:
        return False, f"Пароль должен быть не короче {MIN_PASSWORD_LEN} символов"
    return True, ""


def register_user(settings: Settings, username: str, password: str) -> Tuple[bool, str]:
    """Регистрирует пользователя. Если уже есть — возвращает ошибку."""
    if settings.has_user:
        return False, "Пользователь уже зарегистрирован. Сброс пароля невозможен."

    ok, msg = validate_username(username)
    if not ok:
        return False, msg
    ok, msg = validate_password(password)
    if not ok:
        return False, msg

    settings.set_user(username, hash_password(password))
    return True, "Регистрация выполнена"


def login_user(settings: Settings, password: str) -> Tuple[bool, str]:
    """Проверяет введённый пароль против сохранённого хэша."""
    if not settings.has_user:
        return False, "Сначала зарегистрируйтесь"
    if verify_password(password, settings.password_hash):
        return True, f"Добро пожаловать, {settings.username}"
    return False, "Неверный пароль"
