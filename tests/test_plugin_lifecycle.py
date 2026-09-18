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


def test_maintune_commands_stop_the_downstream_model_pipeline():
    source = Path(__file__).parents[1].joinpath("main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    plugin = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "MaintuneBridge"
    )
    handler = next(
        node
        for node in plugin.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "maintune_command"
    )

    assert any(
        isinstance(decorator, ast.Call)
        and isinstance(decorator.func, ast.Attribute)
        and decorator.func.attr == "regex"
        and decorator.args
        and isinstance(decorator.args[0], ast.Constant)
        and decorator.args[0].value == r"^/maintune(?:\s+.*)?$"
        for decorator in handler.decorator_list
    )

    assert any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "event"
        and node.func.attr == "stop_event"
        for node in ast.walk(handler)
    )
