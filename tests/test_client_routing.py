import asyncio
import json

from maintune_bridge.client import BridgeClient, PROTOCOL
from maintune_bridge.config import BridgeConfig
from maintune_bridge.dedupe import EventDeduplicator
from maintune_bridge.presentation import format_event, notification_sessions


def config() -> BridgeConfig:
    return BridgeConfig(
        "https://maintune.example.com",
        "x" * 48,
        "default",
        frozenset(),
        frozenset(),
        frozenset({"300", "100"}),
        frozenset({"400", "200"}),
        frozenset({"task.waiting_for_owner"}),
    )


class FakeWebSocket:
    def __init__(self, messages=()):
        self.messages = list(messages)
        self.sent = []
        self.closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def send(self, value):
        self.sent.append(json.loads(value))

    async def recv(self):
        return json.dumps({"protocol": PROTOCOL, "type": "hello"})

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self.messages:
            raise StopAsyncIteration
        return json.dumps(self.messages.pop(0))

    async def close(self):
        self.closed = True


def test_reconnects_after_transport_failure(tmp_path):
    attempts = 0
    websocket = FakeWebSocket()

    async def connector():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise ConnectionError("temporary")
        if attempts == 2:
            return websocket
        client.stop_event.set()
        raise ConnectionError("stop")

    async def on_event(event):
        return True

    client = BridgeClient(config(), EventDeduplicator(tmp_path / "events.json"), on_event, connector, initial_retry=0, max_retry=0, retry_jitter=0)
    asyncio.run(client.run())
    assert attempts == 3
    assert websocket.sent[0]["type"] == "authenticate"
    assert websocket.sent[0]["token"] == "x" * 48


def test_duplicate_event_is_acked_but_not_resent(tmp_path):
    event = {
        "protocol": "maintune.plugin.v1",
        "event": "task.waiting_for_owner",
        "event_id": "evt_" + "a" * 32,
        "timestamp": "2026-09-18T00:00:00Z",
        "repository": "example/repo",
        "task": {"id": "42", "status": "waiting_for_owner", "title": "Choose"},
        "data": {},
    }
    messages = [
        {"protocol": PROTOCOL, "type": "event", "event": event},
        {"protocol": PROTOCOL, "type": "event", "event": event},
    ]
    websocket = FakeWebSocket(messages)
    received = []

    async def on_event(value):
        received.append(value)
        return True

    async def scenario():
        client = BridgeClient(config(), EventDeduplicator(tmp_path / "events.json"), on_event)
        client.websocket = websocket
        await client._receive(websocket)

    asyncio.run(scenario())
    assert received == [event]
    assert [item["type"] for item in websocket.sent] == ["ack", "ack"]


def test_notification_destinations_are_separate_and_deterministic():
    assert notification_sessions(config()) == [
        "default:FriendMessage:100",
        "default:FriendMessage:300",
        "default:GroupMessage:200",
        "default:GroupMessage:400",
    ]
    text = format_event(
        {
            "event": "task.waiting_for_owner",
            "repository": "example/repo",
            "task": {"id": "42", "status": "waiting_for_owner", "title": "Choose"},
        }
    )
    assert "/maintune implement 42" in text
    assert "/maintune reject 42" in text
    assert "/maintune defer 42" in text
