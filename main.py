from __future__ import annotations

import asyncio
from pathlib import Path

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.star import Context, Star
from astrbot.core.utils.astrbot_path import get_astrbot_data_path

from maintune_bridge.auth import CommandContext, authorize
from maintune_bridge.client import BridgeClient
from maintune_bridge.commands import help_text, parse_command
from maintune_bridge.config import BridgeConfig
from maintune_bridge.dedupe import EventDeduplicator


class MaintuneBridge(Star):
    def __init__(self, context: Context, config: AstrBotConfig | None = None):
        super().__init__(context)
        self.context = context
        self.raw_config = config if config is not None else AstrBotConfig()
        self.config: BridgeConfig | None = None
        self.client: BridgeClient | None = None
        self.client_task: asyncio.Task | None = None

    @filter.on_astrbot_loaded()
    async def on_loaded(self):
        try:
            data = Path(get_astrbot_data_path()) / "plugin_data" / "astrbot_plugin_maintune"
            self.config = BridgeConfig.from_mapping(dict(self.raw_config), data)
            self.client = BridgeClient(self.config, EventDeduplicator(data / "event-ids.json"), self._on_event)
            self.client_task = asyncio.create_task(self.client.run())
        except Exception as error:
            logger.error("Maintune bridge configuration is invalid: %s", type(error).__name__)

    @filter.event_message_type(filter.EventMessageType.ALL)
    async def maintune_command(self, event: AstrMessageEvent):
        command = parse_command(event.get_message_str())
        if command is None:
            return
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
        text = self._format_event(event)
        results = []
        for user_id in config.notify_users:
            results.append(await self.context.send_message(f"aiocqhttp:FriendMessage:{user_id}", MessageChain().message(text)))
        for group_id in config.notify_groups:
            results.append(await self.context.send_message(f"aiocqhttp:GroupMessage:{group_id}", MessageChain().message(text)))
        return all(results) if results else True

    def _format_event(self, event: dict) -> str:
        task = event.get("task") or {}
        lines = ["[Maintune]", f"Repository: {event.get('repository') or '-'}", f"Event: {event.get('event')}"]
        if task:
            lines.extend([f"Task #{task.get('id')}", f"Status: {task.get('status')}", str(task.get("title") or "")])
        if event.get("event") == "task.waiting_for_owner" and task.get("id"):
            lines.extend(["Commands:", f"/maintune implement {task['id']}", f"/maintune reject {task['id']}", f"/maintune defer {task['id']}"])
        return "\n".join(line for line in lines if line)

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
