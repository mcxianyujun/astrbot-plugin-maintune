import ast
from pathlib import Path


def test_bridge_starts_from_astrbot_plugin_initialize_lifecycle():
    source = Path(__file__).parents[1].joinpath("main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    plugin = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "MaintuneBridge"
    )
    methods = {
        node.name: node for node in plugin.body if isinstance(node, ast.AsyncFunctionDef)
    }

    assert "initialize" in methods
    assert "on_loaded" not in methods
