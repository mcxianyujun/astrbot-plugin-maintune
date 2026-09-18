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
        "[Maintune 命令]",
        "",
        "/maintune help",
        "/maintune status",
        "/maintune tasks",
        "/maintune task <任务引用>",
        "/maintune implement <任务引用>",
        "/maintune reject <任务引用>",
        "/maintune defer <任务引用>",
        "",
        "任务引用可使用通知中显示的短引用，也兼容完整任务 ID。",
        "Owner 决策只接受以上明确命令，不会从自然语言中推断。",
    ])
