from __future__ import annotations

from typing import Any

from .config import BridgeConfig


EVENT_LABELS = {
    "task.created": "新任务",
    "task.started": "开始维护",
    "task.waiting_for_owner": "等待决策",
    "task.completed": "任务完成",
    "task.failed": "任务失败",
    "issue.triaged": "Issue 已分类",
    "pr.created": "已创建 PR",
    "pr.reviewed": "PR 已审核",
    "pr.changes_requested": "PR 需要修改",
    "pr.merged": "PR 已合并",
    "ci.failed": "CI 失败",
    "ci.passed": "CI 通过",
}

STATUS_LABELS = {
    "queued": "排队中",
    "running": "处理中",
    "waiting_for_owner": "等待 Owner 决策",
    "waiting_for_contributor": "等待贡献者修改",
    "completed": "已完成",
    "approved": "已批准",
    "merged": "已合并",
    "failed": "失败",
    "failed_agent": "代理执行失败",
    "failed_environment": "运行环境失败",
    "failed_tests": "测试失败",
    "closed": "已关闭",
}


def notification_sessions(config: BridgeConfig) -> list[str]:
    users = [f"{config.platform_id}:FriendMessage:{item}" for item in sorted(config.notify_users)]
    groups = [f"{config.platform_id}:GroupMessage:{item}" for item in sorted(config.notify_groups)]
    return users + groups


def friendly_status(value: Any) -> str:
    text = str(value or "unknown")
    return STATUS_LABELS.get(text, text.replace("_", " "))


def task_reference(task: dict[str, Any]) -> str:
    reference = str(task.get("ref") or task.get("id") or "").strip()
    return reference if len(reference) <= 12 else reference[:8]


def task_label(task: dict[str, Any]) -> str:
    number = task.get("number")
    kind = str(task.get("kind") or "").lower()
    if number is not None:
        prefix = "PR" if kind in {"pr", "pull_request"} else "Issue"
        return f"{prefix} #{number}"
    reference = task_reference(task)
    return f"任务 {reference}" if reference else "任务"


def format_event(event: dict[str, Any]) -> str:
    task = event.get("task") if isinstance(event.get("task"), dict) else {}
    event_name = str(event.get("event") or "")
    label = EVENT_LABELS.get(event_name, "状态更新")
    lines = [
        f"[Maintune · {label}]",
        "",
        f"仓库：{event.get('repository') or '—'}",
    ]
    if task:
        title = str(task.get("title") or "").strip()
        lines.append(f"任务：{task_label(task)}{f' · {title}' if title else ''}")
        lines.append(f"状态：{friendly_status(task.get('status'))}")
    reason = (event.get("data") or {}).get("reason") if isinstance(event.get("data"), dict) else None
    if reason:
        lines.extend(["", str(reason)])
    if event_name == "task.waiting_for_owner" and task_reference(task):
        reference = task_reference(task)
        lines.extend(
            [
                "",
                "可用命令：",
                f"/maintune implement {reference}",
                f"/maintune reject {reference}",
                f"/maintune defer {reference}",
            ]
        )
    return "\n".join(lines)


def format_status(data: dict[str, Any] | None) -> str:
    counts = (data or {}).get("counts", {})
    return "\n".join([
        "[Maintune 状态]",
        "",
        f"处理中：{counts.get('running', 0)}",
        f"等待 Owner 决策：{counts.get('waiting_for_owner', 0)}",
        f"失败：{counts.get('failed', 0)}",
    ])


def format_tasks(data: list[dict[str, Any]] | None) -> str:
    if not data:
        return "当前没有 Maintune 任务。"
    lines = ["[Maintune 任务]", ""]
    for item in data:
        title = str(item.get("title") or "").strip()
        lines.append(f"{task_label(item)} · {friendly_status(item.get('status'))}")
        lines.append(f"{item.get('repository') or '—'} · 引用 {task_reference(item)}")
        if title:
            lines.append(title)
        lines.append("")
    return "\n".join(lines).rstrip()


def format_task(data: dict[str, Any] | None) -> str:
    task = data or {}
    title = str(task.get("title") or task.get("summary") or "").strip()
    lines = [
        "[Maintune 任务详情]",
        "",
        f"任务：{task_label(task)}{f' · {title}' if title else ''}",
        f"仓库：{task.get('repository') or '—'}",
        f"状态：{friendly_status(task.get('status'))}",
        f"任务引用：{task_reference(task) or '—'}",
    ]
    return "\n".join(lines)


def format_owner_decision(data: dict[str, Any] | None) -> str:
    labels = {"implement": "实施", "reject": "拒绝并关闭", "defer": "暂缓"}
    action = str((data or {}).get("action") or "")
    return f"Owner 决策已提交：{labels.get(action, action or '已接受')}。"
