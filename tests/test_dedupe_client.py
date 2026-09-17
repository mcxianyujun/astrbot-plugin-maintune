import asyncio
from pathlib import Path

from maintune_bridge.dedupe import EventDeduplicator


def test_event_dedupe_persists_across_restart(tmp_path):
    path = tmp_path / "ids.json"
    first = EventDeduplicator(path)
    assert not first.seen("evt_1")
    first.add("evt_1")
    assert first.seen("evt_1")
    assert EventDeduplicator(path).seen("evt_1")


def test_duplicate_add_does_not_duplicate_storage(tmp_path):
    path = tmp_path / "ids.json"
    dedupe = EventDeduplicator(path)
    dedupe.add("evt_1")
    dedupe.add("evt_1")
    assert dedupe.ids == ["evt_1"]
