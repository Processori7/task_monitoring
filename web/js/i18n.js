(function () {
    const translations = {
        ru: {
            'loading': 'Загрузка…',
            'password': 'Пароль',
            'login': 'Войти',
            'login_hint': 'Введите пароль пользователя',
            'username': 'Имя пользователя',
            'register': 'Зарегистрироваться',
            'reg_hint': 'После регистрации сбросить пароль будет невозможно.',
            'login_title': 'Вход в систему',
            'reg_title': 'Регистрация нового пользователя',
            'repeat_password': 'Повторите пароль',
            'enter_task': 'Опишите задачу…',
            'start_task': 'Начать',
            'stop_task': 'Завершить',
            'stop_task_confirm': 'Завершить текущую задачу?',
            'no_active_task': 'Нет активной задачи',
            'pcs_on_network': 'ПК в сети',
            'refresh': 'Обновить',
            'this_pc': 'Этот ПК',
            'autostart': 'Автозапуск',
            'diagnostics': '🛠 Диагностика',
            'exit': 'Выход',
            'theme_light': '☀ Тема',
            'theme_dark': '🌙 Тема',
            'system': 'Система',
            'pc_name': 'Имя ПК',
            'resources': 'Ресурсы',
            'current_task': 'Текущая задача',
            'services_ports': 'Сервисы / порты',
            'remote_access': 'Удалённый доступ',
            'processes': 'Процессы',
            'history': 'История задач',
            'free': 'СВОБОДЕН',
            'busy': 'ЗАНЯТ',
            'who': 'Кто',
            'when': 'Когда',
            'what': 'Что делает',
            'port': 'Порт',
            'service': 'Сервис',
            'process': 'Процесс',
            'ssh_connect': '🔐 Подключиться по SSH',
            'ftp_open': '📂 Открыть FTP',
            'ssh_status_installed': 'OpenSSH: установлен',
            'ssh_status_not_installed': 'OpenSSH: не установлен',
            'ssh_check': 'OpenSSH: проверка…',
            'ssh_install_btn': 'Установить/запустить OpenSSH',
            'proc_refresh': '🔄 Обновить',
            'loading_proc': 'Загрузка…',
            'no_open_ports': 'Нет открытых портов',
            'history_empty': 'История пуста',
            'no_data': 'Нет данных',
            'confirm_quit': 'Выйти из приложения?',
            'remote_detail_na': 'Удалённый ПК: детали портов недоступны',
            'gpu_not_found': 'Данные о GPU не найдены',
            'loading_snapshot': 'Загрузка…',
            'diagnostics_title': 'Диагностика P2P',
            'eel_not_available': 'EEL недоступен. Запустите из консоли:<br><code>python main.py</code>',
            'eel_checking': 'Проверка…',
            'eel_registering': 'Регистрация…',
            'auth_ok': 'Проверка…',
            'passwords_dont_match': 'Пароли не совпадают',
            'login_error': 'Ошибка входа',
            'register_error': 'Ошибка регистрации',
            'describe_task': 'Опишите задачу',
            'enter_host': 'Введите IP-адрес хоста:',
            'ip': 'IP',
            'mac': 'MAC',
            'local_ips': 'Лок. IP',
            'platform': 'Платформа',
            'os_version': 'Версия ОС',
            'all': 'Всего',
            'used': 'Занято',
        },
        en: {
            'loading': 'Loading…',
            'password': 'Password',
            'login': 'Login',
            'login_hint': 'Enter password for user',
            'username': 'Username',
            'register': 'Register',
            'reg_hint': 'Password cannot be reset after registration.',
            'login_title': 'Login',
            'reg_title': 'Register new user',
            'repeat_password': 'Repeat password',
            'enter_task': 'Describe your task…',
            'start_task': 'Start',
            'stop_task': 'Stop',
            'stop_task_confirm': 'Stop current task?',
            'no_active_task': 'No active task',
            'pcs_on_network': 'PCs on network',
            'refresh': 'Refresh',
            'this_pc': 'This PC',
            'autostart': 'Autostart',
            'diagnostics': '🛠 Diagnostics',
            'exit': 'Exit',
            'theme_light': '☀ Theme',
            'theme_dark': '🌙 Theme',
            'system': 'System',
            'pc_name': 'PC Name',
            'resources': 'Resources',
            'current_task': 'Current Task',
            'services_ports': 'Services / Ports',
            'remote_access': 'Remote Access',
            'processes': 'Processes',
            'history': 'Task History',
            'free': 'FREE',
            'busy': 'BUSY',
            'who': 'Who',
            'when': 'When',
            'what': 'What',
            'port': 'Port',
            'service': 'Service',
            'process': 'Process',
            'ssh_connect': '🔐 Connect via SSH',
            'ftp_open': '📂 Open FTP',
            'ssh_status_installed': 'OpenSSH: installed',
            'ssh_status_not_installed': 'OpenSSH: not installed',
            'ssh_check': 'OpenSSH: checking…',
            'ssh_install_btn': 'Install/start OpenSSH',
            'proc_refresh': '🔄 Refresh',
            'loading_proc': 'Loading…',
            'no_open_ports': 'No open ports',
            'history_empty': 'History is empty',
            'no_data': 'No data',
            'confirm_quit': 'Exit application?',
            'remote_detail_na': 'Remote PC: port details unavailable',
            'gpu_not_found': 'No GPU data found',
            'loading_snapshot': 'Loading…',
            'diagnostics_title': 'P2P Diagnostics',
            'eel_not_available': 'EEL not available. Run from terminal:<br><code>python main.py</code>',
            'eel_checking': 'Checking…',
            'eel_registering': 'Registering…',
            'auth_ok': 'Checking…',
            'passwords_dont_match': 'Passwords do not match',
            'login_error': 'Login failed',
            'register_error': 'Registration failed',
            'describe_task': 'Describe the task',
            'enter_host': 'Enter host IP:',
            'ip': 'IP',
            'mac': 'MAC',
            'local_ips': 'LAN IP',
            'platform': 'Platform',
            'os_version': 'OS Version',
            'all': 'Total',
            'used': 'Used',
        }
    };

    let currentLang = 'ru';

    function setLang(lang) {
        if (!translations[lang]) return;
        currentLang = lang;
        applyToDOM();
    }

    function t(key) {
        const dict = translations[currentLang];
        return dict && dict[key] !== undefined ? dict[key] : key;
    }

    function applyToDOM() {
        document.querySelectorAll('[data-i18n]').forEach(el => {
            const key = el.dataset.i18n;
            el.textContent = t(key);
        });
        document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
            const key = el.dataset.i18nPlaceholder;
            el.placeholder = t(key);
        });
        document.querySelectorAll('[data-i18n-title]').forEach(el => {
            const key = el.dataset.i18nTitle;
            el.title = t(key);
        });
        document.querySelectorAll('[data-i18n-msg]').forEach(el => {
            const key = el.dataset.i18nMsg;
            if (el.tagName === 'P' || el.tagName === 'SPAN' || el.tagName === 'DIV') {
                el.innerHTML = t(key);
            }
        });
    }

    window.MS = window.MS || {};
    window.MS.i18n = { setLang, t, applyToDOM, currentLang: () => currentLang };
})();
