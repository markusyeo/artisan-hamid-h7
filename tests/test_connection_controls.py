"""Start, Stop and Reconnect, with a roaster and links that misbehave."""

import asyncio
import json
from typing import Any

import pytest
from websockets.asyncio.client import ClientConnection, connect

from src import ble_client
from src.bridge import Bridge
from tests.conftest import eventually
from tests.fake_roaster import FakeRoaster


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ble_client, "BASE_RECONNECTION_DELAY_SECONDS", 0.05)
    monkeypatch.setattr(ble_client, "HEATER_OFF_CONFIRM_SECONDS", 0.2)


async def reach(bridge: Bridge, state: str) -> None:
    await eventually(lambda: bridge.status().state == state)


async def follow_a_curve(bridge: Bridge, roaster: FakeRoaster) -> None:
    await bridge.commands.process_command("pidOn")
    await eventually(lambda: roaster.pid)
    await bridge.commands.process_command("setPID", 180)
    await eventually(lambda: bridge.status().heater > 0)


async def ask(artisan: ClientConnection, command: str, value: Any = None) -> dict[str, Any]:
    await artisan.send(json.dumps({"command": command, "value": value, "id": 7}))
    answer: dict[str, Any] = {}
    while answer.get("id") != 7:  # Readings arrive in between.
        answer = json.loads(await artisan.recv())
    return answer


async def test_artisan_carries_on_after_stop_and_start(
    bridge: Bridge, roaster: FakeRoaster
) -> None:
    async with connect(f"ws://127.0.0.1:{bridge.port}/WebSocket") as artisan:
        await follow_a_curve(bridge, roaster)
        bridge.request("stop")
        await reach(bridge, "stopped")
        assert (roaster.pid, roaster.heater, roaster.fan) == (False, 0, 50)
        assert [c.is_connected for c in roaster.connections] == [False]
        assert not bridge.status().heater_may_be_on
        assert (await ask(artisan, "getData"))["data"] == {}
        assert (await ask(artisan, "setHeater", 60))["status"] == "error"

        bridge.request("start")
        await eventually(lambda: bridge.status().has_reading)
        assert (await ask(artisan, "getData"))["data"]["heater"] == 0
        # Artisan still sends the targets of its curve every second.
        assert (await ask(artisan, "setPID", 180))["status"] == "error"
        assert (await ask(artisan, "setHeater", 40))["status"] == "accepted"
        await eventually(lambda: bridge.status().heater == 40)
        assert bridge.status().artisan_connected


async def test_stop_drops_a_heat_command_that_is_still_waiting(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("src.machine.WRITE_INTERVAL_SECONDS", 0.2)
    await bridge.commands.process_command("setFan", 60)
    await bridge.commands.process_command("setHeater", 80)
    await asyncio.sleep(0.05)
    bridge.request("stop")
    await reach(bridge, "stopped")
    await asyncio.sleep(0.3)
    assert "OT1,80" not in roaster.received
    assert roaster.heater == 0


async def test_stop_stays_connected_if_the_heater_does_not_turn_off(
    bridge: Bridge, roaster: FakeRoaster
) -> None:
    roaster.misses = {"PID,off", "OT1,0"}
    roaster.heater = 60
    await eventually(lambda: bridge.status().heater == 60)
    bridge.request("stop")
    await eventually(lambda: bridge.status().heater_off_failed)
    assert bridge.status().state == "connected"

    roaster.misses = set()
    await bridge.commands.process_command("setHeater", 0)
    await eventually(lambda: not bridge.status().heater_off_failed)
    bridge.request("stop")
    await reach(bridge, "stopped")


@pytest.mark.parametrize("command", ["PID,off", "OT1,0"])
async def test_stop_is_finished_after_the_link_drops_in_the_middle(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    monkeypatch.setattr(ble_client, "BASE_RECONNECTION_DELAY_SECONDS", 0.5)
    await follow_a_curve(bridge, roaster)
    roaster.misses = {"PID,off"} if command == "OT1,0" else set()
    roaster.drops_on = command
    bridge.request("stop")
    await eventually(lambda: bridge.status().heater_off_waiting)
    await reach(bridge, "lost")
    assert roaster.heater > 0
    assert bridge.status().heater_may_be_on

    roaster.misses = set()
    await reach(bridge, "stopped")
    assert (roaster.pid, roaster.heater) == (False, 0)
    assert not bridge.status().heater_may_be_on
    assert [c.is_connected for c in roaster.connections] == [False, False]


async def test_pressing_stop_again_gives_up_on_a_lost_roaster(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ble_client, "BASE_RECONNECTION_DELAY_SECONDS", 30)
    await follow_a_curve(bridge, roaster)
    roaster.drops_on = "PID,off"
    bridge.request("stop")
    await eventually(lambda: bridge.status().heater_off_waiting)
    bridge.request("stop")
    await reach(bridge, "stopped")
    # The warning stays, because nothing has turned the heater off.
    assert bridge.status().heater_may_be_on
    assert not bridge.status().heater_off_waiting
    assert roaster.pid

    # The next start does it, before Artisan can send another target.
    bridge.request("start")
    assert bridge.status().heater_off_waiting
    await eventually(lambda: len(roaster.connections) == 2)
    assert (await bridge.commands.process_command("setPID", 180))["status"] == "error"
    await reach(bridge, "connected")
    assert (roaster.pid, roaster.heater) == (False, 0)
    assert not bridge.status().heater_may_be_on
    assert (await bridge.commands.process_command("setHeater", 40))["status"] == "accepted"


async def test_reconnect_turns_the_heater_off_first(bridge: Bridge, roaster: FakeRoaster) -> None:
    await follow_a_curve(bridge, roaster)
    bridge.request("reconnect")
    await eventually(lambda: len(roaster.connections) == 2)
    assert not roaster.connections[0].is_connected
    assert (roaster.pid, roaster.heater) == (False, 0)
    await reach(bridge, "connected")
    assert (await bridge.commands.process_command("setHeater", 40))["status"] == "accepted"
    await eventually(lambda: roaster.heater == 40)


async def test_reconnect_leaves_an_idle_roaster_alone(bridge: Bridge, roaster: FakeRoaster) -> None:
    bridge.request("reconnect")
    await eventually(lambda: len(roaster.connections) == 2)
    await reach(bridge, "connected")
    assert roaster.received == []


async def test_reconnect_over_a_stuck_link_turns_the_heater_off_afterwards(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("src.bridge.HEATER_OFF_LIMIT_SECONDS", 0.2)
    await follow_a_curve(bridge, roaster)
    roaster.connections[0].stuck = True
    roaster.can_close.clear()
    bridge.request("reconnect")
    await eventually(lambda: bridge.status().heater_off_waiting)
    assert roaster.heater > 0
    assert (await bridge.commands.process_command("setHeater", 80))["status"] == "error"

    roaster.can_close.set()
    await eventually(lambda: not bridge.status().heater_off_waiting)
    await reach(bridge, "connected")
    assert (roaster.pid, roaster.heater) == (False, 0)
    assert (await bridge.commands.process_command("setHeater", 40))["status"] == "accepted"


async def test_reconnect_searches_right_away_and_leaves_the_heat_of_a_lost_roaster(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ble_client, "BASE_RECONNECTION_DELAY_SECONDS", 30)
    await follow_a_curve(bridge, roaster)
    received = len(roaster.received)
    roaster.connections[0].drop()
    await reach(bridge, "lost")
    bridge.request("reconnect")
    await reach(bridge, "connected")
    assert roaster.pid
    assert len(roaster.received) == received


async def test_a_connection_that_is_slow_to_close_does_not_break_the_next_one(
    bridge: Bridge, roaster: FakeRoaster, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("src.bridge.DISCONNECT_LIMIT_SECONDS", 0.1)
    roaster.can_close.clear()
    bridge.request("reconnect")
    await eventually(lambda: len(roaster.connections) == 2)
    await reach(bridge, "connected")
    roaster.can_close.set()
    await eventually(lambda: not roaster.connections[0].is_connected)
    await asyncio.sleep(0.1)
    assert bridge.status().state == "connected"
    assert len(roaster.connections) == 2


async def test_quitting_while_stopping_still_turns_the_heater_off(
    bridge: Bridge, roaster: FakeRoaster
) -> None:
    await follow_a_curve(bridge, roaster)
    bridge.request("stop")
    await reach(bridge, "stopping")
    task = bridge.task  # type: ignore[attr-defined]
    task.cancel()
    await asyncio.wait({task}, timeout=5)
    assert (roaster.pid, roaster.heater) == (False, 0)
    assert bridge.heater_left_on is False


async def test_quitting_after_stop_sends_nothing_more(bridge: Bridge, roaster: FakeRoaster) -> None:
    bridge.request("stop")
    await reach(bridge, "stopped")
    received = list(roaster.received)
    task = bridge.task  # type: ignore[attr-defined]
    task.cancel()
    await asyncio.wait({task}, timeout=5)
    assert task.done()
    assert roaster.received == received == ["PID,off", "OT1,0"]


async def test_buttons_pressed_out_of_turn_do_nothing(bridge: Bridge, roaster: FakeRoaster) -> None:
    bridge.request("start")
    bridge.request("stop")
    bridge.request("reconnect")
    await reach(bridge, "stopped")
    bridge.request("reconnect")
    bridge.request("stop")
    await asyncio.sleep(0.1)
    assert bridge.status().state == "stopped"
    assert len(roaster.connections) == 1
