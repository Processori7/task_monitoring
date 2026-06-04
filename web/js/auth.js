(function () {
    const $ = (id) => document.getElementById(id);

    const els = {
        viewAuth: $("view-auth"),
        viewMain: $("view-main"),
        formLogin: $("form-login"),
        formRegister: $("form-register"),
        sub: $("auth-sub"),
        msg: $("auth-msg"),
        loginUsername: $("login-username"),
    };

    function setMsg(text, ok = false) {
        els.msg.textContent = text || "";
        els.msg.classList.toggle("ok", !!ok);
    }

    function showLogin(username) {
        els.formLogin.classList.remove("hidden");
        els.formRegister.classList.add("hidden");
        els.sub.textContent = t('login_title');
        els.loginUsername.textContent = username || "—";
    }

    function showRegister() {
        els.formLogin.classList.add("hidden");
        els.formRegister.classList.remove("hidden");
        els.sub.textContent = t('reg_title');
    }

    function t(key) {
        return window.MS.i18n ? window.MS.i18n.t(key) : key;
    }

    function updateAuthLangBtn() {
        const btn = $("btn-lang-auth");
        if (!btn) return;
        const lang = window.MS.i18n ? window.MS.i18n.currentLang() : 'ru';
        btn.textContent = lang === 'ru' ? 'EN' : 'RU';
    }

    function updateAuthThemeBtn() {
        const btn = $("btn-theme-auth");
        if (!btn) return;
        const isLight = document.body.classList.contains("theme-light");
        btn.textContent = isLight ? '🌙' : '☀';
    }

    function applyTheme(name) {
        document.body.classList.toggle("theme-dark", name === "dark");
        document.body.classList.toggle("theme-light", name !== "dark");
        updateAuthThemeBtn();
    }

    function toggleTheme() {
        const cur = document.body.classList.contains("theme-light") ? "light" : "dark";
        const next = cur === "light" ? "dark" : "light";
        if (window.eel) {
            window.eel.js_set_theme(next)(function (r) {
                if (r && r.ok) {
                    applyTheme(r.theme);
                    updateAuthThemeBtn();
                }
            });
        }
    }

    function toggleLang() {
        const cur = window.MS.i18n ? window.MS.i18n.currentLang() : 'ru';
        const next = cur === 'ru' ? 'en' : 'ru';
        if (window.eel) {
            window.eel.js_set_lang(next)(function (r) {
                if (r && r.ok) {
                    if (window.MS.i18n) {
                        window.MS.i18n.setLang(r.lang);
                        updateAuthLangBtn();
                    }
                }
            });
        }
    }

    function bootstrap() {
        if (!window.eel) {
            setMsg("EEL не доступен. Откройте приложение через main.py", false);
            return;
        }
        window.eel.js_is_registered()(function (info) {
            document.body.dataset.view = "auth";
            els.viewAuth.classList.remove("hidden");
            if (info.registered) {
                showLogin(info.pc_name ? `${info.pc_name} / ${""}` : "пользователь");
                window.eel.js_get_current_user()(function (name) {
                    els.loginUsername.textContent = name || "—";
                });
            } else {
                showRegister();
            }
            if (info.theme) applyTheme(info.theme);
            if (info.lang && window.MS.i18n) {
                window.MS.i18n.setLang(info.lang);
                updateAuthLangBtn();
                updateAuthThemeBtn();
            }
            // apply i18n to auth forms
            if (window.MS.i18n) window.MS.i18n.applyToDOM();
        });
        // auth page buttons
        $("btn-theme-auth").addEventListener("click", toggleTheme);
        $("btn-lang-auth").addEventListener("click", toggleLang);
    }

    // --- login ---
    els.formLogin.addEventListener("submit", function (e) {
        e.preventDefault();
        const pwd = $("login-password").value;
        if (!pwd) return;
        setMsg("Проверка…");
        window.eel.js_login(pwd)(function (res) {
            if (res.ok) {
                setMsg(res.message, true);
                setTimeout(() => window.dispatchEvent(new Event("auth:ok")), 250);
            } else {
                setMsg(res.message || t('login_error'), false);
            }
        });
    });

    // --- register ---
    els.formRegister.addEventListener("submit", function (e) {
        e.preventDefault();
        const u = $("reg-username").value.trim();
        const p1 = $("reg-password").value;
        const p2 = $("reg-password2").value;
        if (p1 !== p2) { setMsg(t('passwords_dont_match')); return; }
        setMsg("Регистрация…");
        window.eel.js_register(u, p1)(function (res) {
            if (res.ok) {
                setMsg(res.message, true);
                setTimeout(() => window.dispatchEvent(new Event("auth:ok")), 300);
            } else {
                setMsg(res.message || t('register_error'), false);
            }
        });
    });

    // expose
    window.MS = window.MS || {};
    window.MS.applyTheme = applyTheme;
    window.MS.bootstrapAuth = bootstrap;
})();
