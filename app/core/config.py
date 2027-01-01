from dataclasses import dataclass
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

    def prepare(self):
        if not 1 <= self.port <= 65535: raise ValueError("Invalid port")
        if self.language not in {"ar", "en"}: raise ValueError("Invalid language")
        for path in (self.data_dir, self.logs_dir, self.backups_dir,
                     self.workspace or self.root / "workspace"):
            path.mkdir(parents=True, exist_ok=True)
