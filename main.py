from __future__ import annotations
import argparse
import os
import logging
from pathlib import Path
from app.core.config import Settings
from app.core.error_logging import configure_error_logging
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
    settings = Settings(
        root=root,
        host=args.host,
        port=args.port,
        language=args.language,
        workspace=(root / args.workspace).resolve(),
    )
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    configure_error_logging(settings.logs_dir)
    logger = logging.getLogger("f5r")
    settings.prepare()
    logger.info("Starting F5R on %s:%s (language=%s)", settings.host, settings.port, settings.language)
    store = Store(settings.data_dir / "f5r.sqlite3")
    store.initialize()
    print("F5R TERMUX TOOLS | تم تجهيز المنصة")
    print(f"Dashboard: http://{settings.host}:{settings.port}")
    print(f"Error log: {settings.logs_dir / 'error.log'}")
    print("Stop with Ctrl+C")
    try:
        serve(settings, store)
    except KeyboardInterrupt:
        logger.info("F5R stopped by user")
        print("\nF5R TERMUX TOOLS stopped.")
    except Exception:
        logger.exception("Fatal application error")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
