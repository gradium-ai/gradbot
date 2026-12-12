"""Tests for the optional Keenable ``objective`` argument of ``web_search``.

Run from this directory with ``pytest tests``. No network access and no
gradbot wheel are needed: HTTP is mocked and gradbot is stubbed.
"""

from __future__ import annotations

import asyncio
import json
import sys
import types
from pathlib import Path
from unittest import mock

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import keenable_search as ks  # noqa: E402

_REAL_CLIENT = httpx.AsyncClient


def _run_search(monkeypatch, **kwargs):
    """Call keenable_search against a mock transport; return the request body."""
    monkeypatch.setenv("KEENABLE_API_KEY", "test-key")
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"results": []})

    monkeypatch.setattr(
        ks.httpx,
        "AsyncClient",
        lambda **kw: _REAL_CLIENT(transport=httpx.MockTransport(handler), **kw),
    )
    asyncio.run(ks.keenable_search("rust async", **kwargs))
    assert len(seen) == 1
    return seen[0].content


def test_request_is_unchanged_without_objective(monkeypatch):
    # Byte-identical to what the client sent before the objective existed.
    expected = httpx.Request(
        "POST", ks.KEENABLE_API_URL, json={"query": "rust async", "mode": "realtime"}
    ).content
    assert _run_search(monkeypatch) == expected
    assert _run_search(monkeypatch, objective=None) == expected


@pytest.mark.parametrize("blank", ["", "   ", "\n\t ", 5, ["x"]])
def test_blank_or_non_string_objective_is_not_sent(monkeypatch, blank):
    body = json.loads(_run_search(monkeypatch, objective=blank))
    assert body == {"query": "rust async", "mode": "realtime"}


def test_objective_is_trimmed_and_forwarded(monkeypatch):
    body = json.loads(_run_search(monkeypatch, objective="  Find tokio docs.  "))
    assert body == {
        "query": "rust async",
        "mode": "realtime",
        "objective": "Find tokio docs.",
    }


def test_objective_is_capped_at_1000_characters(monkeypatch):
    body = json.loads(_run_search(monkeypatch, objective="é" * 1500))
    assert body["objective"] == "é" * 1000
    # Trailing whitespace exposed by the cut is trimmed too.
    body = json.loads(_run_search(monkeypatch, objective="a" * 999 + "  b"))
    assert body["objective"] == "a" * 999


@pytest.fixture()
def demo_main(monkeypatch):
    """Import main.py with gradbot stubbed (the real one is a Rust wheel)."""
    stub = mock.MagicMock()
    stub.ToolDef = lambda **kw: types.SimpleNamespace(**kw)
    monkeypatch.setitem(sys.modules, "gradbot", stub)
    monkeypatch.delitem(sys.modules, "main", raising=False)
    import main

    yield main
    sys.modules.pop("main", None)


def test_tool_schema_has_optional_objective(demo_main):
    (tool,) = demo_main.TOOLS
    params = json.loads(tool.parameters_json)
    assert set(params["properties"]) == {"query", "objective"}
    assert params["required"] == ["query"]
    desc = params["properties"]["objective"]["description"]
    assert desc.startswith("Strongly encouraged: always fill this in.")
    assert desc.endswith("At most 1,000 characters.")


class _Handle:
    name = "web_search"

    def __init__(self, args):
        self.args = args
        self.sent = []

    async def send(self, payload):
        self.sent.append(payload)

    async def send_error(self, message):
        self.sent.append(message)


class _Socket:
    async def send_json(self, payload):
        pass


def _call_tool(demo_main, args):
    captured = {}

    async def fake_search(query, limit=5, objective=None):
        captured.update(query=query, limit=limit, objective=objective)
        return []

    with mock.patch.object(demo_main, "keenable_search", fake_search):
        asyncio.run(demo_main.handle_tool_call(_Handle(args), None, _Socket()))
    return captured


def test_handler_forwards_the_models_objective_only(demo_main):
    got = _call_tool(demo_main, {"query": "tokio", "objective": "Find the docs."})
    assert got == {"query": "tokio", "limit": 5, "objective": "Find the docs."}


def test_handler_never_derives_an_objective_from_the_query(demo_main):
    got = _call_tool(demo_main, {"query": "tokio"})
    assert got["objective"] is None
