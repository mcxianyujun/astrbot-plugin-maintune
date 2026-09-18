from __future__ import annotations

import re
from dataclasses import dataclass


TASK_ID = re.compile(r"^[A-Za-z0-9-]{1,100}$")


@dataclass(frozen=True)
class Command:
    action: str
    task_id: str | None = None
    decision: str | None = None


def parse_command(text: str) -> Command | None:
    parts = text.strip().split()
    if not parts or parts[0].lower() not in {"/maintune", "maintune"}:
        return None
    if len(parts) == 2 and parts[1] in {"help", "status", "tasks"}:
        return Command(parts[1])
    if len(parts) == 3 and parts[1] == "task" and TASK_ID.fullmatch(parts[2]):
        return Command("task", task_id=parts[2])
    if len(parts) == 3 and parts[1] in {"implement", "reject", "defer"} and TASK_ID.fullmatch(parts[2]):
        return Command("owner_decision", task_id=parts[2], decision=parts[1])
    return Command("invalid")


def help_text() -> str:
    return "\n".join([
        "Maintune commands:",
        "/maintune help",
        "/maintune status",
        "/maintune tasks",
        "/maintune task <task_id>",
        "/maintune implement <task_id>",
        "/maintune reject <task_id>",
        "/maintune defer <task_id>",
    ])
