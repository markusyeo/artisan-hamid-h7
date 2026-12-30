import asyncio
import socket
from collections.abc import AsyncIterator, Callable

import pytest

from src import machine
from src.bridge import Bridge
from tests import fake_roaster
from tests.fake_roaster import FakeRoaster


@pytest.fixture
def roaster(monkeypatch: pytest.MonkeyPatch) -> FakeRoaster:
    monkeypatch.setattr(machine, "WRITE_INTERVAL_SECONDS", 0.02)
    return fake_roaster.install(monkeypatch, interval=0.02)


@pytest.fixture
async def bridge(roaster: FakeRoaster) -> AsyncIterator[Bridge]:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    bridge = Bridge(port=port)
    bridge.ws_server.host = "127.0.0.1"
    task = asyncio.create_task(bridge.run())
    await asyncio.wait_for(roaster.connected.wait(), 2)
    await eventually(lambda: bridge.status().has_reading)
    bridge.task = task  # type: ignore[attr-defined]
    yield bridge
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


async def eventually(condition: Callable[[], bool]) -> None:
    for _ in range(200):
        if condition():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("condition never became true")
