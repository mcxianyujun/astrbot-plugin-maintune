from __future__ import annotations

from typing import Any

from .config import BridgeConfig


def notification_sessions(config: BridgeConfig) -> list[str]:
    users = [f"{config.platform_id}:FriendMessage:{item}" for item in sorted(config.notify_users)]
    groups = [f"{config.platform_id}:GroupMessage:{item}" for item in sorted(config.notify_groups)]
    return users + groups


def format_event(event: dict[str, Any]) -> str:
    task = event.get("task") if isinstance(event.get("task"), dict) else {}
    lines = [
        "[Maintune]",
        f"Repository: {event.get('repository') or '-'}",
        f"Event: {event.get('event') or '-'}",
    ]
    if task:
        lines.extend(
            [
                f"Task #{task.get('id')}",
                f"Status: {task.get('status')}",
                str(task.get("title") or ""),
            ]
        )
    if event.get("event") == "task.waiting_for_owner" and task.get("id"):
        lines.extend(
            [
                "Commands:",
                f"/maintune implement {task['id']}",
                f"/maintune reject {task['id']}",
                f"/maintune defer {task['id']}",
            ]
        )
    return "\n".join(line for line in lines if line)
