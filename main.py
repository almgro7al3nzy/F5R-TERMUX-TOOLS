from __future__ import annotations
import argparse
import os
from pathlib import Path
from app.core.config import Settings
from app.database.store import Store
from app.web.server import serve

def main() -> int:
    parser = argparse.ArgumentParser(description="F5R TERMUX TOOLS")
    parser.add_argument("--host", default=os.getenv("F5R_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("F5R_PORT", "8765")))
    parser.add_argument("--language", choices=("ar", "en"), default=os.getenv("F5R_LANGUAGE", "ar"))
    parser.add_argument("--workspace", default=os.getenv("F5R_WORKSPACE", "workspace"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    settings = Settings(root=root, host=args.host, port=args.port, language=args.language,
                        workspace=(root / args.workspace).resolve())
    settings.prepare()
    store = Store(settings.data_dir / "f5r.sqlite3")
    store.initialize()
    print("F5R TERMUX TOOLS | تم تجهيز المنصة")
    print(f"Dashboard: http://{settings.host}:{settings.port}")
    print("Stop with Ctrl+C")
    try:
        serve(settings, store)
    except KeyboardInterrupt:
        print("\nF5R TERMUX TOOLS stopped.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
