import asyncio
import json
import socket
from collections.abc import AsyncIterator, Callable

import pytest
from websockets.asyncio.client import connect

from src import command_handler, machine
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


async def test_heater_stays_off_after_drop_with_an_old_artisan_settings_file(
    bridge: Bridge, roaster: FakeRoaster
) -> None:
    """Those files make Artisan send each new heater reading back as a command."""
    handler = bridge.ws_server.command_handler
    assert handler is not None
    await handler.process_command("pidOn")
    await eventually(lambda: roaster.pid)
    await handler.process_command("setPID", 180)
    await eventually(lambda: bridge.status().heater > 0)

    # DROP lands between Artisan reading the heater and sending that reading back.
    reading = (await handler.process_command("getData"))["data"]["heater"]
    await handler.process_command("pidOff")
    for _ in range(20):
        await handler.process_command("setHeater", reading)
        await asyncio.sleep(0.03)
        reading = (await handler.process_command("getData"))["data"]["heater"]
    assert (roaster.pid, roaster.heater) == (False, 0)


async def test_drop_works_when_the_roaster_misses_the_first_command(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(command_handler, "CONFIRMATION_TIMEOUT_SECONDS", 0.1)
    handler = bridge.ws_server.command_handler
    assert handler is not None
    await handler.process_command("pidOn")
    await eventually(lambda: roaster.pid)
    await handler.process_command("setPID", 180)
    await eventually(lambda: bridge.status().heater > 0)

    receive = roaster.receive
    missed: list[str] = []

    def miss_one(command: str) -> None:
        if command == "PID,off" and not missed:
            missed.append(command)
        else:
            receive(command)

    monkeypatch.setattr(roaster, "receive", miss_one)
    await handler.process_command("pidOff")
    await eventually(lambda: not roaster.pid)
    assert missed
    assert roaster.heater == 0


async def test_heat_with_too_little_air_is_turned_off(bridge: Bridge, roaster: FakeRoaster) -> None:
    """PID can be on without the bridge knowing, for example from before it connected."""
    roaster.pid, roaster.heater, roaster.fan = True, 50, 10
    await eventually(lambda: not roaster.pid)
    await eventually(lambda: roaster.heater == 0)


async def test_stopping_right_after_a_heat_command_still_turns_the_heater_off(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The last reading still says 0 at that moment."""
    monkeypatch.setattr("src.ble_client.HEATER_OFF_CONFIRM_SECONDS", 0.05)
    roaster.interval = 10
    await asyncio.sleep(0.05)
    handler = bridge.ws_server.command_handler
    assert handler is not None
    await handler.process_command("setHeater", 60)
    await eventually(lambda: roaster.heater == 60)
    assert bridge.status().heater == 0
    await stop(bridge)
    assert roaster.heater == 0


async def test_says_so_when_bluetooth_dropped_right_after_a_heat_command(
    bridge: Bridge, roaster: FakeRoaster
) -> None:
    roaster.interval = 10
    await asyncio.sleep(0.05)
    handler = bridge.ws_server.command_handler
    assert handler is not None
    await handler.process_command("setHeater", 60)
    await eventually(lambda: roaster.heater == 60)
    bridge.ble_client.connection_event.set()
    await eventually(lambda: not bridge.status().roaster_connected)
    await stop(bridge)
    assert bridge.heater_left_on is True


async def test_no_warning_when_the_roaster_is_switched_off_after_a_roast(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(machine, "COMMAND_EFFECT_SECONDS", 0.05)
    handler = bridge.ws_server.command_handler
    assert handler is not None
    await handler.process_command("pidOn")
    await handler.process_command("setHeater", 60)
    await eventually(lambda: bridge.status().heater == 60)
    await handler.process_command("pidOff")
    await eventually(lambda: not bridge.status().heater_may_be_on)
    bridge.ble_client.connection_event.set()
    await eventually(lambda: not bridge.status().roaster_connected)
    await stop(bridge)
    assert bridge.heater_left_on is False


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
