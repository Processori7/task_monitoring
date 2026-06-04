(function () {
    const $ = (id) => document.getElementById(id);
    let _host = "";
    let _currentPath = "/";
    let _items = [];

    function openFTP(host) {
        if (!host) { alert("Не указан хост"); return; }
        _host = host;
        _currentPath = "/";
        $("ftp-overlay").classList.remove("hidden");
        $("ftp-title").textContent = "FTP: " + host;
        $("ftp-status").textContent = "Подключение…";
        loadList("/");
    }

    function closeFTP() {
        $("ftp-overlay").classList.add("hidden");
        _host = "";
    }

    function loadList(path) {
        _currentPath = path;
        $("ftp-status").textContent = "Загрузка…";
        window.eel.js_ftp_list(_host, path)(function (r) {
            if (r.ok) {
                _items = r.items || [];
                renderPath(r.path || path);
                renderItems(_items);
                $("ftp-status").textContent = _items.length + " элементов";
            } else {
                $("ftp-status").textContent = "Ошибка: " + (r.error || "нет ответа");
                _items = [];
                renderItems([]);
            }
        });
    }

    function renderPath(path) {
        const el = $("ftp-path");
        el.innerHTML = "";
        const parts = path.replace(/\\/g, "/").split("/").filter(Boolean);
        const crumbs = [{ name: "Корень", path: "/" }];
        let cum = "";
        for (const p of parts) {
            cum += "/" + p;
            crumbs.push({ name: p, path: cum });
        }
        for (let i = 0; i < crumbs.length; i++) {
            const c = crumbs[i];
            const span = document.createElement("span");
            span.textContent = c.name;
            span.className = "ftp-bread";
            if (i < crumbs.length - 1) {
                span.classList.add("ftp-bread-link");
                span.addEventListener("click", () => loadList(c.path));
            }
            el.appendChild(span);
            if (i < crumbs.length - 1) {
                const sep = document.createElement("span");
                sep.textContent = " › ";
                sep.className = "ftp-bread-sep";
                el.appendChild(sep);
            }
        }
    }

    function renderItems(items) {
        const tbody = $("ftp-tbody");
        tbody.innerHTML = "";
        if (!items.length) {
            tbody.innerHTML = '<tr><td colspan="4" class="muted" style="padding:24px;text-align:center">Папка пуста</td></tr>';
            return;
        }
        for (const item of items) {
            const tr = document.createElement("tr");
            tr.className = "ftp-row";
            tr.dataset.name = item.name;
            tr.dataset.type = item.type;
            const icon = item.type === "dir" ? "📁" : (isImage(item.name) ? "🖼" : "📄");
            const sizeStr = item.type === "dir" ? "—" : fmtSize(item.size);
            tr.innerHTML = `
                <td class="ftp-icon">${icon}</td>
                <td class="ftp-name">${escHtml(item.name)}</td>
                <td class="ftp-size">${sizeStr}</td>
                <td class="ftp-date">${item.date || ""}</td>
            `;
            if (item.type === "dir") {
                tr.style.cursor = "pointer";
                tr.addEventListener("dblclick", () => {
                    const newPath = joinPath(_currentPath, item.name);
                    loadList(newPath);
                });
            }
            tr.addEventListener("contextmenu", (e) => {
                e.preventDefault();
                showContextMenu(e, item);
            });
            tbody.appendChild(tr);
        }
    }

    function joinPath(base, name) {
        base = base.replace(/\\/g, "/").replace(/\/+$/, "");
        return base + "/" + name;
    }

    function isImage(name) {
        return /\.(png|jpg|jpeg|gif|bmp|webp|svg|ico)$/i.test(name);
    }

    function fmtSize(bytes) {
        if (!bytes) return "0 B";
        const u = ["B", "KB", "MB", "GB", "TB"];
        let i = 0;
        let b = bytes;
        while (b >= 1024 && i < u.length - 1) { b /= 1024; i++; }
        return b.toFixed(1) + " " + u[i];
    }

    function escHtml(s) {
        const d = document.createElement("div");
        d.textContent = s;
        return d.innerHTML;
    }

    // ---- toolbar ----
    function goBack() {
        if (_currentPath === "/") return;
        const parent = _currentPath.replace(/\/+$/, "").replace(/\/[^/]+$/, "") || "/";
        loadList(parent);
    }

    function mkdir() {
        const name = prompt("Имя новой папки:");
        if (!name || !name.trim()) return;
        const fullPath = joinPath(_currentPath, name.trim());
        $("ftp-status").textContent = "Создание…";
        window.eel.js_ftp_mkdir(_host, fullPath)(function (r) {
            if (r.ok) {
                loadList(_currentPath);
            } else {
                alert("Ошибка: " + (r.error || "не удалось создать папку"));
                $("ftp-status").textContent = "Ошибка создания";
            }
        });
    }

    function uploadFiles() {
        const input = document.createElement("input");
        input.type = "file";
        input.multiple = true;
        input.addEventListener("change", function () {
            for (const file of this.files) {
                uploadOne(file);
            }
        });
        input.click();
    }

    function uploadOne(file) {
        $("ftp-status").textContent = "Загрузка: " + file.name + "…";
        const reader = new FileReader();
        reader.onload = function (e) {
            const b64 = e.target.result.split(",")[1];
            const remotePath = joinPath(_currentPath, file.name);
            window.eel.js_ftp_upload(_host, remotePath, b64)(function (r) {
                if (r.ok) {
                    loadList(_currentPath);
                } else {
                    alert("Ошибка загрузки " + file.name + ": " + (r.error || ""));
                    $("ftp-status").textContent = "Ошибка загрузки";
                }
            });
        };
        reader.readAsDataURL(file);
    }

    function refresh() {
        loadList(_currentPath);
    }

    // ---- context menu ----
    let _ctxItem = null;

    function showContextMenu(e, item) {
        _ctxItem = item;
        const menu = $("ftp-ctx-menu");
        menu.style.display = "block";
        menu.style.left = Math.min(e.clientX, window.innerWidth - 200) + "px";
        menu.style.top = Math.min(e.clientY, window.innerHeight - 120) + "px";
    }

    function hideContextMenu() {
        $("ftp-ctx-menu").style.display = "none";
        _ctxItem = null;
    }

    function ctxDownload() {
        hideContextMenu();
        if (!_ctxItem || _ctxItem.type !== "file") return;
        $("ftp-status").textContent = "Скачивание: " + _ctxItem.name + "…";
        window.eel.js_ftp_download(_host, joinPath(_currentPath, _ctxItem.name))(function (r) {
            if (r.ok && r.data) {
                const byteStr = atob(r.data);
                const ab = new ArrayBuffer(byteStr.length);
                const ia = new Uint8Array(ab);
                for (let i = 0; i < byteStr.length; i++) ia[i] = byteStr.charCodeAt(i);
                const blob = new Blob([ab]);
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = _ctxItem.name;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
                $("ftp-status").textContent = "Скачано: " + _ctxItem.name;
            } else {
                alert("Ошибка скачивания: " + (r.error || ""));
                $("ftp-status").textContent = "Ошибка скачивания";
            }
        });
    }

    function ctxRename() {
        hideContextMenu();
        if (!_ctxItem) return;
        const newName = prompt("Новое имя:", _ctxItem.name);
        if (!newName || !newName.trim() || newName.trim() === _ctxItem.name) return;
        const oldPath = joinPath(_currentPath, _ctxItem.name);
        const newPath = joinPath(_currentPath, newName.trim());
        $("ftp-status").textContent = "Переименование…";
        window.eel.js_ftp_rename(_host, oldPath, newPath)(function (r) {
            if (r.ok) {
                loadList(_currentPath);
            } else {
                alert("Ошибка: " + (r.error || "не удалось переименовать"));
                $("ftp-status").textContent = "Ошибка переименования";
            }
        });
    }

    function ctxDelete() {
        hideContextMenu();
        if (!_ctxItem) return;
        const label = _ctxItem.type === "dir" ? "папку" : "файл";
        if (!confirm("Удалить " + label + " «" + _ctxItem.name + "»?")) return;
        const fullPath = joinPath(_currentPath, _ctxItem.name);
        $("ftp-status").textContent = "Удаление…";
        const fn = _ctxItem.type === "dir" ? window.eel.js_ftp_rmdir : window.eel.js_ftp_delete;
        fn(_host, fullPath)(function (r) {
            if (r.ok) {
                loadList(_currentPath);
            } else {
                alert("Ошибка: " + (r.error || "не удалось удалить"));
                $("ftp-status").textContent = "Ошибка удаления";
            }
        });
    }

    // ---- events ----
    function bindEvents() {
        $("ftp-close").addEventListener("click", closeFTP);
        $("ftp-overlay").addEventListener("click", function (e) {
            if (e.target === this) closeFTP();
        });
        $("ftp-btn-back").addEventListener("click", goBack);
        $("ftp-btn-mkdir").addEventListener("click", mkdir);
        $("ftp-btn-upload").addEventListener("click", uploadFiles);
        $("ftp-btn-refresh").addEventListener("click", refresh);
        document.addEventListener("click", function (e) {
            if (!e.target.closest("#ftp-ctx-menu")) hideContextMenu();
        });
        $("ftp-ctx-download").addEventListener("click", ctxDownload);
        $("ftp-ctx-rename").addEventListener("click", ctxRename);
        $("ftp-ctx-delete").addEventListener("click", ctxDelete);
    }

    // ---- init ----
    document.addEventListener("DOMContentLoaded", function () {
        bindEvents();
    });

    window.MS = window.MS || {};
    window.MS.ftp = { open: openFTP };
})();
