# Monitoring System

## 🇷🇺 Русский

Кроссплатформенная система мониторинга ПК на Python EEL + веб-интерфейс.

### Возможности

- **Мониторинг**: CPU (модель, ядра, частота, загрузка), RAM (всего/занято/%), GPU (NVIDIA/WMI), диски, открытые порты/сервисы
- **Сеть**: IP, MAC, все LAN адреса, авто-обнаружение ПК в локальной сети (UDP broadcast)
- **Управление задачами**: кто, когда и чем занят ПК, история задач
- **Удалённый доступ**: SSH и FTP подключение к ПК в сети
- **Управление процессами**: просмотр и завершение процессов на любом ПК в сети (HTTP API)
- **Автозагрузка**: добавление/удаление из автозапуска (реестр Windows / .desktop Linux)
- **Темы**: тёмная и светлая
- **Системный трей**: сворачивание при закрытии окна

### Требования

- Python 3.10+
- Chrome (для EEL app window)
- OpenSSH (для удалённого доступа)

### Установка

```bash
pip install -r requirements.txt
```

### Запуск

```bash
python main.py
```

При первом запуске — регистрация пользователя. Пароль хранится в виде SHA256 хеша.

### Сборка Nuitka

```bash
python -m nuitka --standalone --onefile --windows-console-mode=disable --include-data-dir=web=web --output-dir=dist main.py
```

Готовый .exe: `dist\main.exe`

### Структура проекта

```
Monitoring_system/
├── main.py              # Точка входа, EEL expose функции
├── requirements.txt     # Зависимости
├── build.txt            # Команда сборки Nuitka
├── settings.ini         # Настройки (создаётся при первом запуске)
├── backend/
│   ├── settings.py      # Работа с settings.ini
│   ├── auth.py          # Регистрация / вход (SHA256)
│   ├── system_info.py   # Сбор информации о системе
│   ├── tasks.py         # Управление задачами
│   ├── p2p.py           # P2P-обнаружение (UDP broadcast)
│   ├── ssh_ftp.py       # SSH / FTP клиенты
│   ├── remote_process.py # HTTP API для управления процессами
│   ├── remote_client.py # Клиент для удалённого управления
│   ├── tray.py          # Системный трей (pystray)
│   └── autorun.py       # Автозагрузка (Windows/Linux)
├── web/
│   ├── index.html       # Интерфейс
│   ├── css/style.css    # Стили
│   └── js/
│       ├── auth.js      # Логика аутентификации
│       ├── dashboard.js # Рендер дашборда
│       └── main.js      # Оркестратор
├── data/
│   └── tasks.json       # История задач
└── tests/               # 46 pytest-тестов
```

### Порты

| Порт  | Назначение                     |
|-------|--------------------------------|
| 37020 | P2P-обнаружение (UDP)          |
| 37021 | Управление процессами (HTTP)   |
| dyn   | EEL веб-сервер                 |

### Тесты

```bash
pytest
```

---

## 🇬🇧 English

Cross-platform PC monitoring system built with Python EEL + web interface.

### Features

- **Monitoring**: CPU (model, cores, frequency, load), RAM (total/used/%), GPU (NVIDIA/WMI), disks, open ports/services
- **Network**: IP, MAC, all LAN addresses, auto-discovery of PCs on local network (UDP broadcast)
- **Task Management**: who, when, and what the PC is busy with, task history
- **Remote Access**: SSH and FTP connection to PCs on the network
- **Process Management**: view and kill processes on any PC on the network (HTTP API)
- **Autostart**: add/remove from startup (Windows registry / Linux .desktop)
- **Themes**: dark and light
- **System Tray**: minimize to tray on window close

### Requirements

- Python 3.10+
- Chrome (for EEL app window)
- OpenSSH (for remote access)

### Installation

```bash
pip install -r requirements.txt
```

### Run

```bash
python main.py
```

On first launch — user registration. Password is stored as SHA256 hash.

### Build with Nuitka

```bash
python -m nuitka --standalone --onefile --windows-console-mode=disable --include-data-dir=web=web --output-dir=dist main.py
```

Output `.exe`: `dist\main.exe`

### Project Structure

```
Monitoring_system/
├── main.py              # Entry point, EEL exposed functions
├── requirements.txt     # Dependencies
├── build.txt            # Nuitka build command
├── settings.ini         # Settings (created on first launch)
├── backend/
│   ├── settings.py      # settings.ini management
│   ├── auth.py          # Registration / login (SHA256)
│   ├── system_info.py   # System information collection
│   ├── tasks.py         # Task management
│   ├── p2p.py           # P2P discovery (UDP broadcast)
│   ├── ssh_ftp.py       # SSH / FTP clients
│   ├── remote_process.py # HTTP API for process management
│   ├── remote_client.py # Remote management client
│   ├── tray.py          # System tray (pystray)
│   └── autorun.py       # Autostart (Windows/Linux)
├── web/
│   ├── index.html       # UI
│   ├── css/style.css    # Styles
│   └── js/
│       ├── auth.js      # Authentication logic
│       ├── dashboard.js # Dashboard rendering
│       └── main.js      # Orchestrator
├── data/
│   └── tasks.json       # Task history
└── tests/               # 46 pytest tests
```

### Ports

| Port  | Purpose                        |
|-------|--------------------------------|
| 37020 | P2P discovery (UDP)            |
| 37021 | Process management (HTTP)      |
| dyn   | EEL web server                 |

### Tests

```bash
pytest
```
