"""Arrange the browser windows of running profiles on the screen (Windows only).

Camoufox windows are found as visible top-level "MozillaWindowClass" windows that belong to
processes started by this app (its process tree), so other Firefox windows are never touched.
Note: resizing a window changes the page's real viewport; sites can compare it with the
screen size from the fingerprint, so tile only when you need to watch many profiles at once.
"""
from __future__ import annotations

import math
import os
import sys
from typing import Dict, List, Set, Tuple

SUPPORTED = sys.platform == "win32"


def grid(n: int, width: int, height: int, left: int = 0, top: int = 0) -> List[Tuple[int, int, int, int]]:
    """Rectangles (x, y, w, h) of an n-cell grid filling the area, rows x cols as square as possible."""
    if n <= 0:
        return []
    cols = math.ceil(math.sqrt(n * width / max(height, 1) / (16 / 9)))
    cols = max(1, min(n, cols))
    rows = math.ceil(n / cols)
    w, h = width // cols, height // rows
    return [(left + (i % cols) * w, top + (i // cols) * h, w, h) for i in range(n)]


def cascade(n: int, width: int, height: int, left: int = 0, top: int = 0, step: int = 36) -> List[Tuple[int, int, int, int]]:
    w, h = int(width * 0.7), int(height * 0.75)
    out = []
    for i in range(n):
        k = i % max(1, min((width - w) // step, (height - h) // step) + 1)
        out.append((left + k * step, top + k * step, w, h))
    return out


if SUPPORTED:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    class _PE32(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    _WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _descendants(root: int) -> Set[int]:
        snap = kernel32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
        if snap in (None, wintypes.HANDLE(-1).value):
            return set()
        children: Dict[int, List[int]] = {}
        try:
            pe = _PE32()
            pe.dwSize = ctypes.sizeof(_PE32)
            ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
            while ok:
                children.setdefault(pe.th32ParentProcessID, []).append(pe.th32ProcessID)
                ok = kernel32.Process32NextW(snap, ctypes.byref(pe))
        finally:
            kernel32.CloseHandle(snap)
        out: Set[int] = set()
        stack = [root]
        while stack:
            for c in children.get(stack.pop(), []):
                if c not in out and c != root:
                    out.add(c)
                    stack.append(c)
        return out

    def browser_windows() -> List[int]:
        pids = _descendants(os.getpid())
        found: List[int] = []
        cls = ctypes.create_unicode_buffer(64)

        def cb(hwnd, _):
            if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, 4):  # GW_OWNER: skip popups
                return True
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in pids:
                user32.GetClassNameW(hwnd, cls, 64)
                if cls.value == "MozillaWindowClass":
                    found.append(hwnd)
            return True

        user32.EnumWindows(_WNDENUMPROC(cb), 0)
        return found

    def work_area() -> Tuple[int, int, int, int]:
        r = wintypes.RECT()
        user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
        return r.left, r.top, r.right - r.left, r.bottom - r.top

    def arrange(mode: str = "grid") -> int:
        wins = browser_windows()
        left, top, width, height = work_area()
        rects = (cascade if mode == "cascade" else grid)(len(wins), width, height, left, top)
        for hwnd, (x, y, w, h) in zip(wins, rects):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE (un-maximize first)
            user32.MoveWindow(hwnd, x, y, w, h, True)
            if mode == "cascade":
                user32.SetForegroundWindow(hwnd)
        return len(wins)
else:
    def arrange(mode: str = "grid") -> int:
        raise RuntimeError("Раскладка окон работает только в Windows")
