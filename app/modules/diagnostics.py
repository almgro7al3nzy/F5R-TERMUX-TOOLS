import os
import platform
import shutil
import sys
from pathlib import Path

def collect_diagnostics(workspace: Path):
    usage = shutil.disk_usage(workspace)
    return {
        "python": sys.version.split()[0],
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "system": platform.system(),
        "machine": platform.machine(),
        "workspace": str(workspace),
        "workspace_exists": workspace.exists(),
        "disk_total_bytes": usage.total,
        "disk_free_bytes": usage.free,
        "pid": os.getpid(),
        "read_only": True
    }
