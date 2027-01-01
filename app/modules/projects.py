import re
from pathlib import Path
from app.database.store import Store

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,59}$")

class ProjectManager:
    def __init__(self, workspace: Path, store: Store):
        self.workspace = workspace.resolve()
        self.store = store
        self.workspace.mkdir(parents=True, exist_ok=True)

    def create(self, name: str):
        clean = name.strip()
        if not NAME_RE.fullmatch(clean) or clean in {".", ".."}:
            raise ValueError("Use 1-60 letters, numbers, spaces, dots, underscores or hyphens.")
        target = (self.workspace / clean).resolve()
        if target.parent != self.workspace: raise ValueError("Invalid project path.")
        if target.exists(): raise FileExistsError("Project already exists.")
        target.mkdir()
        try:
            for folder in ("src", "tests", "docs"): (target / folder).mkdir()
            (target / "README.md").write_text("# " + clean + "\n\nCreated by F5R TERMUX TOOLS.\n", encoding="utf-8")
            self.store.add_project(clean, str(target))
        except Exception:
            import shutil
            shutil.rmtree(target, ignore_errors=True)
            raise
        self.store.add_event("Project created: " + clean)
        return {"name": clean, "path": str(target)}
