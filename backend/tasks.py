"""Учёт задач: кто, когда и чем занят ПК."""
from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .settings import get_data_dir


class TaskManager:
    """Хранит текущую активную задачу и историю в JSON-файле."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or (get_data_dir() / "tasks.json")
        self._lock = threading.RLock()
        self._current: Optional[Dict[str, Any]] = None
        self._history: List[Dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            with self.path.open("r", encoding="utf-8") as fp:
                data = json.load(fp)
            self._current = data.get("current")
            self._history = data.get("history", [])
        except (OSError, json.JSONDecodeError):
            self._current = None
            self._history = []

    def _save(self) -> None:
        data = {"current": self._current, "history": self._history[-200:]}
        with self.path.open("w", encoding="utf-8") as fp:
            json.dump(data, fp, ensure_ascii=False, indent=2)

    @staticmethod
    def _now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def start_task(self, user: str, description: str) -> Dict[str, Any]:
        with self._lock:
            if self._current:
                self.stop_task()
            self._current = {
                "user": user,
                "description": description.strip() or "Без описания",
                "started_at": self._now(),
            }
            self._save()
            return self._current

    def stop_task(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            if not self._current:
                return None
            finished = dict(self._current)
            finished["finished_at"] = self._now()
            self._history.append(finished)
            self._current = None
            self._save()
            return finished

    def get_current(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            return dict(self._current) if self._current else None

    def get_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock:
            return list(reversed(self._history[-limit:]))

    def status(self) -> str:
        return "busy" if self._current else "free"
