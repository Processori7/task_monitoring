"""Управление OpenSSH/FTP: проверка, установка, запуск."""
from __future__ import annotations

import base64
import ftplib
import io
import os
import platform
import shutil
import subprocess
from typing import Dict, Any

from .compat import subprocess_kwargs

OS_NAME = platform.system().lower()
_kw = subprocess_kwargs()


def _run(cmd: list, shell: bool = False, visible: bool = False) -> Dict[str, Any]:
    kw = {} if visible else _kw
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=180, shell=shell, **kw,
        )
        return {
            "ok": result.returncode == 0,
            "code": result.returncode,
            "stdout": (result.stdout or "").strip(),
            "stderr": (result.stderr or "").strip(),
        }
    except FileNotFoundError as e:
        return {"ok": False, "code": -1, "stdout": "", "stderr": str(e)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "code": -1, "stdout": "", "stderr": "timeout"}


# -------------------- SSH --------------------
def is_openssh_installed() -> bool:
    if OS_NAME == "windows":
        # На Windows проверяем наличие службы sshd
        r = _run(["powershell", "-NoProfile", "-Command",
                  "Get-Service sshd -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Status"])
        return r["ok"] and "running" in r["stdout"].lower() or "stopped" in r["stdout"].lower()
    # linux
    return shutil.which("sshd") is not None


def install_openssh() -> Dict[str, Any]:
    if OS_NAME == "windows":
        cmd = [
            "powershell", "-NoProfile", "-Command",
            "Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0"
        ]
        return _run(cmd)
    # linux
    if shutil.which("apt"):
        return _run(["sudo", "apt-get", "install", "-y", "openssh-server"])
    if shutil.which("dnf"):
        return _run(["sudo", "dnf", "install", "-y", "openssh-server"])
    if shutil.which("yum"):
        return _run(["sudo", "yum", "install", "-y", "openssh-server"])
    if shutil.which("pacman"):
        return _run(["sudo", "pacman", "-S", "--noconfirm", "openssh"])
    return {"ok": False, "code": -1, "stdout": "", "stderr": "Пакетный менеджер не найден"}


def start_ssh_service() -> Dict[str, Any]:
    if OS_NAME == "windows":
        return _run(["powershell", "-NoProfile", "-Command",
                     "Start-Service sshd; Set-Service -Name sshd -StartupType 'Automatic'"])
    if shutil.which("systemctl"):
        return _run(["sudo", "systemctl", "enable", "--now", "ssh"])
    return _run(["sudo", "service", "ssh", "start"])


def ensure_ssh(default_password: str) -> Dict[str, Any]:
    """Гарантирует, что OpenSSH установлен и запущен. Пароль пользователю выставляется отдельным шагом."""
    info: Dict[str, Any] = {"installed": is_openssh_installed(), "started": False}
    if not info["installed"]:
        install = install_openssh()
        info["install"] = install
        info["installed"] = install["ok"] or is_openssh_installed()
    if info["installed"]:
        info["started"] = start_ssh_service().get("ok", False)
    info["password_set"] = set_user_password(default_password)
    return info


# -------------------- USER PASSWORD --------------------
def set_user_password(password: str) -> bool:
    """Ставит пароль текущему пользователю ОС (для SSH-входа)."""
    if OS_NAME == "windows":
        user = _run(["powershell", "-NoProfile", "-Command", "$env:USERNAME"])["stdout"].strip()
        if not user:
            return False
        cmd = ["powershell", "-NoProfile", "-Command", f"Set-LocalUser -Name '{user}' -Password (ConvertTo-SecureString '{password}' -AsPlainText -Force)"]
        return _run(cmd).get("ok", False)
    user = _run(["whoami"])["stdout"].strip() or "root"
    proc = subprocess.Popen(["sudo", "chpasswd"], stdin=subprocess.PIPE, text=True, **_kw)
    proc.communicate(input=f"{user}:{password}\n")
    return proc.returncode == 0


# -------------------- FTP client (ftplib) --------------------
FTP_PORT = 21


def _ftp_connect(host: str, user: str, password: str, timeout: int = 10) -> ftplib.FTP:
    ftp = ftplib.FTP(host, timeout=timeout)
    ftp.encoding = "utf-8"
    ftp.login(user, password)
    return ftp


def ftp_list(host: str, user: str, password: str, path: str = "/") -> Dict[str, Any]:
    """Получить список файлов и папок в директории."""
    try:
        ftp = _ftp_connect(host, user, password)
        try:
            ftp.cwd(path)
            items: list[Dict[str, Any]] = []
            raw = []
            ftp.retrlines("LIST", raw.append)
            for line in raw:
                parsed = _parse_mlsd_line(line) if not line.startswith("total") else None
                if parsed:
                    items.append(parsed)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
        return {"ok": True, "items": items, "path": path}
    except ftplib.all_errors as e:
        return {"ok": False, "error": str(e)}


def _parse_mlsd_line(line: str) -> Dict[str, Any]:
    """Парсит строку LIST (Unix-формат) в словарь."""
    parts = line.split(None, 8)
    if len(parts) < 9:
        return {"name": line, "type": "-", "size": 0, "date": ""}
    perms = parts[0]
    is_dir = perms.startswith("d")
    size_str = parts[4]
    size = int(size_str) if size_str.isdigit() else 0
    month, day, year_or_time = parts[5], parts[6], parts[7]
    name = parts[8] if len(parts) > 8 else ""
    return {
        "name": name,
        "type": "dir" if is_dir else "file",
        "size": size,
        "date": f"{month} {day} {year_or_time}",
    }


def ftp_mkdir(host: str, user: str, password: str, path: str) -> Dict[str, Any]:
    """Создать папку на FTP-сервере."""
    try:
        ftp = _ftp_connect(host, user, password)
        try:
            ftp.mkd(path)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
        return {"ok": True}
    except ftplib.all_errors as e:
        return {"ok": False, "error": str(e)}


def ftp_delete(host: str, user: str, password: str, path: str) -> Dict[str, Any]:
    """Удалить файл на FTP-сервере."""
    try:
        ftp = _ftp_connect(host, user, password)
        try:
            ftp.delete(path)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
        return {"ok": True}
    except ftplib.all_errors as e:
        return {"ok": False, "error": str(e)}


def ftp_rmdir(host: str, user: str, password: str, path: str) -> Dict[str, Any]:
    """Удалить папку на FTP-сервере."""
    try:
        ftp = _ftp_connect(host, user, password)
        try:
            ftp.rmd(path)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
        return {"ok": True}
    except ftplib.all_errors as e:
        return {"ok": False, "error": str(e)}


def ftp_rename(host: str, user: str, password: str, old: str, new: str) -> Dict[str, Any]:
    """Переименовать файл/папку на FTP-сервере."""
    try:
        ftp = _ftp_connect(host, user, password)
        try:
            ftp.rename(old, new)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
        return {"ok": True}
    except ftplib.all_errors as e:
        return {"ok": False, "error": str(e)}


def ftp_download(host: str, user: str, password: str, remote_path: str) -> Dict[str, Any]:
    """Скачать файл с FTP-сервера в base64."""
    try:
        ftp = _ftp_connect(host, user, password)
        buf = io.BytesIO()
        try:
            ftp.retrbinary(f"RETR {remote_path}", buf.write)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
        data_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return {"ok": True, "data": data_b64}
    except ftplib.all_errors as e:
        return {"ok": False, "error": str(e)}


def ftp_upload(host: str, user: str, password: str, remote_path: str, data_b64: str) -> Dict[str, Any]:
    """Загрузить файл на FTP-сервер (base64)."""
    try:
        ftp = _ftp_connect(host, user, password)
        data = base64.b64decode(data_b64)
        buf = io.BytesIO(data)
        try:
            ftp.storbinary(f"STOR {remote_path}", buf)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
        return {"ok": True}
    except ftplib.all_errors as e:
        return {"ok": False, "error": str(e)}


def open_ftp_client(host: str, user: str, password: str) -> Dict[str, Any]:
    """Открывает FTP в файловом менеджере ОС (запасной вариант)."""
    if OS_NAME == "windows":
        try:
            subprocess.Popen(["explorer.exe", f"ftp://{user}:{password}@{host}"])
            return {"ok": True}
        except FileNotFoundError as e:
            return {"ok": False, "code": -1, "stderr": str(e)}
        except Exception as e:
            return {"ok": False, "code": -1, "stderr": str(e)}
    if shutil.which("xdg-open"):
        try:
            subprocess.Popen(["xdg-open", f"ftp://{user}:{password}@{host}"], start_new_session=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "code": -1, "stderr": str(e)}
    if shutil.which("nautilus"):
        try:
            subprocess.Popen(["nautilus", f"ftp://{user}:{password}@{host}"], start_new_session=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "code": -1, "stderr": str(e)}
    return {"ok": False, "code": -1, "stderr": "FTP-клиент не найден"}


def _run_visible_console(args: list) -> Dict[str, Any]:
    """Запустить интерактивный процесс (ssh) в новой консоли."""
    if OS_NAME == "windows":
        CREATE_NEW_CONSOLE = 0x00000010
        try:
            subprocess.Popen(
                args,
                creationflags=CREATE_NEW_CONSOLE,
                close_fds=True,
            )
            return {"ok": True}
        except FileNotFoundError as e:
            return {"ok": False, "code": -1, "stderr": str(e)}
        except Exception as e:
            return {"ok": False, "code": -1, "stderr": str(e)}
    # linux
    try:
        subprocess.Popen(args, start_new_session=True)
        return {"ok": True}
    except FileNotFoundError as e:
        return {"ok": False, "code": -1, "stderr": str(e)}
    except Exception as e:
        return {"ok": False, "code": -1, "stderr": str(e)}


def _find_ssh() -> str:
    """Найти ssh.exe на Windows. Ищет в PATH, потом в стандартных путях."""
    p = shutil.which("ssh")
    if p:
        return p
    candidates = [
        r"C:\Windows\System32\OpenSSH\ssh.exe",
        r"C:\Program Files\OpenSSH\ssh.exe",
        r"C:\Program Files (x86)\OpenSSH\ssh.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return "ssh"  # fallback — пусть PATH решит


def open_ssh_client(host: str, user: str) -> Dict[str, Any]:
    """Открывает SSH-клиент в новом окне консоли."""
    if OS_NAME == "windows":
        ssh = _find_ssh()
        return _run_visible_console(["cmd", "/k", ssh, f"{user}@{host}"])
    if shutil.which("xterm"):
        return _run_visible_console(["xterm", "-e", "ssh", f"{user}@{host}"])
    return _run_visible_console(["gnome-terminal", "--", "ssh", f"{user}@{host}"])
