from maintune_bridge.commands import help_text, parse_command
from maintune_bridge.presentation import format_event, format_status, format_task, format_tasks


TASK = {
    "id": "f1d4ae5a-1111-2222-3333-444444444444",
    "ref": "f1d4ae5a",
    "kind": "pull_request",
    "number": 7,
    "status": "running",
    "repository": "example/repo",
    "title": "Improve bridge",
}


def test_notification_prefers_issue_number_title_and_short_reference():
    event_task = {**TASK, "kind": "issue", "number": 15, "status": "waiting_for_owner"}
    text = format_event({"event": "task.waiting_for_owner", "repository": "example/repo", "task": event_task, "data": {"reason": "Owner 已暂缓审查，Reviewer 未启动。"}})
    assert "[Maintune · 等待决策]" in text
    assert "任务：Issue #15 · Improve bridge" in text
    assert "状态：等待 Owner 决策" in text
    assert "Owner 已暂缓审查" in text
    assert "/maintune implement f1d4ae5a" in text
    assert TASK["id"] not in text


def test_query_responses_are_human_readable_and_hide_internal_uuid():
    status = format_status({"counts": {"running": 2, "waiting_for_owner": 1, "failed": 0}})
    listing = format_tasks([TASK])
    detail = format_task(TASK)
    assert "处理中：2" in status and "waiting_for_owner" not in status
    assert "PR #7 · 处理中" in listing and "引用 f1d4ae5a" in listing
    assert "任务引用：f1d4ae5a" in detail
    assert TASK["id"] not in listing and TASK["id"] not in detail


def test_help_prefers_short_reference_and_full_uuid_remains_compatible():
    assert "<任务引用>" in help_text() and "自然语言" in help_text()
    command = parse_command(f"/maintune implement {TASK['id']}")
    assert command.task_id == TASK["id"] and command.decision == "implement"
