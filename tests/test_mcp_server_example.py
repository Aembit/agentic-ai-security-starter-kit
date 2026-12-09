"""Tests for 07-agent-deployment/mcp_server_example.py against the locked fastmcp."""

import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("fastmcp")

EXAMPLE = Path(__file__).resolve().parent.parent / "07-agent-deployment" / "mcp_server_example.py"


def load_example(monkeypatch, **env):
    """Import the example fresh, since it reads its settings from the environment on import."""
    for name in ("MOCK_MODE", "MCP_HOST", "MCP_PORT"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    spec = importlib.util.spec_from_file_location("mcp_server_example", EXAMPLE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_settings_default_to_localhost(monkeypatch):
    example = load_example(monkeypatch)
    assert (example.HOST, example.PORT, example.MOCK_MODE) == ("127.0.0.1", 8000, False)


def test_settings_read_the_environment(monkeypatch):
    example = load_example(monkeypatch, MOCK_MODE="yes", MCP_HOST="0.0.0.0", MCP_PORT="9001")
    assert (example.HOST, example.PORT, example.MOCK_MODE) == ("0.0.0.0", 9001, True)


def test_mock_mode_builds_a_server_without_auth(monkeypatch):
    server = load_example(monkeypatch, MOCK_MODE="true").create_server()
    assert server.name == "Secure MCP Server Demo (MOCK MODE)"
    assert server.auth is None


def test_aembit_mode_builds_a_server_with_aembit_auth(monkeypatch):
    monkeypatch.setenv("AEMBIT_TENANT_ID", "abc123")
    server = load_example(monkeypatch).create_server()
    assert server.name == "Secure MCP Server Demo"
    assert [str(url) for url in server.auth.authorization_servers] == ["https://abc123.mcp.useast2.aembit.io/"]


def test_create_server_returns_none_without_fastmcp(monkeypatch):
    example = load_example(monkeypatch)
    monkeypatch.setattr(example, "FASTMCP_AVAILABLE", False)
    assert example.create_server() is None


def test_main_runs_the_server_on_the_configured_address(monkeypatch, capsys):
    example = load_example(monkeypatch, MOCK_MODE="true", MCP_PORT="9002")
    calls = []

    class FakeServer:
        def run(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.setattr(example, "create_server", FakeServer)
    example.main()
    assert calls == [{"transport": "streamable-http", "host": "127.0.0.1", "port": 9002}]
    assert "MOCK MODE" in capsys.readouterr().out


def test_main_names_the_aembit_setup_outside_mock_mode(monkeypatch, capsys):
    example = load_example(monkeypatch)

    class FakeServer:
        def run(self, **kwargs):
            pass

    monkeypatch.setattr(example, "create_server", FakeServer)
    example.main()
    assert "Aembit OAuth 2.1" in capsys.readouterr().out


def test_main_gives_the_locked_install_when_no_server_starts(monkeypatch, capsys):
    example = load_example(monkeypatch)
    monkeypatch.setattr(example, "create_server", lambda: None)
    example.main()
    out = capsys.readouterr().out
    assert "uv sync --locked --extra mcp" in out
    assert "pip install" not in out
