"""Общие фикстуры."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture()
def tmp_data_dir(tmp_path, monkeypatch):
    """Подменяет корень приложения на tmp_path.

    get_app_root() → tmp_path
    → get_settings_path() → tmp_path/settings.ini
    → get_data_dir()      → tmp_path/data/
    """
    from backend import settings as settings_mod

    monkeypatch.setattr(settings_mod, "get_app_root", lambda: tmp_path)
    return tmp_path
