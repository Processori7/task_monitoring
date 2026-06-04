"""Monitoring_system — точка входа (Python EEL + pywebview)."""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

import eel

# ── Single instance guard ──────────────────────────────────────────────
_SINGLE_MUTEX_NAME = "Global\\MonitoringSystem-37020"
_single_mutex_handle = None


def _acquire_single_instance() -> None:
    """Обеспечивает единственный экземпляр приложения через named mutex."""
    global _single_mutex_handle
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        _single_mutex_handle = kernel32.CreateMutexW(None, True, _SINGLE_MUTEX_NAME)
        err = kernel32.GetLastError()
        if err == 183:  # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(_single_mutex_handle)
            _single_mutex_handle = None
            _show_error_box(
                "Monitoring System",
                "Приложение уже запущено.\n"
                "Можно запустить только один экземпляр.",
            )
            sys.exit(0)
    except Exception:
        pass  # не-Windows или нет ctypes — пропускаем


def _release_single_instance() -> None:
    global _single_mutex_handle
    if _single_mutex_handle is not None:
        try:
            import ctypes
            ctypes.windll.kernel32.CloseHandle(_single_mutex_handle)
        except Exception:
            pass
        _single_mutex_handle = None

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from backend.auth import register_user, login_user
from backend.settings import Settings, get_local_ip, get_local_ips
from backend.system_info import get_system_snapshot
from backend.tasks import TaskManager
from backend.ssh_ftp import (
    is_openssh_installed,
    install_openssh,
    start_ssh_service,
    open_ftp_client,
    open_ssh_client,
    ftp_list,
    ftp_mkdir,
    ftp_delete,
    ftp_rmdir,
    ftp_rename,
    ftp_download,
    ftp_upload,
)
from backend.p2p import Discovery
from backend.remote_process import RemoteProcessServer
from backend.remote_client import fetch_processes, kill_process, fetch_snapshot
from backend.tray import TrayController
from backend import autorun
from backend.compat import open_app_window

settings = Settings()
tasks = TaskManager()
discovery = Discovery(settings.pc_name, lambda: _broadcast_status())
proc_api = RemoteProcessServer()
tray: TrayController | None = None
_real_quit = False
_eel_port: int = 0


def _find_free_port() -> int:
    s = socket.socket()
    try:
        s.bind(("", 0))
        return s.getsockname()[1]
    finally:
        s.close()


def _broadcast_status() -> Dict[str, Any]:
    current = tasks.get_current()
    return {
        "status": tasks.status(),
        "user": current["user"] if current else None,
        "task": current["description"] if current else None,
        "started_at": current["started_at"] if current else None,
    }


def _get_url() -> str:
    return f"http://127.0.0.1:{_eel_port}/index.html"


# ============== EXPOSED FUNCTIONS ==============
@eel.expose
def js_is_registered() -> Dict[str, Any]:
    return {
        "registered": settings.has_user,
        "theme": settings.theme,
        "pc_name": settings.pc_name,
        "lang": settings.lang,
    }


@eel.expose
def js_register(username: str, password: str) -> Dict[str, Any]:
    ok, msg = register_user(settings, username, password)
    return {"ok": ok, "message": msg}


@eel.expose
def js_login(password: str) -> Dict[str, Any]:
    ok, msg = login_user(settings, password)
    return {"ok": ok, "message": msg, "username": settings.username if ok else ""}


@eel.expose
def js_get_current_user() -> str:
    return settings.username


@eel.expose
def js_get_snapshot() -> Dict[str, Any]:
    return get_system_snapshot()


@eel.expose
def js_get_self_status() -> Dict[str, Any]:
    current = tasks.get_current()
    return {
        "pc_name": settings.pc_name,
        "ip": get_local_ip(),
        "mac": settings.pc_mac,
        "local_ips": get_local_ips(),
        "status": tasks.status(),
        "current_task": current,
    }


@eel.expose
def js_start_task(description: str) -> Dict[str, Any]:
    task = tasks.start_task(settings.username, description)
    return {"ok": True, "task": task}


@eel.expose
def js_stop_task() -> Dict[str, Any]:
    finished = tasks.stop_task()
    return {"ok": True, "task": finished}


@eel.expose
def js_get_history(limit: int = 20) -> List[Dict[str, Any]]:
    return tasks.get_history(limit)


@eel.expose
def js_get_peers() -> List[Dict[str, Any]]:
    return discovery.get_peers()


@eel.expose
def js_debug_discovery() -> Dict[str, Any]:
    return discovery.debug_info()


@eel.expose
def js_set_theme(name: str) -> Dict[str, Any]:
    if name not in ("dark", "light"):
        return {"ok": False, "message": "Неизвестная тема"}
    settings.set_theme(name)
    return {"ok": True, "theme": name}


@eel.expose
def js_get_theme() -> str:
    return settings.theme


@eel.expose
def js_get_lang() -> str:
    return settings.lang


@eel.expose
def js_set_lang(name: str) -> Dict[str, Any]:
    if name not in ("ru", "en"):
        return {"ok": False, "message": "Unsupported language"}
    settings.set_lang(name)
    return {"ok": True, "lang": name}


@eel.expose
def js_check_ssh() -> Dict[str, Any]:
    return {"installed": is_openssh_installed()}


@eel.expose
def js_install_ssh() -> Dict[str, Any]:
    install = install_openssh()
    started = start_ssh_service() if is_openssh_installed() else {"ok": False, "stderr": "ssh не установлен"}
    return {
        "ok": install["ok"] or is_openssh_installed(),
        "install": install,
        "start": started,
    }


@eel.expose
def js_connect_ssh(host: str) -> Dict[str, Any]:
    if not host:
        return {"ok": False, "message": "Хост не указан"}
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    res = open_ssh_client(host, user)
    return {"ok": res.get("ok", False), "detail": res}


@eel.expose
def js_connect_ftp(host: str) -> Dict[str, Any]:
    if not host:
        return {"ok": False, "message": "Хост не указан"}
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    res = open_ftp_client(host, user, settings.ssh_password)
    return {"ok": res.get("ok", False), "detail": res}


@eel.expose
def js_ftp_list(host: str, path: str = "/") -> Dict[str, Any]:
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    return ftp_list(host, user, settings.ssh_password, path)


@eel.expose
def js_ftp_mkdir(host: str, path: str) -> Dict[str, Any]:
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    return ftp_mkdir(host, user, settings.ssh_password, path)


@eel.expose
def js_ftp_delete(host: str, path: str) -> Dict[str, Any]:
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    return ftp_delete(host, user, settings.ssh_password, path)


@eel.expose
def js_ftp_rmdir(host: str, path: str) -> Dict[str, Any]:
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    return ftp_rmdir(host, user, settings.ssh_password, path)


@eel.expose
def js_ftp_rename(host: str, old: str, new: str) -> Dict[str, Any]:
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    return ftp_rename(host, user, settings.ssh_password, old, new)


@eel.expose
def js_ftp_download(host: str, path: str) -> Dict[str, Any]:
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    return ftp_download(host, user, settings.ssh_password, path)


@eel.expose
def js_ftp_upload(host: str, remote_path: str, data_b64: str) -> Dict[str, Any]:
    user = settings.username or os.getenv("USERNAME") or os.getenv("USER") or "user"
    return ftp_upload(host, user, settings.ssh_password, remote_path, data_b64)


@eel.expose
def js_quit_app() -> None:
    """Выход из приложения (вызывается из UI)."""
    global _real_quit
    _real_quit = True
    _do_quit()


@eel.expose
def js_window_ready() -> None:
    if tray:
        tray.notify("Monitoring System", f"Окно открыто: {settings.pc_name}")


@eel.expose
def js_fetch_remote_processes(host: str) -> Dict[str, Any]:
    return fetch_processes(host)


@eel.expose
def js_kill_remote_process(host: str, pid: int) -> Dict[str, Any]:
    return kill_process(host, pid)


@eel.expose
def js_fetch_remote_snapshot(host: str) -> Dict[str, Any]:
    return fetch_snapshot(host)


@eel.expose
def js_get_autorun() -> Dict[str, Any]:
    return {"enabled": settings.autorun_enabled}


@eel.expose
def js_set_autorun(enabled: bool) -> Dict[str, Any]:
    settings.set_autorun(enabled)
    if enabled:
        ok = autorun.enable()
    else:
        ok = autorun.disable()
    return {"ok": ok, "enabled": autorun.is_enabled()}


# ============== lifecycle ==============
def _do_quit() -> None:
    """Полное завершение: стопит сервисы, закрывает браузер и выходит."""
    _shutdown()
    if tray:
        tray.stop()
    try:
        eel.close_window()
    except Exception:
        pass
    _release_single_instance()
    time.sleep(1.0)
    os._exit(0)


def _shutdown() -> None:
    try:
        proc_api.stop()
    except Exception:
        pass
    try:
        discovery.stop()
    except Exception:
        pass


def _run_fallback() -> None:
    """Запуск через EEL — Chrome app window."""
    global _eel_port

    _eel_port = _find_free_port()
    eel.init(str(ROOT / "web"))

    proc_api.start()
    discovery.start()

    global tray
    try:
        tray = TrayController(
            lambda: open_app_window(_get_url()),
            lambda: _do_quit(),
            app_name=f"Monitor — {settings.pc_name}",
        )
        tray.start()
    except Exception:
        tray = None

    # EEL открывает Chrome app window
    eel.start(
        "index.html",
        port=_eel_port,
        block=True,
        size=(1200, 760),
        close_callback=lambda route, ws: True,  # не выходим при закрытии окна (трей жив)
        shutdown_delay=0,
    )

    _do_quit()


def _show_error_box(title: str, message: str) -> None:
    """Показать MessageBox на Windows (для фатальных ошибок, когда нет консоли)."""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
    except Exception:
        pass


def main() -> None:
    _acquire_single_instance()
    try:
        _ensure_web_root()
        _run_fallback()
    except Exception as exc:
        _log_crash(exc)
        _show_error_box("Monitoring System — Ошибка", f"Не удалось запустить приложение.\n\n{exc}")


def _ensure_web_root() -> None:
    """При Nuitka __file__ указывает на temp, а web/ может лежать рядом с exe."""
    global ROOT
    # Сначала проверяем __file__ (dev-режим, nuitka-extract)
    if (ROOT / "web" / "index.html").is_file():
        return
    # Пробуем рядом с exe
    exe_root = Path(sys.argv[0]).resolve().parent
    if (exe_root / "web" / "index.html").is_file():
        ROOT = exe_root
        sys.path.insert(0, str(ROOT))
        return
    # fallback — ищем web/ в родительских папках
    for parent in [Path(".").resolve(), Path("..").resolve(), Path(__file__).resolve().parent]:
        if (parent / "web" / "index.html").is_file():
            ROOT = parent
            sys.path.insert(0, str(ROOT))
            return
    # Если ничего не нашли — ошибка
    raise FileNotFoundError(
        f"Папка web/ не найдена. Пробовали: {ROOT / 'web'}, {exe_root / 'web'}"
    )


def _log_crash(exc: BaseException) -> None:
    """Пишет ошибку в log.txt рядом с exe (для диагностики без консоли)."""
    import traceback
    log_path = Path(sys.argv[0]).resolve().parent / "log.txt"
    try:
        with log_path.open("a", encoding="utf-8") as fp:
            fp.write(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
            traceback.print_exception(type(exc), exc, exc.__traceback__, file=fp)
            fp.write("\n")
    except Exception:
        pass


def _global_excepthook(exc_type, exc_value, exc_traceback):
    """Глобальный обработчик неотловленных исключений."""
    _log_crash(exc_value)


if __name__ == "__main__":
    sys.excepthook = _global_excepthook
    try:
        main()
    except Exception as exc:
        _log_crash(exc)
    except BaseException as exc:
        _log_crash(exc)
        raise
