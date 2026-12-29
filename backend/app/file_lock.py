"""Exclusive cross-process file lock for Linux, macOS and Windows."""

import time
from contextlib import contextmanager

try:
    import fcntl
except ImportError:  # Windows has no fcntl.
    fcntl = None
    import msvcrt


@contextmanager
def exclusive_lock(path):
    """Block until this process holds the lock file at path."""
    with path.open("a") as handle:
        if fcntl:
            fcntl.flock(handle, fcntl.LOCK_EX)
            yield  # Closing the file releases the lock.
            return
        handle.seek(0)
        while True:
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except PermissionError:  # Another holder; flock would wait too.
                time.sleep(0.05)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
