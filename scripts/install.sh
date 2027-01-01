#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
echo "F5R TERMUX TOOLS | Installation"
command -v python >/dev/null 2>&1 || { echo "Install Python first: pkg install python"; exit 1; }
python - <<'PY'
import sys
if sys.version_info < (3,10): raise SystemExit("Python 3.10+ is required")
print("Python",sys.version.split()[0],"OK")
PY
mkdir -p data logs backups workspace
python -m compileall -q app main.py
python -m unittest discover -s tests -v
echo "Installation checks completed."
