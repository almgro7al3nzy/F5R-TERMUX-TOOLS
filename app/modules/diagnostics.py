import ctypes
import os
import platform
import shutil
import sys
from pathlib import Path


def _memory_info():
    if platform.system() == "Windows":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        try:
            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullTotalPhys), int(status.ullAvailPhys)
        except (AttributeError, OSError):
            pass
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        try:
            values = {}
            for line in meminfo.read_text(encoding="ascii").splitlines():
                key, raw = line.split(":", 1)
                values[key] = int(raw.strip().split()[0]) * 1024
            return values.get("MemTotal", 0), values.get("MemAvailable", values.get("MemFree", 0))
        except (OSError, ValueError, IndexError):
            pass
    return 0, 0


def collect_diagnostics(workspace: Path):
    usage = shutil.disk_usage(workspace)
    home = Path.home()
    prefix = os.environ.get("PREFIX", "")
    is_termux = "com.termux" in prefix.lower() or "com.termux" in str(home).lower()
    is_android = bool(os.environ.get("ANDROID_ROOT")) or Path("/system/bin").exists()
    shared_storage = Path("/sdcard").exists() or (home / "storage" / "shared").exists()
    memory_total, memory_available = _memory_info()
    return {
        "python": sys.version.split()[0],
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "system": platform.system(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count() or 1,
        "memory_total_bytes": memory_total,
        "memory_available_bytes": memory_available,
        "render_host": "windows_desktop" if platform.system() == "Windows" else ("android_termux" if is_termux else "local"),
        "is_android": is_android,
        "is_termux": is_termux,
        "shared_storage_available": shared_storage,
        "workspace": str(workspace),
        "workspace_exists": workspace.exists(),
        "disk_total_bytes": usage.total,
        "disk_free_bytes": usage.free,
        "pid": os.getpid(),
        "read_only": True,
    }
