(function () {
    const $ = (id) => document.getElementById(id);
    function t(key) {
        return window.MS.i18n ? window.MS.i18n.t(key) : key;
    }

    const fmtBytes = (b) => {
        if (!b) return "0 B";
        const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
        while (b >= 1024 && i < u.length - 1) { b /= 1024; i++; }
        return `${b.toFixed(1)} ${u[i]}`;
    };

    function setText(id, val) { const el = $(id); if (el) el.textContent = val ?? "—"; }
    function setBar(idFill, idVal, percent) {
        $(idFill).style.width = `${Math.min(100, Math.max(0, percent || 0))}%`;
        $(idVal).textContent = `${(percent || 0).toFixed(1)}%`;
    }

    function renderSelfStatus(self) {
        setText("pc-title", self.pc_name || t('this_pc'));
        setText("info-name", self.pc_name);
        setText("info-ip", self.ip);
        setText("info-local-ips", (self.local_ips || []).join(", ") || "—");
        setText("info-mac", self.mac);
        const badge = $("pc-status-badge");
        const busy = self.status === "busy";
        badge.textContent = busy ? t('busy') : t('free');
        badge.classList.toggle("busy", busy);
        badge.classList.toggle("free", !busy);
        renderCurrentTask(self.current_task);
    }

    function renderPeer(pc) {
        setText("pc-title", pc.name || t('this_pc'));
        setText("info-name", pc.name || "—");
        setText("info-ip", pc.ip || "—");
        setText("info-mac", "—");
        _updateRemoteBadge(pc);
        setBar("bar-cpu", "bar-cpu-val", 0);
        setBar("bar-ram", "bar-ram-val", 0);
        setBar("bar-gpu", "bar-gpu-val", 0);
        $("cpu-info").textContent = t('loading_snapshot');
        $("ram-info").textContent = t('loading_snapshot');
        $("gpu-info").textContent = t('loading_snapshot');
        $("gpu-section").classList.remove("hidden");
        $("tbl-ports").querySelector("tbody").innerHTML = "<tr><td colspan='4' class='muted' style='padding:12px'>" + t('remote_detail_na') + "</td></tr>";
    }

    function updateRemoteStatus(pc) {
        setText("pc-title", pc.name || t('this_pc'));
        _updateRemoteBadge(pc);
    }

    function _updateRemoteBadge(pc) {
        const badge = $("pc-status-badge");
        const st = (pc.status && pc.status.status) || "free";
        badge.textContent = st === "busy" ? t('busy') : t('free');
        badge.classList.toggle("busy", st === "busy");
        badge.classList.toggle("free", st !== "busy");
        renderCurrentTask(pc.status && pc.status.status === "busy" ? {
            user: pc.status.user,
            started_at: pc.status.started_at,
            description: pc.status.task,
        } : null);
    }

    function renderCurrentTask(task) {
        if (!task) {
            $("current-task-empty").classList.remove("hidden");
            $("current-task-body").classList.add("hidden");
            const startBtn = $("btn-task-start");
            const stopBtn = $("btn-task-stop");
            if (startBtn) startBtn.classList.remove("hidden");
            if (stopBtn) stopBtn.classList.add("hidden");
            return;
        }
        $("current-task-empty").classList.add("hidden");
        $("current-task-body").classList.remove("hidden");
        setText("task-user", task.user || "—");
        setText("task-time", task.started_at || "—");
        setText("task-desc", task.description || "—");
        const startBtn = $("btn-task-start");
        const stopBtn = $("btn-task-stop");
        if (startBtn) startBtn.classList.add("hidden");
        if (stopBtn) stopBtn.classList.remove("hidden");
    }

    function renderSnapshot(s) {
        if (s.cpu) {
            setBar("bar-cpu", "bar-cpu-val", s.cpu.percent);
            const cpu = s.cpu;
            $("cpu-info").textContent = `${cpu.model || ""}  (${cpu.cores_physical}ph / ${cpu.cores_logical}lg)  ${cpu.frequency_mhz}MHz`;
        }
        if (s.memory) {
            setBar("bar-ram", "bar-ram-val", s.memory.percent);
            const totGb = (s.memory.total / (1024**3)).toFixed(1);
            const usedGb = (s.memory.used / (1024**3)).toFixed(1);
            $("ram-info").textContent = `${t('all')} ${totGb} GB  •  ${t('used')} ${usedGb} GB`;
        }
        setText("info-platform", s.platform || "—");
        setText("info-os", s.os_version || "—");
        const gpus = (s.gpu && s.gpu.gpus) || [];
        if (gpus.length) {
            const g = gpus[0];
            setBar("bar-gpu", "bar-gpu-val", g.load_percent);
            const info = gpus.map(g => `${g.name} (${g.memory_mb}MB)`).join(", ");
            $("gpu-info").textContent = info;
            $("gpu-section").classList.remove("hidden");
        } else {
            setBar("bar-gpu", "bar-gpu-val", 0);
            $("gpu-info").textContent = t('gpu_not_found');
        }
        const tbody = $("tbl-ports").querySelector("tbody");
        tbody.innerHTML = "";
        const ports = s.ports || [];
        if (!ports.length) {
            tbody.innerHTML = "<tr><td colspan='4' class='muted' style='padding:12px'>" + t('no_open_ports') + "</td></tr>";
        } else {
            for (const p of ports) {
                const tr = document.createElement("tr");
                tr.innerHTML = `<td>${p.port}</td><td>${p.ip}</td><td>${p.service}</td><td>${p.process}</td>`;
                tbody.appendChild(tr);
            }
        }
    }

    function renderHistory(items) {
        const tbody = $("tbl-history").querySelector("tbody");
        tbody.innerHTML = "";
        if (!items.length) {
            tbody.innerHTML = "<tr><td colspan='4' class='muted' style='padding:12px'>" + t('history_empty') + "</td></tr>";
            return;
        }
        for (const t of items) {
            const tr = document.createElement("tr");
            tr.innerHTML = `<td>${t.user || ""}</td><td>${t.started_at || ""}</td><td>${t.finished_at || ""}</td><td>${t.description || ""}</td>`;
            tbody.appendChild(tr);
        }
    }

    let _procsCache = [];

    function renderProcesses(hostname, data) {
        const tbody = $("tbl-processes").querySelector("tbody");
        const ph = $("proc-hostname");
        if (ph) ph.textContent = hostname || "";
        _procsCache = (data && data.processes) || [];
        _renderProcessTable();
    }

    let _procSortCol = "cpu_percent";
    let _procSortDir = "desc";

    function _renderProcessTable() {
        const tbody = $("tbl-processes").querySelector("tbody");
        tbody.innerHTML = "";
        const procs = _procsCache;
        if (!procs.length) {
            tbody.innerHTML = "<tr><td colspan='6' class='muted' style='padding:12px'>" + t('no_data') + "</td></tr>";
            return;
        }
        const col = _procSortCol;
        const dir = _procSortDir === "asc" ? 1 : -1;
        const sorted = [...procs].sort((a, b) => {
            const va = parseFloat(a[col]) || 0;
            const vb = parseFloat(b[col]) || 0;
            return (va - vb) * dir;
        });
        document.querySelectorAll("#tbl-processes th.srt").forEach(th => {
            const c = th.dataset.col;
            th.textContent = th.textContent.replace(/ ?[▲▼]$/, "");
            if (c === col) th.textContent += _procSortDir === "asc" ? " ▲" : " ▼";
        });
        for (const p of sorted) {
            const tr = document.createElement("tr");
            tr.innerHTML = `<td>${p.pid}</td>
                            <td>${p.name}</td>
                            <td>${p.cpu_percent}</td>
                            <td>${p.memory_percent}</td>
                            <td>${p.username || ""}</td>`;
            tbody.appendChild(tr);
        }
    }

    function _sortProcesses(col) {
        if (_procSortCol === col) {
            _procSortDir = _procSortDir === "asc" ? "desc" : "asc";
        } else {
            _procSortCol = col;
            _procSortDir = "desc";
        }
        _renderProcessTable();
    }

    function renderPeers(peers) {
        const list = $("peer-list");
        list.innerHTML = "";
        const selfLi = document.createElement("li");
        selfLi.dataset.id = "__self__";
        selfLi.innerHTML = `<span class="dot" id="dot-self"></span>
                            <div style="flex:1;min-width:0">
                                <div class="pname">${t('this_pc')}</div>
                                <div class="pip" id="pip-self">…</div>
                            </div>`;
        selfLi.addEventListener("click", () => window.MS.selectSelf());
        list.appendChild(selfLi);
        for (const p of peers) {
            const li = document.createElement("li");
            li.dataset.id = p.id;
            const st = (p.status && p.status.status) || "free";
            li.innerHTML = `<span class="dot ${st}"></span>
                            <div style="flex:1;min-width:0">
                                <div class="pname">${p.name || p.id}</div>
                                <div class="pip">${p.ip || ""}</div>
                            </div>`;
            li.addEventListener("click", () => window.MS.selectPeer(p));
            list.appendChild(li);
        }
        highlightSelected();
    }

    function highlightSelected() {
        document.querySelectorAll("#peer-list li").forEach(li => {
            li.classList.toggle("active", li.dataset.id === window.MS.selectedId);
        });
    }

    window.MS = window.MS || {};
    window.MS._sortProcesses = _sortProcesses;
    window.MS.render = {
        self: renderSelfStatus,
        peer: renderPeer,
        snapshot: renderSnapshot,
        history: renderHistory,
        peers: renderPeers,
        processes: renderProcesses,
        highlight: highlightSelected,
        remoteStatus: updateRemoteStatus,
    };
})();
