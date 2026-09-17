from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandContext:
    sender_id: str
    is_admin: bool
    group_id: str | None = None


def authorize(context: CommandContext, allowed_users: frozenset[str], allowed_groups: frozenset[str]) -> bool:
    sender_allowed = context.is_admin or context.sender_id in allowed_users
    if context.group_id:
        return context.group_id in allowed_groups and sender_allowed
    return sender_allowed
