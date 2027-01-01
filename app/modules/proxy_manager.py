"""Local proxy integration and optional Psiphon startup.

The application never changes Windows-wide proxy settings. It only configures
outbound requests made by this Python process.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit


class ProxyManager:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.data_dir = self.root / "data"
        self.config_path = self.data_dir / "network.json"
        self._applied = None
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.config = self._load()

    def _default_config(self):
        desktop = Path.home() / "Desktop" / "psiphon3.exe"
        found = platform.system() == "Windows" and desktop.is_file()
        return {
            "enabled": bool(found),
            "auto_start_psiphon": bool(found),
            "psiphon_path": str(desktop) if found else "",
            "proxy_url": "",
            "use_system_proxy": True,
        }

    def _load(self):
        defaults = self._default_config()
        try:
            raw = json.loads(self.config_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                defaults.update({key: raw[key] for key in defaults if key in raw})
        except (OSError, ValueError, TypeError):
            pass
        return defaults

    def _save(self):
        temp = self.config_path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.config, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp, self.config_path)

    @staticmethod
    def _valid_proxy(value: str) -> str:
        value = (value or "").strip()
        if not value:
            return ""
        parsed = urlsplit(value if "://" in value else "http://" + value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or not parsed.port:
            raise ValueError("أدخل عنوان بروكسي HTTP/HTTPS صالحاً مثل http://127.0.0.1:8080")
        if parsed.username or parsed.password or parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            raise ValueError("بيانات الاعتماد والمسارات غير مدعومة في إعداد البروكسي المحلي.")
        if parsed.port < 1 or parsed.port > 65535:
            raise ValueError("منفذ البروكسي خارج النطاق.")
        return f"{parsed.scheme}://{parsed.hostname}:{parsed.port}"

    def update(self, payload: dict):
        if not isinstance(payload, dict):
            raise ValueError("إعدادات الشبكة غير صالحة.")
        if "enabled" in payload:
            self.config["enabled"] = bool(payload["enabled"])
        if "auto_start_psiphon" in payload:
            self.config["auto_start_psiphon"] = bool(payload["auto_start_psiphon"])
        if "use_system_proxy" in payload:
            self.config["use_system_proxy"] = bool(payload["use_system_proxy"])
        if "proxy_url" in payload:
            self.config["proxy_url"] = self._valid_proxy(str(payload["proxy_url"]))
        if "psiphon_path" in payload:
            path = Path(str(payload["psiphon_path"])).expanduser()
            if path.suffix.lower() != ".exe" or not path.is_file():
                raise ValueError("لم يتم العثور على ملف Psiphon التنفيذي.")
            self.config["psiphon_path"] = str(path.resolve())
        self._save()
        self.apply_environment()
        return self.status()

    def _psiphon_running(self) -> bool:
        if platform.system() != "Windows":
            return False
        try:
            result = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq psiphon3.exe", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=3, check=False,
            )
            return "psiphon3.exe" in result.stdout.lower()
        except (OSError, subprocess.SubprocessError):
            return False

    def _system_proxy(self):
        if platform.system() != "Windows":
            return ""
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 r"Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings")
            enabled, _ = winreg.QueryValueEx(key, "ProxyEnable")
            value, _ = winreg.QueryValueEx(key, "ProxyServer")
            winreg.CloseKey(key)
            if not enabled or not isinstance(value, str):
                return ""
            parts = {}
            for entry in value.split(";"):
                if "=" in entry:
                    name, address = entry.split("=", 1)
                    parts[name.strip().lower()] = address.strip()
            address = parts.get("https") or parts.get("http") or (value if ":" in value else "")
            if not address:
                return ""
            if "://" not in address:
                address = "http://" + address
            return self._valid_proxy(address)
        except (OSError, ValueError, ImportError):
            return ""

    def _active_proxy(self):
        if not self.config.get("enabled"):
            return ""
        manual = self.config.get("proxy_url", "")
        if manual:
            return manual
        if self.config.get("use_system_proxy") and self._psiphon_running():
            return self._system_proxy()
        return ""

    @staticmethod
    def _probe(proxy_url: str) -> bool:
        if not proxy_url:
            return False
        try:
            parsed = urlsplit(proxy_url)
            with socket.create_connection((parsed.hostname, parsed.port), timeout=1.5):
                return True
        except (OSError, ValueError, TypeError):
            return False

    def verify_psiphon_signature(self, path: Path) -> bool:
        if platform.system() != "Windows":
            return False
        escaped = str(path).replace("'", "''")
        script = (
            "$s=Get-AuthenticodeSignature -LiteralPath '" + escaped + "'; "
            "if($s.Status -eq 'Valid' -and $s.SignerCertificate.Subject -match 'Psiphon Inc.')"
            "{exit 0}else{exit 1}"
        )
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, timeout=8, check=False,
            )
            return result.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def start_psiphon(self):
        if platform.system() != "Windows":
            raise RuntimeError("تشغيل Psiphon لسطح المكتب متاح على Windows فقط.")
        path = Path(self.config.get("psiphon_path") or "")
        if not path.is_file():
            raise FileNotFoundError("لم يتم العثور على psiphon3.exe.")
        if not self.verify_psiphon_signature(path):
            raise PermissionError("تعذر التحقق من توقيع Psiphon؛ تم إيقاف التشغيل للحماية.")
        if self._psiphon_running():
            return {"started": False, "already_running": True, "message": "Psiphon يعمل بالفعل."}
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen([str(path)], cwd=str(path.parent), close_fds=True, creationflags=flags)
        for _ in range(16):
            if self._psiphon_running():
                self.apply_environment()
                active = self._active_proxy()
                if active and self._probe(active):
                    break
            time.sleep(0.5)
        active = self._active_proxy()
        return {"started": self._psiphon_running(), "already_running": False,
                "proxy_ready": bool(active and self._probe(active)),
                "message": "تم إرسال طلب تشغيل Psiphon؛ تحقق من حالة النفق والبروكسي."}

    def start_if_enabled(self):
        if platform.system() != "Windows" or not self.config.get("auto_start_psiphon"):
            return {"started": False, "reason": "automatic startup disabled or not Windows"}
        try:
            return self.start_psiphon()
        except Exception as exc:
            return {"started": False, "error": str(exc)}

    def apply_environment(self):
        proxy = self._active_proxy()
        if proxy:
            os.environ["HTTP_PROXY"] = proxy
            os.environ["HTTPS_PROXY"] = proxy
            os.environ["http_proxy"] = proxy
            os.environ["https_proxy"] = proxy
            self._applied = proxy
        elif self._applied:
            for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
                if os.environ.get(key) == self._applied:
                    os.environ.pop(key, None)
            self._applied = None
        return bool(proxy)

    def test_connection(self):
        proxy = self._active_proxy()
        if not proxy:
            return {"ok": False, "message": "لا يوجد بروكسي نشط. شغّل Psiphon أو أدخل عنوان بروكسي صالحاً."}
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({
            "http": proxy, "https": proxy,
        }))
        try:
            with opener.open("https://www.psiphon.ca/", timeout=8) as response:
                return {"ok": 200 <= response.status < 400,
                        "status": response.status, "message": "نجح اختبار الاتصال عبر البروكسي."}
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return {"ok": False, "message": "فشل اختبار الاتصال عبر البروكسي: " + str(exc)[:180]}

    def status(self):
        running = self._psiphon_running()
        proxy = self._active_proxy()
        parsed = urlsplit(proxy) if proxy else None
        return {
            "platform": platform.system(),
            "enabled": bool(self.config.get("enabled")),
            "auto_start_psiphon": bool(self.config.get("auto_start_psiphon")),
            "psiphon_available": Path(self.config.get("psiphon_path") or "").is_file(),
            "psiphon_path": self.config.get("psiphon_path", ""),
            "psiphon_running": running,
            "proxy_active": bool(proxy and self._probe(proxy)),
            "proxy_url": proxy,
            "manual_proxy_url": self.config.get("proxy_url", ""),
            "proxy_host": parsed.hostname if parsed else "",
            "proxy_port": parsed.port if parsed else None,
            "manual_proxy_configured": bool(self.config.get("proxy_url")),
            "use_system_proxy": bool(self.config.get("use_system_proxy")),
            "scope": "F5R process only; Windows global proxy settings are not modified",
        }


