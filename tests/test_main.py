import errno
import logging
import sys

import pytest

import main


async def test_port_in_use_exits_without_touching_bluetooth(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def port_taken(self: object) -> None:
        raise OSError(errno.EADDRINUSE, "address already in use")

    async def must_not_scan(self: object) -> None:
        raise AssertionError("Bluetooth started although the port was taken")

    monkeypatch.setattr(sys, "argv", ["main.py"])
    monkeypatch.setattr(main.WebSocketServer, "start", port_taken)
    monkeypatch.setattr(main.BLEClient, "run", must_not_scan)

    assert await main.main() == 1
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(errors) == 1
    assert "already in use" in errors[0].getMessage()
    assert errors[0].exc_info is None
