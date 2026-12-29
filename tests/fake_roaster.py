"""A simulated H7, for tests and for running the bridge without a roaster.

It follows what reading the firmware showed, which has not all been confirmed on a
real roaster: PID overwrites the heater on every target it receives and never goes
below 5%, and only manual mode cuts the heater when the fan is slow.

To run the window app against it:

    uv run python -m tests.fake_roaster
"""

import asyncio
from types import SimpleNamespace
from typing import Any, ClassVar

import pytest

from src import ble_client


class FakeRoaster:
    """The state of the simulated roaster, shared by every connection to it."""

    current: ClassVar["FakeRoaster"]

    def __init__(self, interval: float = 1.0) -> None:
        self.interval = interval
        self.heater = 0
        self.fan = 50
        self.pid = False
        self.bean = 25.0
        self.received: list[str] = []
        self.connected = asyncio.Event()

    def receive(self, command: str) -> None:
        self.received.append(command)
        name, *args = command.split(",")
        if name == "PID" and args[0] == "SV":
            if self.pid:
                self.heater = max(5, min(100, int(float(args[1]) - self.bean)))
        elif name == "PID":
            self.pid = args[0] == "on"
            if not self.pid:
                self.heater = 0
        elif name == "OT1":
            self.heater = int(args[0])
        elif name == "IO3":
            self.fan = int(args[0])
        if not self.pid and self.fan < 30:
            self.heater = 0

    def reading(self) -> bytearray:
        self.bean += self.heater * 0.02 - (self.bean - 25) * 0.01
        text = f"#{self.bean + 8:4.2f},{self.bean:4.2f},{self.heater},{self.fan};\n"
        return bytearray(text.encode().ljust(64, b"\0"))


class FakeBleakClient:
    def __init__(self, device: Any, disconnected_callback: Any) -> None:
        self.roaster = FakeRoaster.current
        self.is_connected = False
        self.disconnected_callback = disconnected_callback
        self._notifier: asyncio.Task[None] | None = None
        self.services = [
            SimpleNamespace(
                characteristics=[
                    SimpleNamespace(uuid="notify", properties=["notify"]),
                    SimpleNamespace(uuid="write", properties=["write"]),
                ]
            )
        ]

    async def __aenter__(self) -> "FakeBleakClient":
        self.is_connected = True
        return self

    async def __aexit__(self, *_: Any) -> None:
        self.is_connected = False
        if self._notifier:
            self._notifier.cancel()
        self.disconnected_callback(self)

    async def start_notify(self, _: Any, callback: Any) -> None:
        async def notify() -> None:
            while self.is_connected:
                await callback(None, self.roaster.reading())
                await asyncio.sleep(self.roaster.interval)

        self._notifier = asyncio.create_task(notify())
        self.roaster.connected.set()

    async def write_gatt_char(self, _: Any, data: bytearray, response: bool) -> None:
        assert self.is_connected, "wrote to the roaster after disconnecting"
        self.roaster.receive(data.decode().removesuffix("\n"))


def install(monkeypatch: pytest.MonkeyPatch, interval: float = 1.0) -> FakeRoaster:
    """Replace Bluetooth with a simulated roaster."""

    async def discover(timeout: float) -> list[Any]:
        return [SimpleNamespace(name="MATCHBOX_TEST", address="AA")]

    FakeRoaster.current = FakeRoaster(interval)
    monkeypatch.setattr(ble_client, "BleakScanner", SimpleNamespace(discover=discover))
    monkeypatch.setattr(ble_client, "BleakClient", FakeBleakClient)
    return FakeRoaster.current


if __name__ == "__main__":
    import app

    with pytest.MonkeyPatch.context() as patch:
        install(patch)
        app.main()
