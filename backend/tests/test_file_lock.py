import importlib
import subprocess
import sys
import threading
from types import SimpleNamespace

import app.file_lock as file_lock


def test_app_starts_without_fcntl():
    # Windows has no fcntl; importing the app must not need it.
    code = (
        "import subprocess, sys, types; sys.modules['fcntl'] = None; "
        "sys.modules['msvcrt'] = types.ModuleType('msvcrt'); import app.main"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_second_holder_waits(tmp_path):
    check_second_holder_waits(file_lock.exclusive_lock, tmp_path)


def test_windows_branch_waits_and_releases(tmp_path, monkeypatch):
    held = threading.Lock()

    def locking(_fd, mode, _size):
        if mode == "unlock":
            held.release()
        elif not held.acquire(blocking=False):
            raise PermissionError

    fake = SimpleNamespace(LK_NBLCK="lock", LK_UNLCK="unlock", locking=locking)
    try:
        with monkeypatch.context() as patch:
            patch.setitem(sys.modules, "fcntl", None)
            patch.setitem(sys.modules, "msvcrt", fake)
            importlib.reload(file_lock)
            check_second_holder_waits(file_lock.exclusive_lock, tmp_path)
            assert not held.locked()
    finally:
        importlib.reload(file_lock)


def check_second_holder_waits(exclusive_lock, tmp_path):
    entered = threading.Event()

    def second():
        with exclusive_lock(tmp_path / "x.lock"):
            entered.set()

    with exclusive_lock(tmp_path / "x.lock"):
        thread = threading.Thread(target=second)
        thread.start()
        assert not entered.wait(0.2)
    assert entered.wait(5)
    thread.join()
