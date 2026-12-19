from __future__ import annotations
import json, time
from pathlib import Path
from typing import Dict

PERMISSIONS = [
    "screen-capture", "microphone", "camera", "mouse-keyboard",
    "browser-sessions", "local-files", "clipboard", "applications",
    "terminal-powershell", "network-resources",
]

class PermissionManager:
    def __init__(self, store: Path):
        self.store = store
        self.state: Dict[str, bool] = {p: False for p in PERMISSIONS}
        self._load()

    def _load(self):
        try:
            data = json.loads(self.store.read_text())
            for k, v in (data or {}).items():
                if k in self.state:
                    self.state[k] = bool(v)
        except Exception:
            pass

    def _save(self):
        self.store.parent.mkdir(parents=True, exist_ok=True)
        self.store.write_text(json.dumps(self.state, indent=2))

    def list(self) -> Dict[str, bool]:
        return dict(self.state)

    def get(self, pid: str) -> bool:
        return bool(self.state.get(pid, False))

    def set(self, pid: str, value: bool) -> bool:
        if pid not in self.state:
            return False
        self.state[pid] = bool(value)
        self._save()
        return True

    def revoke_all(self):
        for p in self.state:
            self.state[p] = False
        self._save()

class RiskClassifier:
    LOW = {"open-app", "read-screen", "navigate-public", "search", "scroll", "read-doc"}
    MEDIUM = {"type-form", "download", "edit-doc", "change-settings", "move-file", "rename-file"}
    HIGH = {"delete-file", "send-email", "submit-application", "purchase", "upload-private", "run-script", "run-command", "install-software", "change-security", "modify-system"}

    @staticmethod
    def classify(action: str) -> str:
        a = action.lower()
        if a in RiskClassifier.HIGH or any(h in a for h in ("delete", "send", "submit", "purchase", "upload", "run ", "install", "security", "system")):
            return "high"
        if a in RiskClassifier.MEDIUM or any(m in a for m in ("type", "download", "edit", "settings", "move", "rename")):
            return "medium"
        return "low"

class EmergencyStop:
    """Independent of AI reasoning. Holds a flag checked by all executors."""
    def __init__(self):
        self.active = False
        self._listeners = []

    def trigger(self):
        self.active = True
        for cb in list(self._listeners):
            try: cb()
            except Exception: pass

    def resume(self):
        self.active = False

    def is_active(self) -> bool:
        return self.active

    def on_trigger(self, cb):
        self._listeners.append(cb)

class AuditLog:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, action, permission=None, status="ok", result=None, risk=None):
        import datetime
        entry = {
            "time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "action": action,
            "permission": permission,
            "status": status,
            "result": (str(result)[:500] if result is not None else None),
            "risk": risk,
        }
        with self.path.open("a") as f:
            f.write(json.dumps(entry) + "\n")
        return entry

    def recent(self, n=50):
        if not self.path.exists():
            return []
        lines = self.path.read_text().splitlines()
        out = []
        for ln in lines[-n:]:
            try: out.append(json.loads(ln))
            except Exception: pass
        return out
