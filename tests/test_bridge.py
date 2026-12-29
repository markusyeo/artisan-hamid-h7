import asyncio
import json
import socket
from collections.abc import AsyncIterator, Callable

import pytest
from websockets.asyncio.client import connect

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


async def stop(bridge: Bridge) -> None:
    task = bridge.task  # type: ignore[attr-defined]
    task.cancel()
    await asyncio.wait({task}, timeout=5)
    assert task.done()


async def test_stopping_turns_pid_and_heater_off_but_not_the_fan(
    bridge: Bridge, roaster: FakeRoaster
) -> None:
    async with connect(f"ws://127.0.0.1:{bridge.port}/WebSocket") as artisan:
        await artisan.send(json.dumps({"command": "pidOn", "id": 1}))
        await eventually(lambda: roaster.pid)
        await artisan.send(json.dumps({"command": "setPID", "value": 180, "id": 2}))
        await eventually(lambda: bridge.status().heater > 0)
        await stop(bridge)
    assert (roaster.pid, roaster.heater, roaster.fan) == (False, 0, 50)
    assert bridge.heater_left_on is False


async def test_stopping_an_idle_roaster_sends_nothing(bridge: Bridge, roaster: FakeRoaster) -> None:
    await stop(bridge)
    assert roaster.received == []


async def test_heat_zero_holds_while_artisan_keeps_sending_pid_targets(
    bridge: Bridge, roaster: FakeRoaster
) -> None:
    handler = bridge.ws_server.command_handler
    assert handler is not None
    await handler.process_command("pidOn")
    await eventually(lambda: roaster.pid)
    await handler.process_command("setPID", 180)
    await eventually(lambda: roaster.heater > 0)

    await handler.process_command("setHeater", 0)
    for _ in range(10):
        await handler.process_command("setPID", 180)
        await asyncio.sleep(0.03)
    assert "PID,SV,180" in roaster.received[roaster.received.index("OT1,0") :]
    assert roaster.heater == 0


async def test_says_so_when_the_heater_cannot_be_turned_off(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    roaster.heater = 60
    await eventually(lambda: bridge.status().heater == 60)
    monkeypatch.setattr("src.ble_client.HEATER_OFF_CONFIRM_SECONDS", 0.05)
    monkeypatch.setattr(roaster, "receive", lambda command: None)
    await stop(bridge)
    assert bridge.heater_left_on is True


async def test_says_so_when_bluetooth_dropped_with_the_heater_on(
    bridge: Bridge, roaster: FakeRoaster
) -> None:
    roaster.heater = 60
    await eventually(lambda: bridge.status().heater == 60)
    bridge.ble_client.connection_event.set()
    await eventually(lambda: not bridge.status().roaster_connected)
    assert "heater was at 60%" in (bridge.status().problem or "")
    await stop(bridge)
    assert bridge.heater_left_on is True
    assert roaster.received == []
