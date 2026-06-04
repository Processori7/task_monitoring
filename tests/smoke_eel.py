"""Smoke-тест EEL: запускает сервер в фоне (block=True в потоке) и проверяет ответы."""
import os
import sys
import time
import urllib.request
import socket
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

# блокируем реальный запуск браузера
import webbrowser
webbrowser.open = lambda *a, **k: True

import eel
import backend.settings as settings_mod
import backend.tasks as tasks_mod
import backend.p2p as p2p_mod
import backend.ssh_ftp as ssh_mod
import backend.system_info as si

s = settings_mod.Settings()
print("1 settings ok", flush=True)
tasks = tasks_mod.TaskManager()
print("2 tasks ok", flush=True)


@eel.expose
def js_is_registered():
    return {"registered": s.has_user, "theme": s.theme, "pc_name": s.pc_name}


@eel.expose
def js_get_self_status():
    return {"pc_name": s.pc_name, "ip": s.pc_ip, "mac": s.pc_mac, "status": "free", "current_task": None}


@eel.expose
def js_check_ssh():
    return {"installed": ssh_mod.is_openssh_installed()}


@eel.expose
def js_get_theme():
    return s.theme


@eel.expose
def js_get_peers():
    return []


@eel.expose
def js_get_snapshot():
    return si.get_system_snapshot()


eel.init(os.path.join(ROOT, "web"))
print("3 init ok", flush=True)
PORT = 8765

ready = threading.Event()
def _starter():
    print("  thread: calling eel.start", flush=True)
    eel.start("index.html", port=PORT, block=True, mode=None)
    print("  thread: eel.start returned", flush=True)

t = threading.Thread(target=_starter, daemon=True)
t.start()
print("4 thread started", flush=True)

# ждём пока порт начнёт слушаться
import subprocess
for i in range(40):
    time.sleep(0.25)
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"Get-NetTCPConnection -LocalPort {PORT} -State Listen -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"],
        capture_output=True, text=True, timeout=3
    )
    if r.stdout.strip() == "1":
        print(f"5 port {PORT} is listening (after {(i+1)*0.25:.1f}s)", flush=True)
        break
else:
    print(f"5 FAIL: port {PORT} not listening", flush=True)
    sys.exit(1)

ok = True
for path in ["/index.html", "/eel.js", "/css/style.css", "/js/main.js", "/js/auth.js", "/js/dashboard.js"]:
    try:
        r = urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=2)
        body = r.read()
        print(f"  {r.status} {path} ({len(body)}b)", flush=True)
    except Exception as ex:
        print(f"  ERR {path}: {ex}", flush=True)
        ok = False

print("DONE" if ok else "FAIL", flush=True)
sys.exit(0 if ok else 1)

if not port:
    print("FAIL: EEL port not found", flush=True)
    sys.exit(1)

print(f"OK port={port}", flush=True)
ok = True
for path in ["/index.html", "/eel.js", "/css/style.css", "/js/main.js", "/js/auth.js", "/js/dashboard.js"]:
    try:
        r = urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=2)
        body = r.read()
        print(f"  {r.status} {path} ({len(body)}b)", flush=True)
    except Exception as ex:
        print(f"  ERR {path}: {ex}", flush=True)
        ok = False

sys.exit(0 if ok else 1)
