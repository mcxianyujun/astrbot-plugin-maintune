from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


ENV_REFERENCE = re.compile(r"^\$\{([A-Z][A-Z0-9_]{0,127})\}$")
PLATFORM_ID = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")


def _ids(value: Any) -> frozenset[str]:
    if not isinstance(value, list) or len(value) > 500:
        raise ValueError("ID lists must contain at most 500 entries")
    result = frozenset(str(item).strip() for item in value if str(item).strip())
    if any(not item.isdigit() or len(item) > 32 for item in result):
        raise ValueError("QQ user and group IDs must be numeric")
    return result


@dataclass(frozen=True)
class BridgeConfig:
    maintune_url: str
    bridge_token: str
    platform_id: str
    allowed_users: frozenset[str]
    allowed_groups: frozenset[str]
    notify_users: frozenset[str]
    notify_groups: frozenset[str]
    notify_events: frozenset[str]

    @classmethod
    def from_mapping(cls, value: dict[str, Any], secret_root: Path | None = None) -> "BridgeConfig":
        url = str(value.get("maintune_url", "")).rstrip("/")
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("maintune_url must be an HTTPS URL without credentials, query, or fragment")
        reference = str(value.get("bridge_token", ""))
        match = ENV_REFERENCE.fullmatch(reference)
        if match:
            token = os.environ.get(match.group(1), "")
        elif reference.startswith("file:") and secret_root is not None:
            filename = reference.removeprefix("file:")
            if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", filename):
                raise ValueError("bridge_token file reference is invalid")
            path = (secret_root.resolve() / filename).resolve()
            if path.parent != secret_root.resolve() or not path.is_file():
                raise ValueError("Bridge Token file is missing")
            token = path.read_text(encoding="utf-8").strip()
        else:
            raise ValueError("bridge_token must be an environment or plugin-data file reference")
        if len(token) < 32:
            raise ValueError("Bridge Token environment variable is missing or invalid")
        platform_id = str(value.get("platform_id", "default")).strip()
        if not PLATFORM_ID.fullmatch(platform_id):
            raise ValueError("platform_id must name an AstrBot platform instance")
        events = value.get("notify_events", [])
        if not isinstance(events, list) or any(not isinstance(item, str) or len(item) > 80 for item in events):
            raise ValueError("notify_events must be a string list")
        return cls(url, token, platform_id, _ids(value.get("allowed_users", [])), _ids(value.get("allowed_groups", [])), _ids(value.get("notify_users", [])), _ids(value.get("notify_groups", [])), frozenset(events))

    @property
    def websocket_url(self) -> str:
        return ("wss://" + self.maintune_url.removeprefix("https://") + "/api/plugins/official.astrbot-bridge/ws")
