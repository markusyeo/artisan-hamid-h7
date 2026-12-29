import errno
import logging
import sys
from pathlib import Path

import pytest

import main
from src.ble_client import BLEClient
from src.websocket_server import WebSocketServer


async def test_port_in_use_exits_without_touching_bluetooth(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def port_taken(self: object) -> None:
        raise OSError(errno.EADDRINUSE, "address already in use")

    async def must_not_scan(self: object) -> None:
        raise AssertionError("Bluetooth started although the port was taken")

    monkeypatch.setattr(sys, "argv", ["main.py"])
    monkeypatch.setattr(main, "stop_on_signals", lambda: None)
    monkeypatch.setattr(WebSocketServer, "start", port_taken)
    monkeypatch.setattr(BLEClient, "run", must_not_scan)

    assert await main.main() == 1
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(errors) == 1
    assert "already in use" in errors[0].getMessage()
    assert errors[0].exc_info is None


def test_version_is_the_same_everywhere() -> None:
    pyproject = (Path(__file__).parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    assert f'\nversion = "{main.__version__}"\n' in pyproject
