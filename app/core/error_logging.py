"""Privacy-aware rotating logs and automatic error summaries for Termux."""
from __future__ import annotations

import logging
import logging.handlers
import re
import sys
import threading
from pathlib import Path

_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(api[_-]?key|access[_-]?token|refresh[_-]?token|password|passwd|secret)\b(\s*[:=]\s*)([^\s,;]+)"
)
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_PROVIDER_KEY = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|AIza[A-Za-z0-9_-]{20,})\b")
_RECORD = re.compile(r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+(ERROR|CRITICAL)\s+[^:]+:\s*(.*)$")


def redact_secrets(value: object) -> str:
    """Redact common credentials before text reaches persistent logs or UI."""
    text = str(value)
    text = _SECRET_ASSIGNMENT.sub(r"\1\2[REDACTED]", text)
    text = _BEARER.sub("Bearer [REDACTED]", text)
    return _PROVIDER_KEY.sub("[REDACTED_KEY]", text)


def _secure_file(path: Path) -> None:
    try:
        path.chmod(0o600)
    except OSError:
        pass


class SecureRotatingFileHandler(logging.handlers.RotatingFileHandler):
    def _open(self):
        stream = super()._open()
        _secure_file(Path(self.baseFilename))
        return stream


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        clone = logging.makeLogRecord(record.__dict__.copy())
        clone.msg = redact_secrets(clone.getMessage())
        clone.args = ()
        return redact_secrets(super().format(clone))

    def formatException(self, exc_info) -> str:
        return redact_secrets(super().formatException(exc_info))


def configure_error_logging(log_dir: Path) -> None:
    """Install idempotent rotating application and error-only log files."""
    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    formatter = RedactingFormatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    for filename, level in (("f5r.log", logging.INFO), ("error.log", logging.ERROR)):
        marker = f"_f5r_{filename.replace('.', '_')}"
        existing = next((handler for handler in root.handlers
                         if getattr(handler, marker, False)), None)
        if existing and Path(existing.baseFilename) == (log_dir / filename).resolve():
            continue
        if existing:
            root.removeHandler(existing)
            existing.close()
        handler = SecureRotatingFileHandler(
            log_dir / filename, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        handler.setLevel(level)
        handler.setFormatter(formatter)
        setattr(handler, marker, True)
        root.addHandler(handler)

    def main_exception_hook(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        root.critical("Uncaught main-thread exception", exc_info=(exc_type, exc_value, exc_tb))

    sys.excepthook = main_exception_hook

    if hasattr(threading, "excepthook"):
        def thread_exception_hook(args):
            root.error(
                "Uncaught worker-thread exception in %s",
                getattr(args.thread, "name", "unknown"),
                exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
            )
        threading.excepthook = thread_exception_hook



def diagnose_error(message: str) -> dict:
    """Return safe, non-executing hints for common Termux/Python failures."""
    value = message.lower()
    rules = (
        (("modulenotfounderror", "no module named"),
         "مكتبة Python مفقودة؛ راجع اعتماديات المشروع وبيئة Python الحالية.",
         "A Python module is missing; check the project's declared dependencies and active Python environment."),
        (("permissionerror", "permission denied"),
         "رفض صلاحية الوصول؛ افحص أذونات التخزين، وجرّب وضع ملفات التشغيل داخل مجلد Termux الخاص.",
         "Access was denied; check storage permissions and consider running from Termux's private home directory."),
        (("address already in use", "errno 98"),
         "المنفذ مستخدم؛ شغّل التطبيق بمنفذ بديل مثل F5R_PORT=8766.",
         "The port is already in use; try another port, for example F5R_PORT=8766."),
        (("no space left on device",),
         "مساحة التخزين غير كافية؛ حرّر مساحة قبل إعادة المحاولة.",
         "Storage is full; free space before retrying."),
        (("database is locked", "sqlite3.operationalerror"),
         "قاعدة SQLite مشغولة؛ تأكد من عدم تشغيل نسختين وخذ نسخة احتياطية قبل أي إصلاح.",
         "SQLite is busy; check for duplicate app instances and back up the database before attempting repairs."),
        (("unicodedecodeerror", "unicodeencodeerror"),
         "مشكلة ترميز نص؛ تحقق من أن الملف محفوظ بترميز UTF-8.",
         "Text encoding failed; verify that the input file is UTF-8."),
        (("connectionerror", "timed out", "timeout"),
         "فشل اتصال أو انتهت المهلة؛ افحص الشبكة وحالة المزود دون إعادة إرسال الطلبات تلقائياً.",
         "A connection failed or timed out; check the network and provider status without automatically retrying requests."),
    )
    for markers, arabic, english in rules:
        if any(marker in value for marker in markers):
            return {"ar": arabic, "en": english}
    return {
        "ar": "لا يوجد تشخيص آلي موثوق لهذا النمط؛ راجع تفاصيل السجل قبل اتخاذ إجراء.",
        "en": "No reliable automatic diagnosis is available for this pattern; review the log before taking action.",
    }


def recent_errors(log_dir: Path, limit: int = 20) -> dict:
    """Read rotated error logs; expose concise redacted messages, never tracebacks."""
    safe_limit = max(1, min(int(limit), 50))
    entries = []
    total = 0
    for suffix in ("", ".1", ".2", ".3"):
        path = log_dir / f"error.log{suffix}"
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            match = _RECORD.match(line)
            if not match:
                continue
            total += 1
            timestamp, level, message = match.groups()
            entries.append({
                "timestamp": timestamp,
                "level": level,
                "message": redact_secrets(message)[:240],
                "diagnosis": diagnose_error(message),
            })
    entries.sort(key=lambda item: item["timestamp"], reverse=True)
    return {
        "count": total,
        "recent": entries[:safe_limit],
        "available": (log_dir / "error.log").exists(),
    }
