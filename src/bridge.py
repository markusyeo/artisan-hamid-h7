import asyncio
import errno
import logging
from dataclasses import dataclass

from src.ble_client import BLEClient
from src.machine import Machine
from src.websocket_server import WebSocketServer

logger = logging.getLogger(__name__)

DEVICE_NAME_PREFIX = "MATCHBOX"
DEFAULT_PORT = 8080
HEATER_OFF_LIMIT_SECONDS = 15.0


class PortInUseError(Exception):
    """Another program already has the port that Artisan connects to."""


@dataclass(frozen=True)
class Status:
    """What a person at the roaster needs to know, at one moment."""

    roaster_connected: bool
    artisan_connected: bool
    has_reading: bool
    bean_temperature: float
    environment_temperature: float
    heater: int
    heater_may_be_on: bool
    fan: int
    problem: str | None


class Bridge:
    """Connect the roaster to Artisan until stopped, then leave the heater off."""

    def __init__(self, port: int = DEFAULT_PORT) -> None:
        self.port = port
        self.ble_client = BLEClient(Machine(), device_name_prefix=DEVICE_NAME_PREFIX)
        self.ws_server = WebSocketServer(port=port)
        self.ws_server.set_ble_client(self.ble_client)
        # Set when stopping, if the heater was on and would not turn off.
        self.heater_left_on = False

    def status(self) -> Status:
        """Describe the current state. Only reads values, so any thread may call it."""
        ble = self.ble_client
        return Status(
            roaster_connected=ble.status == "Connected",
            artisan_connected=bool(self.ws_server.connected_clients),
            has_reading=ble.has_fresh_reading,
            bean_temperature=ble.bean_temperature,
            environment_temperature=ble.environment_temperature,
            heater=ble.heater_value,
            heater_may_be_on=ble.heater_may_be_on,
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

        # A separate task, so that stopping the bridge does not drop the Bluetooth
        # connection before the heater is off.
        ble_task = asyncio.create_task(self.ble_client.run())
        try:
            await asyncio.shield(ble_task)
        finally:
            logger.info("Stopping the bridge.")
            # Artisan must not turn the heater back on after this.
            await self.ws_server.refuse_commands()
            await self.leave_heater_off()
            ble_task.cancel()
            await asyncio.gather(ble_task, self.ws_server.stop(), return_exceptions=True)

    async def leave_heater_off(self) -> None:
        ble = self.ble_client
        if not ble.heater_may_be_on:
            return
        logger.info("Turning the heater off...")
        try:
            is_off = await asyncio.wait_for(ble.turn_heater_off(), HEATER_OFF_LIMIT_SECONDS)
        except asyncio.TimeoutError:
            is_off = False
        if is_off:
            logger.info("The heater is off. The fan keeps running.")
        elif ble.heater_may_be_on:
            self.heater_left_on = True
            logger.error(
                "The heater may still be on, and could not be turned off from here. Its last"
                f" reading was {ble.heater_value}%. Turn it off at the roaster now."
            )
