import asyncio
import errno
import logging
from collections.abc import Coroutine
from dataclasses import dataclass
from typing import Any, Literal

from src.ble_client import BLEClient
from src.machine import Machine
from src.websocket_server import WebSocketServer

logger = logging.getLogger(__name__)

DEVICE_NAME_PREFIX = "MATCHBOX"
DEFAULT_PORT = 8080
HEATER_OFF_LIMIT_SECONDS = 15.0
DISCONNECT_LIMIT_SECONDS = 10.0

Action = Literal["start", "stop", "reconnect"]
State = Literal["searching", "connected", "lost", "stopping", "reconnecting", "stopped"]


class PortInUseError(Exception):
    """Another program already has the port that Artisan connects to."""


@dataclass(frozen=True)
class Status:
    """What a person at the roaster needs to know, at one moment."""

    state: State
    roaster_connected: bool
    artisan_connected: bool
    has_reading: bool
    bean_temperature: float
    environment_temperature: float
    heater: int
    heater_may_be_on: bool
    # The bridge still has to turn the heater off, once it reaches the roaster again.
    heater_off_waiting: bool
    # The roaster is connected, but did not confirm that the heater is off.
    heater_off_failed: bool
    fan: int
    problem: str | None


class Bridge:
    """Connect the roaster to Artisan until stopped, then leave the heater off.

    Artisan stays connected while the roaster is not. It gets no readings then, and
    carries on by itself when they come back.
    """

    def __init__(self, port: int = DEFAULT_PORT) -> None:
        self.port = port
        self.ble_client = BLEClient(Machine(), device_name_prefix=DEVICE_NAME_PREFIX)
        self.ws_server = WebSocketServer(port=port)
        self.commands = self.ws_server.set_ble_client(self.ble_client)
        self.ble_client.set_notification_callback(self._on_reading)
        self.ble_client.connected_callback = self._on_connected
        # Set when quitting, if the heater was on and would not turn off.
        self.heater_left_on = False

        self._stopped = False
        self._busy: Literal["stopping", "reconnecting"] | None = None
        # Set while the heater still has to be turned off after a lost connection.
        self._after_heater_off: Literal["stop", "carry on"] | None = None
        self._heater_off_failed = False
        self._action_task: asyncio.Task[None] | None = None
        self._roaster_task: asyncio.Task[None] | None = None
        self._closing_task: asyncio.Task[None] | None = None

    def status(self) -> Status:
        """Describe the current state. Only reads values, so any thread may call it."""
        ble = self.ble_client
        connected = ble.status == "Connected"
        state: State = "searching"
        if self._busy:
            state = self._busy
        elif self._stopped:
            state = "stopped"
        elif connected:
            state = "connected"
        elif ble.lost_connection:
            state = "lost"
        return Status(
            state=state,
            roaster_connected=connected,
            artisan_connected=bool(self.ws_server.connected_clients),
            has_reading=ble.has_fresh_reading,
            bean_temperature=ble.bean_temperature,
            environment_temperature=ble.environment_temperature,
            heater=ble.heater_value,
            heater_may_be_on=ble.heater_may_be_on,
            heater_off_waiting=self._after_heater_off is not None,
            heater_off_failed=self._heater_off_failed,
            fan=ble.fan_value,
            problem=ble.problem,
        )

    async def run(self) -> None:
        """Run until cancelled. Raises PortInUseError if the port is taken."""
        # Claim the port before touching Bluetooth, so a second copy of the bridge
        # stops here instead of competing with the first one for the roaster.
        try:
            await self.ws_server.start()
        except OSError as e:
            if e.errno != errno.EADDRINUSE:
                raise
            raise PortInUseError(
                f"Port {self.port} is already in use, most likely by another copy of this"
                " bridge. Stop that one, then start this one again."
            ) from e

        self._search()
        try:
            await asyncio.Event().wait()
        finally:
            logger.info("Stopping the bridge.")
            # Artisan must not turn the heater back on after this.
            self.commands.refuse_commands("The bridge is stopping")
            if self._action_task:
                self._action_task.cancel()
                await asyncio.wait({self._action_task})
            await self._leave_heater_off()
            await self._disconnect()
            await self.ws_server.stop()

    def request(self, action: Action) -> None:
        """Start, stop or reconnect the roaster. Ignored while an earlier request runs."""
        if self._action_task and not self._action_task.done():
            return
        if self._stopped:
            if action == "start":
                self._stopped = False
                if self.ble_client.heater_may_be_on:
                    # Stop gave up on a lost roaster, so this finishes its work.
                    self._after_heater_off = "carry on"
                else:
                    self.commands.accept_commands()
                self._search()
        elif action == "stop":
            self._begin(self._stop())
        elif action == "reconnect":
            self._begin(self._reconnect())

    def _begin(self, action: Coroutine[Any, Any, None]) -> None:
        self._action_task = asyncio.create_task(action)

    async def _stop(self) -> None:
        self._busy = "stopping"
        try:
            if self.ble_client.status == "Connected":
                await self._turn_heater_off_then("stop")
            else:
                await self._finish_stopping()
        finally:
            self._busy = None

    async def _reconnect(self) -> None:
        ble = self.ble_client
        self._busy = "reconnecting"
        try:
            # Nothing can change the heater between the two connections. If the old one
            # is stuck, the heater is turned off over the new one instead.
            if ble.status == "Connected" and ble.heater_may_be_on:
                logger.info("Turning the heater off before reconnecting...")
                self.commands.refuse_commands("The bridge is reconnecting to the roaster")
                self._heater_off_failed = False
                if await self._turn_heater_off():
                    self.commands.accept_commands()
                else:
                    logger.warning(
                        "The roaster did not confirm that the heater is off. The bridge turns it"
                        " off after reconnecting. Until then, turn it off at the roaster."
                    )
                    self._after_heater_off = "carry on"
            await self._disconnect()
            self._search()
        finally:
            self._busy = None

    def _on_connected(self) -> None:
        if self._after_heater_off:
            self._begin(self._finish_turning_heater_off(self._after_heater_off))

    async def _finish_turning_heater_off(self, then: Literal["stop", "carry on"]) -> None:
        self._busy = "stopping" if then == "stop" else "reconnecting"
        try:
            await self._turn_heater_off_then(then)
        finally:
            self._busy = None

    async def _turn_heater_off_then(self, then: Literal["stop", "carry on"]) -> None:
        logger.info("Turning the heater off...")
        self.commands.refuse_commands("The bridge is turning the heater off")
        self._heater_off_failed = False
        is_off = await self._turn_heater_off()
        if not is_off and self.ble_client.status != "Connected":
            logger.error(
                "The connection dropped before the roaster confirmed that the heater is off. Turn"
                " it off at the roaster. The bridge keeps looking for the roaster to turn it off."
            )
            self._after_heater_off = then
            return

        self._after_heater_off = None
        if is_off:
            logger.info("The heater is off. The fan keeps running.")
            if then == "stop":
                await self._finish_stopping()
                return
        else:
            # Staying connected keeps the readings and the buttons working.
            self._heater_off_failed = True
            logger.error(
                "The roaster did not confirm that the heater is off, so the bridge stays"
                " connected. Turn the heater off at the roaster."
            )
        self.commands.accept_commands()

    async def _finish_stopping(self) -> None:
        await self._disconnect()
        self.commands.refuse_commands("The bridge is stopped")
        self._after_heater_off = None
        self._heater_off_failed = False
        self._stopped = True
        logger.info("Stopped. Other programs can connect to the roaster now.")

    async def _on_reading(self) -> None:
        if not self.ble_client.heater_may_be_on:
            self._heater_off_failed = False
        await self.ws_server.on_temperature_update()

    def _search(self) -> None:
        self._roaster_task = asyncio.create_task(self.ble_client.run())

    async def _disconnect(self) -> None:
        """Drop the connection, or stop looking for the roaster."""
        if self._roaster_task:
            self._roaster_task.cancel()  # Only once: a second one would cut it short.
            self._closing_task, self._roaster_task = self._roaster_task, None
        if self._closing_task:
            _, pending = await asyncio.wait({self._closing_task}, timeout=DISCONNECT_LIMIT_SECONDS)
            if pending:
                logger.warning("Bluetooth is slow to close the connection to the roaster.")
        self.ble_client.forget_connection()

    async def _turn_heater_off(self) -> bool:
        try:
            return await asyncio.wait_for(
                self.ble_client.turn_heater_off(), HEATER_OFF_LIMIT_SECONDS
            )
        except asyncio.TimeoutError:
            return False

    async def _leave_heater_off(self) -> None:
        ble = self.ble_client
        if not ble.heater_may_be_on:
            return
        logger.info("Turning the heater off...")
        if await self._turn_heater_off():
            logger.info("The heater is off. The fan keeps running.")
        elif ble.heater_may_be_on:
            self.heater_left_on = True
            logger.error(
                "The heater may still be on, and could not be turned off from here. Its last"
                f" reading was {ble.heater_value}%. Turn it off at the roaster now."
            )
