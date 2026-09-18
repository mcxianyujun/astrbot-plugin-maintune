from __future__ import annotations

import asyncio
from pathlib import Path

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.star import Context, Star, register
from astrbot.core.utils.astrbot_path import get_astrbot_data_path

from .maintune_bridge.auth import CommandContext, authorize
from .maintune_bridge.client import BridgeClient
from .maintune_bridge.commands import help_text, parse_command
from .maintune_bridge.config import BridgeConfig
from .maintune_bridge.dedupe import EventDeduplicator
from .maintune_bridge.presentation import format_event, notification_sessions


@register(
    "astrbot_plugin_maintune",
    "mcxianyujun",
    "Maintune notifications, task queries, and explicit Owner Decisions.",
    "0.1.0-dev",
    "https://github.com/mcxianyujun/astrbot-plugin-maintune",
)
class MaintuneBridge(Star):
    def __init__(self, context: Context, config: AstrBotConfig | None = None):
        super().__init__(context)
        self.context = context
        self.raw_config = config if config is not None else AstrBotConfig()
        self.config: BridgeConfig | None = None
        self.client: BridgeClient | None = None
        self.client_task: asyncio.Task | None = None

    async def initialize(self) -> None:
        if self.client_task and not self.client_task.done():
            return
        try:
            data = Path(get_astrbot_data_path()) / "plugin_data" / "astrbot_plugin_maintune"
            self.config = BridgeConfig.from_mapping(dict(self.raw_config), data)
            self.client = BridgeClient(self.config, EventDeduplicator(data / "event-ids.json"), self._on_event)
            self.client_task = asyncio.create_task(self.client.run(), name="maintune_bridge_client")
            logger.info("Maintune bridge client started.")
        except Exception as error:
            logger.error("Maintune bridge configuration is invalid: %s", type(error).__name__)

    @filter.regex(r"^maintune(?:\s+.*)?$")
    async def maintune_command(self, event: AstrMessageEvent):
        command = parse_command(event.get_message_str())
        if command is None:
            return
        event.stop_event()
        group_id = str(event.get_group_id() or "") or None
        config = self.config
        if not config or not authorize(CommandContext(str(event.get_sender_id()), event.is_admin(), group_id), config.allowed_users, config.allowed_groups):
            yield event.plain_result("Maintune command denied.")
            return
        if command.action == "help":
            yield event.plain_result(help_text())
            return
        if command.action == "invalid":
            yield event.plain_result("Invalid Maintune command. Use /maintune help.")
            return
        if not self.client:
            yield event.plain_result("Maintune bridge is unavailable.")
            return
        try:
            if command.action == "owner_decision":
                data = await self.client.request("owner_decision", {"task_id": command.task_id, "decision": command.decision})
            elif command.action == "task":
                data = await self.client.request("task", {"task_id": command.task_id})
            else:
                data = await self.client.request(command.action)
            yield event.plain_result(self._format_response(command.action, data))
        except Exception as error:
            logger.warning("Maintune bridge request failed: %s", type(error).__name__)
            yield event.plain_result("Maintune request failed; check bridge status.")

    async def _on_event(self, event: dict) -> bool:
        config = self.config
        if not config or event.get("event") not in config.notify_events:
            return True
        event_id = str(event.get("event_id", ""))[:80]
        logger.info("Maintune event received: type=%s id=%s", str(event.get("event", ""))[:80], event_id)
        text = format_event(event)
        results = []
        for session in notification_sessions(config):
            results.append(await self.context.send_message(session, MessageChain().message(text)))
        delivered = all(results) if results else True
        logger.info("Maintune notification result: event_id=%s destinations=%d delivered=%s", event_id, len(results), delivered)
        return delivered

    def _format_response(self, action: str, data) -> str:
        if action == "status":
            counts = (data or {}).get("counts", {})
            return f"Maintune: running={counts.get('running', 0)}, waiting_for_owner={counts.get('waiting_for_owner', 0)}, failed={counts.get('failed', 0)}"
        if action == "tasks":
            return "\n".join(f"{item.get('id')} · {item.get('status')} · {item.get('repository')} #{item.get('number')}" for item in (data or [])) or "No Maintune tasks."
        if action == "task":
            return f"Task {data.get('id')}\n{data.get('repository')} #{data.get('number')}\nStatus: {data.get('status')}\n{data.get('summary', '')}"
        return f"Owner decision accepted: {(data or {}).get('action', '')}"

    async def terminate(self):
        if self.client:
            await self.client.stop()
        if self.client_task:
            self.client_task.cancel()
            await asyncio.gather(self.client_task, return_exceptions=True)
        self.client = None
        self.client_task = None
