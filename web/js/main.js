(function () {
    const $ = (id) => document.getElementById(id);
    let selectedId = "__self__";
    let selfStatusCache = null;
    let refreshTimer = null;

    function showView(name) {
        document.body.dataset.view = name;
        $("view-auth").classList.toggle("hidden", name !== "auth");
        $("view-main").classList.toggle("hidden", name !== "main");
    }

    // ---- helpers ----
    function t(key) {
        return window.MS.i18n ? window.MS.i18n.t(key) : key;
    }

    function applyLang() {
        if (window.MS.i18n) window.MS.i18n.applyToDOM();
        updateLangBtn();
        updateThemeBtn();
        if (selfStatusCache) updateDynamicText();
    }

    function updateLangBtn() {
        const btn = $("btn-lang");
        if (!btn) return;
        const lang = window.MS.i18n ? window.MS.i18n.currentLang() : 'ru';
        btn.textContent = lang === 'ru' ? 'EN' : 'RU';
    }

    function updateThemeBtn() {
        const btn = $("btn-theme-top");
        if (!btn) return;
        const isLight = document.body.classList.contains("theme-light");
        btn.textContent = isLight ? '🌙' : '☀';
    }

    function updateDynamicText() {
        const badge = $("pc-status-badge");
        if (badge && selfStatusCache) {
            const busy = selfStatusCache.status === "busy";
            badge.textContent = busy ? t('busy') : t('free');
            badge.classList.toggle("busy", busy);
            badge.classList.toggle("free", !busy);
        }
        const s = $("ssh-status");
        if (s) {
            const installed = s.textContent.includes("установлен") || s.textContent.includes("installed");
            s.textContent = installed ? t('ssh_status_installed') : t('ssh_status_not_installed');
        }
        if (selectedId === "__self__") {
            const el = $("proc-hostname");
            if (el) el.textContent = t('this_pc');
        }
    }

    // ---- selected PC ----
    function selectSelf() {
        selectedId = "__self__";
        window.MS._peerData = null;
        window.MS.render.highlight();
        if (selfStatusCache) window.MS.render.self(selfStatusCache);
        refreshSnapshot();
        refreshHistory();
        const dot = $("dot-self"); if (dot) {
            dot.className = "dot " + (selfStatusCache && selfStatusCache.status === "busy" ? "busy" : "free");
        }
        const pip = $("pip-self"); if (pip && selfStatusCache) {
            pip.textContent = selfStatusCache.ip || "—";
        }
        const ph = $("proc-hostname");
        if (ph) ph.textContent = t('this_pc');
        fetchRemoteProcesses("127.0.0.1", t('this_pc'));
    }

    function fetchRemoteProcesses(ip, hostname) {
        const ph = $("proc-hostname");
        if (ph) ph.textContent = hostname || ip;
        $("proc-status").textContent = t('loading');
        window.eel.js_fetch_remote_processes(ip)(function (data) {
            window.MS.render.processes(hostname || ip, data);
            $("proc-status").textContent = data.ok ? "" : (data.message || t('no_data'));
        });
    }

    function selectPeer(peer) {
        selectedId = peer.id;
        window.MS._peerData = peer;
        window.MS.render.highlight();
        window.MS.render.peer(peer);
        const ip = peer.ip || "";
        fetchRemoteProcesses(ip, peer.name || "-");
        fetchRemoteSnapshot(ip);
    }

    function fetchRemoteSnapshot(ip) {
        window.eel.js_fetch_remote_snapshot(ip)(function (data) {
            if (data && data.ok && data.snapshot) {
                window.MS.render.snapshot(data.snapshot);
            }
        });
    }

    window.MS = window.MS || {};
    window.MS.selectSelf = selectSelf;
    window.MS.selectPeer = selectPeer;
    Object.defineProperty(window.MS, "selectedId", { get: () => selectedId });
    Object.defineProperty(window.MS, "selectedPeer", {
        get: () => selectedId === "__self__" ? null : window.MS._peerData || null,
    });

    // ---- refresh ----
    function refreshPeers() {
        try {
            window.eel.js_get_peers()(function (peers) {
                window.MS.render.peers(peers || []);
                $("peer-count").textContent = (peers || []).length;
                if (selectedId === "__self__") {
                    if (selfStatusCache) {
                        const dot = $("dot-self");
                        if (dot) dot.className = "dot " + (selfStatusCache.status === "busy" ? "busy" : "free");
                    }
                } else {
                    const p = (peers || []).find(x => x.id === selectedId);
                    if (p) window.MS.render.remoteStatus(p);
                }
            });
        } catch (e) {
            console.warn("refreshPeers error:", e);
        }
    }

    function refreshSelf() {
        try {
            window.eel.js_get_self_status()(function (s) {
                selfStatusCache = s;
                if (selectedId === "__self__") {
                    window.MS.render.self(s);
                    const dot = $("dot-self");
                    if (dot) dot.className = "dot " + (s.status === "busy" ? "busy" : "free");
                    const pip = $("pip-self");
                    if (pip) pip.textContent = s.ip || "—";
                }
            });
        } catch (e) {
            console.warn("refreshSelf error:", e);
        }
    }

    function refreshSnapshot() {
        if (selectedId !== "__self__") return;
        try {
            window.eel.js_get_snapshot()(function (s) {
                window.MS.render.snapshot(s);
            });
        } catch (e) {
            console.warn("refreshSnapshot error:", e);
        }
    }

    function refreshHistory() {
        if (selectedId !== "__self__") return;
        try {
            window.eel.js_get_history(20)(function (items) {
                window.MS.render.history(items || []);
            });
        } catch (e) {
            console.warn("refreshHistory error:", e);
        }
    }

    function refreshSshStatus() {
        try {
            window.eel.js_check_ssh()(function (r) {
                $("ssh-status").textContent = r.installed ? t('ssh_status_installed') : t('ssh_status_not_installed');
            });
        } catch (e) {
            console.warn("refreshSshStatus error:", e);
        }
    }

    function refreshProcesses() {
        const activePeer = window.MS.selectedPeer;
        const ip = (activePeer && activePeer.ip) || "127.0.0.1";
        const name = (activePeer && activePeer.name) || t('this_pc');
        fetchRemoteProcesses(ip, name);
    }

    function loopRefresh() {
        refreshSelf();
        refreshPeers();
        refreshSshStatus();
        if (selectedId === "__self__") {
            refreshSnapshot();
        } else {
            const peer = window.MS.selectedPeer;
            if (peer && peer.ip) fetchRemoteSnapshot(peer.ip);
        }
        refreshProcesses();
    }

    // ---- autorun ----
    function refreshAutorun() {
        window.eel.js_get_autorun()(function (r) {
            if (r) $("chk-autorun").checked = !!r.enabled;
        });
    }

    // ---- theme / lang ----
    function toggleTheme() {
        const cur = document.body.classList.contains("theme-light") ? "light" : "dark";
        const next = cur === "light" ? "dark" : "light";
        window.eel.js_set_theme(next)(function (r) {
            if (r && r.ok) {
                window.MS.applyTheme(r.theme);
                updateThemeBtn();
            }
        });
    }

    function toggleLang() {
        const cur = window.MS.i18n ? window.MS.i18n.currentLang() : 'ru';
        const next = cur === 'ru' ? 'en' : 'ru';
        window.eel.js_set_lang(next)(function (r) {
            if (r && r.ok) {
                if (window.MS.i18n) window.MS.i18n.setLang(r.lang);
                applyLang();
            }
        });
    }

    // ---- events ----
    function bindEvents() {
        $("btn-refresh-peers").addEventListener("click", () => { loopRefresh(); });
        $("btn-self").addEventListener("click", selectSelf);

        $("btn-theme-top").addEventListener("click", toggleTheme);
        $("btn-lang").addEventListener("click", toggleLang);

        $("btn-quit").addEventListener("click", () => {
            if (confirm(t('confirm_quit'))) {
                window.eel.js_quit_app();
                try { window.close(); } catch (_) {}
            }
        });

        $("btn-debug").addEventListener("click", () => {
            window.eel.js_debug_discovery()(function (d) {
                const txt = [
                    "=== P2P Discovery ===",
                    "Socket OK: " + d.socket_ok,
                    "Port 37020 bound: " + d.port_bound,
                    "Any packet received ever: " + d.any_packet_received,
                    "Packets sent: " + d.sent_packets,
                    "RX thread: " + d.rx_alive,
                    "TX thread: " + d.tx_alive,
                    "PC ID: " + d.pc_id,
                    "Peers found: " + (d.peers || []).length,
                    "",
                    "=== Interfaces ===",
                    ...(d.interfaces || []).map(i =>
                        "  " + i.name + " → " + i.ip + " / " + (i.netmask || "?")
                    ),
                    "",
                    "=== Broadcast targets ===",
                    ...(d.broadcasts || []).map(b =>
                        "  " + b
                    ),
                ].join("\n");
                $("debug-output").value = txt;
                $("debug-panel").classList.remove("hidden");
            });
        });
        $("debug-close").addEventListener("click", () => {
            $("debug-panel").classList.add("hidden");
        });

        function getCurrentHost() {
            const peer = window.MS.selectedPeer;
            if (peer && peer.ip && peer.ip.startsWith('192.168.')) return peer.ip;
            if (selfStatusCache && selfStatusCache.ip && selfStatusCache.ip.startsWith('192.168.')) return selfStatusCache.ip;
            if (peer && peer.ip) return peer.ip;
            if (selfStatusCache && selfStatusCache.ip) return selfStatusCache.ip;
            return window.prompt(t('enter_host')) || "";
        }

        $("btn-ssh").addEventListener("click", () => {
            const host = getCurrentHost();
            if (!host) { alert(t('no_data')); return; }
            $("ssh-info").textContent = t('loading');
            window.eel.js_connect_ssh(host)(function (r) {
                if (r.ok) {
                    $("ssh-info").textContent = "✓ " + t('ssh_status_installed');
                } else {
                    const err = (r.detail && r.detail.stderr) || t('no_data');
                    $("ssh-info").textContent = "✗ " + err;
                    alert(err);
                }
            });
        });

        $("btn-ftp").addEventListener("click", () => {
            const host = getCurrentHost();
            if (!host) { alert(t('no_data')); return; }
            if (window.MS.ftp) {
                window.MS.ftp.open(host);
            }
        });

        $("btn-install-ssh").addEventListener("click", () => {
            $("btn-install-ssh").disabled = true;
            $("btn-install-ssh").textContent = t('loading');
            window.eel.js_install_ssh()(function (r) {
                $("btn-install-ssh").disabled = false;
                $("btn-install-ssh").textContent = t('ssh_install_btn');
                $("ssh-info").textContent = r.ok ? "✓ " + t('ssh_status_installed') : "✗ " + (r.install && r.install.stderr || t('no_data'));
                refreshSshStatus();
            });
        });

        $("btn-task-start").addEventListener("click", () => {
            const desc = $("task-input").value.trim();
            if (!desc) { alert(t('describe_task')); return; }
            window.eel.js_start_task(desc)(function (r) {
                if (r.ok) {
                    $("task-input").value = "";
                    refreshSelf();
                }
            });
        });
        $("task-input").addEventListener("keydown", (e) => {
            if (e.key === "Enter") $("btn-task-start").click();
        });
        $("btn-task-stop").addEventListener("click", () => {
            if (!confirm(t('stop_task_confirm'))) return;
            window.eel.js_stop_task()(function (r) {
                if (r.ok) refreshSelf();
            });
        });

        $("btn-proc-refresh").addEventListener("click", () => {
            const activePeer = window.MS.selectedPeer;
            const ip = (activePeer && activePeer.ip) || "127.0.0.1";
            const name = (activePeer && activePeer.name) || t('this_pc');
            fetchRemoteProcesses(ip, name);
        });

        $("tbl-processes").addEventListener("click", (e) => {
            const th = e.target.closest("th.srt");
            if (th) { window.MS._sortProcesses(th.dataset.col); return; }
        });

        $("chk-autorun").addEventListener("change", function () {
            const enabled = this.checked;
            const cb = this;
            window.eel.js_set_autorun(enabled)(function (r) {
                if (r && !r.ok) {
                    cb.checked = !enabled;
                    alert(t('no_data'));
                }
            });
        });
    }

    function enterMain() {
        showView("main");
        applyLang();
        bindEvents();
        selectSelf();
        loopRefresh();
        refreshAutorun();
        if (refreshTimer) clearInterval(refreshTimer);
        refreshTimer = setInterval(loopRefresh, 3000);

        try { window.eel.js_window_ready(); } catch (_) {}
    }

    eel.expose(close_window);
    function close_window() {
        try { window.close(); } catch (_) {}
    }

    function _watchEelWs() {
        const ws = window.eel && window.eel._websocket;
        if (ws) {
            ws.addEventListener("close", function onWsClose() {
                console.warn("EEL websocket closed → reload in 3s");
                setTimeout(() => location.reload(), 3000);
            });
        } else {
            setTimeout(_watchEelWs, 500);
        }
    }

    window.addEventListener("auth:ok", enterMain);
    document.addEventListener("DOMContentLoaded", () => {
        if (window.eel) {
            window.MS.bootstrapAuth();
            _watchEelWs();
        } else {
            document.body.dataset.view = "auth";
            $("view-auth").classList.remove("hidden");
            $("auth-sub").innerHTML = "EEL недоступен. Запустите из консоли:<br><code>python main.py</code>";
            document.querySelectorAll("form, .sidebar, .content").forEach(n => n.classList.add("hidden"));
        }
    });
})();
