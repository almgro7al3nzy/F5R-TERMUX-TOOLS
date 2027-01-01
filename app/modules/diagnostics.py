import os
import platform
import shutil
import sys
from pathlib import Path


def collect_diagnostics(workspace: Path):
    usage = shutil.disk_usage(workspace)
    home = Path.home()
    prefix = os.environ.get("PREFIX", "")
    is_termux = "com.termux" in prefix.lower() or "com.termux" in str(home).lower()
    is_android = bool(os.environ.get("ANDROID_ROOT")) or Path("/system/bin").exists()
    shared_storage = Path("/sdcard").exists() or (home / "storage" / "shared").exists()
    return {
        "python": sys.version.split()[0],
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "system": platform.system(),
        "machine": platform.machine(),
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
