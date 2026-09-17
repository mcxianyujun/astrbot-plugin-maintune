from __future__ import annotations

import json
from pathlib import Path


class EventDeduplicator:
    def __init__(self, path: Path, limit: int = 2000):
        self.path = path
        self.limit = limit
        self.ids: list[str] = []
        if path.is_file():
            try:
                value = json.loads(path.read_text(encoding="utf-8"))
                self.ids = [item for item in value if isinstance(item, str)][-limit:]
            except Exception:
                self.ids = []

    def seen(self, event_id: str) -> bool:
        return event_id in self.ids

    def add(self, event_id: str) -> None:
        if event_id in self.ids:
            return
        self.ids.append(event_id)
        self.ids = self.ids[-self.limit:]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.ids, separators=(",", ":")), encoding="utf-8")
        temporary.replace(self.path)
