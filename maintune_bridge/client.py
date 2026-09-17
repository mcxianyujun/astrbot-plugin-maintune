from __future__ import annotations

import asyncio
import json
import random
import time
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from .config import BridgeConfig
from .dedupe import EventDeduplicator


PROTOCOL = "maintune.astrbot.v1"
EventHandler = Callable[[dict[str, Any]], Awaitable[bool]]


class BridgeClient:
    def __init__(
        self,
        config: BridgeConfig,
        dedupe: EventDeduplicator,
        on_event: EventHandler,
        connector=None,
        *,
        initial_retry: float = 1.0,
        max_retry: float = 60.0,
        retry_jitter: float = 0.25,
    ):
        self.config = config
        self.dedupe = dedupe
        self.on_event = on_event
        self.connector = connector or self._connect
        self.pending: dict[str, asyncio.Future] = {}
        self.websocket = None
        self.stop_event = asyncio.Event()
        self.connected = False
        self.initial_retry = initial_retry
        self.max_retry = max_retry
        self.retry_jitter = retry_jitter

    async def _connect(self):
        from websockets.asyncio.client import connect
        return await connect(self.config.websocket_url, max_size=1024 * 1024, ping_interval=20, ping_timeout=20, open_timeout=10)

    async def run(self) -> None:
        delay = self.initial_retry
        while not self.stop_event.is_set():
            try:
                websocket = await self.connector()
                async with websocket:
                    self.websocket = websocket
                    await websocket.send(json.dumps({"protocol": PROTOCOL, "type": "authenticate", "token": self.config.bridge_token, "instance": "astrbot", "timestamp": time.time()}))
                    first = json.loads(await asyncio.wait_for(websocket.recv(), 10))
                    if first.get("protocol") != PROTOCOL or first.get("type") != "hello":
                        raise RuntimeError("Bridge authentication failed")
                    self.connected = True
                    delay = self.initial_retry
                    await self._receive(websocket)
            except asyncio.CancelledError:
                raise
            except Exception:
                self.connected = False
                self.websocket = None
                try:
                    await asyncio.wait_for(self.stop_event.wait(), delay + random.random() * self.retry_jitter)
                except TimeoutError:
                    pass
                delay = min(delay * 2, self.max_retry)

    async def stop(self) -> None:
        self.stop_event.set()
        if self.websocket:
            await self.websocket.close()

    async def request(self, action: str, params: dict[str, Any] | None = None, timeout: float = 15) -> Any:
        if not self.connected or not self.websocket:
            raise RuntimeError("Maintune bridge is disconnected")
        request_id = "req_" + uuid.uuid4().hex
        future = asyncio.get_running_loop().create_future()
        self.pending[request_id] = future
        await self.websocket.send(json.dumps({"protocol": PROTOCOL, "type": "request", "request_id": request_id, "action": action, "params": params or {}, "timestamp": time.time()}))
        try:
            return await asyncio.wait_for(future, timeout)
        finally:
            self.pending.pop(request_id, None)

    async def _receive(self, websocket) -> None:
        async for raw in websocket:
            if not isinstance(raw, str) or len(raw.encode("utf-8")) > 1024 * 1024:
                continue
            try:
                message = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if message.get("protocol") != PROTOCOL:
                continue
            message_type = message.get("type")
            if message_type in {"response", "error"}:
                future = self.pending.get(str(message.get("request_id", "")))
                if future and not future.done():
                    if message_type == "error":
                        future.set_exception(RuntimeError(str(message.get("code", "Bridge error"))))
                    else:
                        future.set_result(message.get("data"))
            elif message_type == "event":
                event = message.get("event") if isinstance(message.get("event"), dict) else {}
                event_id = str(event.get("event_id", ""))
                if not event_id:
                    continue
                if self.dedupe.seen(event_id):
                    await self._ack(event_id)
                    continue
                if await self.on_event(event):
                    self.dedupe.add(event_id)
                    await self._ack(event_id)
            elif message_type == "heartbeat":
                await websocket.send(json.dumps({"protocol": PROTOCOL, "type": "heartbeat", "request_id": message.get("request_id"), "timestamp": time.time()}))

    async def _ack(self, event_id: str) -> None:
        if self.websocket:
            await self.websocket.send(json.dumps({"protocol": PROTOCOL, "type": "ack", "event_id": event_id, "timestamp": time.time()}))
