"""Тесты backend.tasks: запуск, остановка, история, статус."""
from backend.tasks import TaskManager


def test_initial_state(tmp_data_dir):
    tm = TaskManager()
    assert tm.get_current() is None
    assert tm.status() == "free"
    assert tm.get_history() == []


def test_start_and_stop(tmp_data_dir):
    tm = TaskManager()
    t = tm.start_task("alice", "Рендер видео")
    assert t["user"] == "alice"
    assert t["description"] == "Рендер видео"
    assert "started_at" in t
    assert tm.status() == "busy"

    finished = tm.stop_task()
    assert finished is not None
    assert finished["user"] == "alice"
    assert "finished_at" in finished
    assert tm.get_current() is None
    assert tm.status() == "free"

    hist = tm.get_history()
    assert len(hist) == 1
    assert hist[0]["description"] == "Рендер видео"


def test_start_overwrites_previous(tmp_data_dir):
    tm = TaskManager()
    tm.start_task("alice", "task A")
    tm.start_task("bob", "task B")
    cur = tm.get_current()
    assert cur["user"] == "bob"
    hist = tm.get_history()
    assert len(hist) == 1
    assert hist[0]["user"] == "alice"


def test_empty_description_filled(tmp_data_dir):
    tm = TaskManager()
    t = tm.start_task("alice", "   ")
    assert t["description"] == "Без описания"


def test_history_limit(tmp_data_dir):
    tm = TaskManager()
    for i in range(5):
        tm.start_task("u", f"t{i}")
        tm.stop_task()
    assert len(tm.get_history(limit=3)) == 3
    assert len(tm.get_history(limit=100)) == 5
