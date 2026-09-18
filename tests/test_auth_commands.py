import os

import pytest

from maintune_bridge.auth import CommandContext, authorize
from maintune_bridge.commands import parse_command
from maintune_bridge.config import BridgeConfig


@pytest.mark.parametrize(
    "admin,sender,group,users,groups,expected",
    [
        (False, "100", None, set(), set(), False),
        (True, "100", None, set(), set(), True),
        (False, "100", "200", set(), set(), False),
        (True, "100", "200", set(), set(), False),
        (False, "100", None, {"100"}, set(), True),
        (False, "100", "200", {"100"}, {"200"}, True),
        (True, "100", "200", set(), {"200"}, True),
        (False, "999", "200", {"100"}, {"200"}, False),
        (False, "100", "999", {"100"}, {"200"}, False),
    ],
)
def test_permission_matrix(admin, sender, group, users, groups, expected):
    assert authorize(CommandContext(sender, admin, group), frozenset(users), frozenset(groups)) is expected


@pytest.mark.parametrize("text,action,task,decision", [
    ("/maintune help", "help", None, None),
    ("/maintune status", "status", None, None),
    ("/maintune tasks", "tasks", None, None),
    ("/maintune task abc-123", "task", "abc-123", None),
    ("/maintune implement 42", "owner_decision", "42", "implement"),
    ("/maintune reject 42", "owner_decision", "42", "reject"),
    ("/maintune defer 42", "owner_decision", "42", "defer"),
    ("maintune status", "status", None, None),
    ("maintune implement 42", "owner_decision", "42", "implement"),
])
def test_commands_are_explicit(text, action, task, decision):
    command = parse_command(text)
    assert (command.action, command.task_id, command.decision) == (action, task, decision)


@pytest.mark.parametrize("text", ["这个感觉可以", "干吧", "/maintune approve 42", "/maintune implement", "/maintune implement 42 now"])
def test_fuzzy_or_malformed_approval_is_never_accepted(text):
    command = parse_command(text)
    assert command is None or command.action == "invalid"


def test_config_uses_environment_secret(monkeypatch):
    monkeypatch.setenv("MAINTUNE_BRIDGE_TOKEN", "x" * 48)
    config = BridgeConfig.from_mapping({"maintune_url": "https://maintune.example.com", "bridge_token": "${MAINTUNE_BRIDGE_TOKEN}", "allowed_users": [], "allowed_groups": [], "notify_users": [], "notify_groups": [], "notify_events": []})
    assert config.bridge_token == "x" * 48
    assert config.platform_id == "default"
    assert config.websocket_url == "wss://maintune.example.com/api/plugins/official.astrbot-bridge/ws"
    with pytest.raises(ValueError, match="environment"):
        BridgeConfig.from_mapping({"maintune_url": "https://maintune.example.com", "bridge_token": "raw-secret", "allowed_users": [], "allowed_groups": [], "notify_users": [], "notify_groups": [], "notify_events": []})


def test_config_uses_bounded_plugin_data_secret_file(tmp_path):
    (tmp_path / "bridge-token").write_text("z" * 48, encoding="utf-8")
    values = {"maintune_url": "https://maintune.example.com", "bridge_token": "file:bridge-token", "allowed_users": [], "allowed_groups": [], "notify_users": [], "notify_groups": [], "notify_events": []}
    assert BridgeConfig.from_mapping(values, tmp_path).bridge_token == "z" * 48
    values["bridge_token"] = "file:../outside"
    with pytest.raises(ValueError, match="invalid"):
        BridgeConfig.from_mapping(values, tmp_path)


def test_config_validates_platform_instance_id(monkeypatch):
    monkeypatch.setenv("MAINTUNE_BRIDGE_TOKEN", "x" * 48)
    values = {"maintune_url": "https://maintune.example.com", "bridge_token": "${MAINTUNE_BRIDGE_TOKEN}", "platform_id": "default:bad", "allowed_users": [], "allowed_groups": [], "notify_users": [], "notify_groups": [], "notify_events": []}
    with pytest.raises(ValueError, match="platform_id"):
        BridgeConfig.from_mapping(values)
