from dataclasses import dataclass
from ipaddress import ip_address
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    root: Path
    host: str = "127.0.0.1"
    port: int = 8765
    language: str = "ar"
    workspace: Path | None = None

    @property
    def data_dir(self): return self.root / "data"
    @property
    def logs_dir(self): return self.root / "logs"
    @property
    def backups_dir(self): return self.root / "backups"
    @property
    def render_dir(self): return self.root / "renders"
    @property
    def cache_dir(self): return self.root / "cache"
    @property
    def exports_dir(self): return self.root / "exports"

    def prepare(self):
        if not 1 <= self.port <= 65535:
            raise ValueError("Port must be between 1 and 65535")
        if self.language not in {"ar", "en"}:
            raise ValueError("Unsupported language")
        if self.host == "localhost":
            pass
        else:
            try:
                if not ip_address(self.host).is_loopback:
                    raise ValueError("Only loopback binding is allowed in this release")
            except ValueError as exc:
                if "Only loopback" in str(exc):
                    raise
                raise ValueError("Only 127.0.0.1, ::1 or localhost is allowed") from exc
        for path in (
            self.data_dir, self.logs_dir, self.backups_dir, self.render_dir,
            self.cache_dir, self.exports_dir, self.workspace or self.root / "workspace",
        ):
            path.mkdir(parents=True, exist_ok=True)
