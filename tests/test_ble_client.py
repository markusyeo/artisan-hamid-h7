import asyncio
from types import SimpleNamespace
from typing import Any, ClassVar

import pytest
from bleak.exc import BleakError

from src import ble_client
from src.ble_client import BLEClient, explain_ble_error
from src.machine import Machine


class FakeBleakClient:
    """Stand-in for a connected roaster that never sends telemetry."""

    instances: ClassVar[list["FakeBleakClient"]] = []

    connected: ClassVar[asyncio.Event]

    def __init__(self, device: Any, disconnected_callback: Any) -> None:
        self.is_connected = False
        self.disconnected_callback = disconnected_callback
        self.services = [
            SimpleNamespace(
                characteristics=[
                    SimpleNamespace(uuid="notify", properties=["notify"]),
                    SimpleNamespace(uuid="write", properties=["write"]),
                ]
            )
        ]
        FakeBleakClient.instances.append(self)

    async def __aenter__(self) -> "FakeBleakClient":
        self.is_connected = True
        return self

    async def __aexit__(self, *_: Any) -> None:
        self.is_connected = False
        self.disconnected_callback(self)

    async def start_notify(self, *_: Any) -> None:
        self.connected.set()


async def test_one_cancel_stops_a_connected_client(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ctrl+C cancels once. Swallowing it left the bridge running and reconnecting."""

    async def discover(timeout: float) -> list[Any]:
        return [SimpleNamespace(name="MATCHBOX_TEST", address="AA")]

    FakeBleakClient.instances = []
    FakeBleakClient.connected = asyncio.Event()
    monkeypatch.setattr(ble_client, "BleakScanner", SimpleNamespace(discover=discover))
    monkeypatch.setattr(ble_client, "BleakClient", FakeBleakClient)

    client = BLEClient(Machine())
    task = asyncio.create_task(client.run())
    await FakeBleakClient.connected.wait()
    assert client.status == "Connected"

    task.cancel()
    done, _ = await asyncio.wait({task}, timeout=2)
    assert done, "run() kept going after being cancelled"
    assert task.cancelled()
    assert [c.is_connected for c in FakeBleakClient.instances] == [False]


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (BleakError("BLE is not authorized - check macOS privacy settings"), "Privacy & Security"),
        (BleakError("Bluetooth device is turned off"), "off or not ready"),
        (asyncio.TimeoutError(), "did not answer in time"),
        (BleakError("failed to connect"), "Bluetooth error: failed to connect"),
    ],
)
def test_ble_errors_explain_what_to_do(error: Exception, expected: str) -> None:
    assert expected in explain_ble_error(error)
