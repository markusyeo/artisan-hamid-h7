import asyncio
import logging
import sys
import time
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from bleak import BleakClient, BleakScanner
from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError

from src.machine import Machine

logger = logging.getLogger(__name__)

BLEStatus = Literal["Disconnected", "Connected", "Connecting"]

SCAN_TIMEOUT_SECONDS = 5.0
RESCAN_DELAY_SECONDS = 10.0
MAX_RECONNECTION_ATTEMPTS = 5
BASE_RECONNECTION_DELAY_SECONDS = 5.0
HEARTBEAT_CHECK_INTERVAL_SECONDS = 15.0
HEARTBEAT_IDLE_THRESHOLD_SECONDS = 20.0
# The roaster streams telemetry about once per second. A long silence means the
# link is dead even if the OS still reports the client as connected.
TELEMETRY_STALE_SECONDS = 30.0
HEATER_OFF_ATTEMPTS = 2
HEATER_OFF_CONFIRM_SECONDS = 4.0
# What to do when the bridge can't turn the heater off. Don't suggest the roaster's
# knobs: its firmware ignores them while PID is on, and PID stays on when Bluetooth drops.
SWITCH_OFF = "Switch the roaster off at its power switch. This also stops the fan."


def explain_ble_error(error: Exception) -> str:
    """Turn a Bluetooth failure into a message that says what to do about it."""
    text = str(error)
    if "not authorized" in text:
        packaged = getattr(sys, "frozen", False)
        app = "this app" if packaged else "the app this bridge was started from"
        return (
            f"macOS is blocking Bluetooth for {app}. Allow it in System Settings > Privacy &"
            f" Security > Bluetooth, then quit and reopen {'it' if packaged else 'that app'}."
        )
    if "turned off" in text:
        # bleak also reports this when macOS takes over a second to start
        # Bluetooth, for example while its permission prompt is on screen.
        return "Bluetooth is off or not ready yet. Turn it on if it is off."
    if isinstance(error, asyncio.TimeoutError):
        return "The roaster did not answer in time."
    return f"Bluetooth error: {text or type(error).__name__}"


class BLEClient:
    """Manage Bluetooth Low Energy connectivity and message routing for the roaster."""

    def __init__(self, machine: Machine, device_name_prefix: str = "MATCHBOX") -> None:
        self.device_name_prefix = device_name_prefix
        self.machine = machine
        self.client: BleakClient | None = None
        self.notification_callback: Callable[[], Awaitable[None]] | None = None
        self.connected_callback: Callable[[], None] | None = None
        self.reconnection_attempts = 0
        self.connection_event = asyncio.Event()
        self._heartbeat_task: asyncio.Task[None] | None = None
        # Why there is no connection, in words for the person at the roaster.
        self.problem: str | None = None
        # Whether the connection dropped by itself and is not back yet.
        self.lost_connection = False

    @property
    def status(self) -> BLEStatus:
        if self.client is None:
            return "Disconnected"
        elif self.client.is_connected:
            return "Connected"
        else:
            return "Connecting"

    def set_notification_callback(self, callback: Callable[[], Awaitable[None]]) -> None:
        self.notification_callback = callback

    async def notification_handler(self, sender: BleakGATTCharacteristic, data: bytearray) -> None:
        try:
            if self.machine.decode_message(data):
                self.reconnection_attempts = 0
                if self.notification_callback:
                    try:
                        await self.notification_callback()
                    except Exception as callback_e:
                        logger.error(f"Error in notification callback: {callback_e}")
        except Exception as e:
            logger.error(f"Error in notification handler: {e}")

    async def run(self) -> None:
        """Find the roaster and stay connected to it until cancelled, which disconnects."""
        self.reconnection_attempts = 0
        searching = False
        while True:
            if self.reconnection_attempts >= MAX_RECONNECTION_ATTEMPTS:
                logger.warning(
                    f"Maximum reconnection attempts ({MAX_RECONNECTION_ATTEMPTS}) reached."
                    " Waiting longer before retrying..."
                )
                await asyncio.sleep(60)
                self.reconnection_attempts = 0

            target_device: BLEDevice | None = None
            try:
                if not searching:
                    logger.info(f"Looking for the roaster ({self.device_name_prefix}*)...")
                devices = await BleakScanner.discover(timeout=SCAN_TIMEOUT_SECONDS)
                for device in devices:
                    if device.name and device.name.startswith(self.device_name_prefix):
                        logger.debug(f"Found matching device: {device.name} ({device.address})")
                        target_device = device
                        break

                if not target_device:
                    if not searching:
                        self.problem = (
                            f"Roaster not found (no '{self.device_name_prefix}*' device). Check"
                            " that it is on and in range, and that nothing else is connected to"
                            " it: another copy of this bridge, Artisan over Bluetooth, or a"
                            f" phone. Checking again every {RESCAN_DELAY_SECONDS:.0f} seconds."
                        )
                        logger.warning(self.problem)
                    searching = True
                    await asyncio.sleep(RESCAN_DELAY_SECONDS)
                    continue
                searching = False

                logger.debug(
                    f"Attempting to connect to {target_device.name} ({target_device.address})"
                )

                def handle_disconnect(dropped: BleakClient) -> None:
                    if self.client is not dropped:
                        return  # An earlier connection that was slow to close.
                    self.connection_event.set()
                    self.reconnection_attempts += 1
                    if self._heartbeat_task and not self._heartbeat_task.done():
                        self._heartbeat_task.cancel()
                        self._heartbeat_task = None

                client: BleakClient | None = None
                try:
                    self.connection_event.clear()

                    async with BleakClient(
                        target_device,
                        disconnected_callback=handle_disconnect,
                    ) as client:
                        self.client = client
                        self.reconnection_attempts = 0

                        if not await self.machine.discover_characteristics(client):
                            logger.error("Failed to discover necessary characteristics")
                            self.connection_event.set()
                            continue

                        if not await self.machine.subscribe_to_notifications(
                            client, self.notification_handler
                        ):
                            logger.error("Failed to subscribe to notifications")
                            self.connection_event.set()
                            continue

                        self.machine.last_telemetry_time = time.time()
                        self._heartbeat_task = asyncio.create_task(self._send_heartbeat())
                        self.problem = None
                        self.lost_connection = False
                        logger.info(f"Connected to {target_device.name}.")
                        if self.connected_callback:
                            self.connected_callback()
                        await self.connection_event.wait()
                        self.lost_connection = True
                        self.problem = "Lost the connection to the roaster. Reconnecting..."
                        if self.heater_value > 0:
                            self.problem += (
                                f" The heater was at {self.heater_value}% and stays there."
                                f" {SWITCH_OFF}"
                            )
                        logger.warning(self.problem)

                except (BleakError, asyncio.TimeoutError) as e:
                    self.problem = explain_ble_error(e)
                    logger.error(self.problem)
                    self.reconnection_attempts += 1
                except Exception as e:
                    logger.error(f"Unexpected error during BLE interaction: {e}", exc_info=True)
                    self.reconnection_attempts += 1
                finally:
                    if self.client is client:
                        self.client = None
                    if self._heartbeat_task and not self._heartbeat_task.done():
                        self._heartbeat_task.cancel()
                        self._heartbeat_task = None

            except BleakError as e:
                self.problem = explain_ble_error(e)
                logger.error(self.problem)
                self.reconnection_attempts += 1
            except Exception as e:
                self.problem = f"Bluetooth is not available: {e}"
                logger.error(self.problem)
                self.reconnection_attempts += 1

            backoff_delay = min(
                60.0,
                BASE_RECONNECTION_DELAY_SECONDS * (1.5 ** min(self.reconnection_attempts, 10)),
            )
            await asyncio.sleep(backoff_delay)

    def forget_connection(self) -> None:
        """Start clean after run() was cancelled, even if Bluetooth is still closing it."""
        self.client = None
        self.problem = None
        self.lost_connection = False

    async def stop(self) -> None:
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            self._heartbeat_task = None

        if self.client is not None and self.client.is_connected:
            try:
                await self.client.disconnect()
                logger.info("Disconnected from BLE device.")
            except Exception as e:
                logger.error(f"Error during disconnection: {e}")
        else:
            logger.debug("No active BLE client to disconnect.")

    async def _send_heartbeat(self) -> None:
        try:
            while self.client is not None and self.client.is_connected:
                await asyncio.sleep(HEARTBEAT_CHECK_INTERVAL_SECONDS)

                telemetry_silence = time.time() - self.machine.last_telemetry_time
                if telemetry_silence > TELEMETRY_STALE_SECONDS:
                    logger.warning(f"No telemetry for {telemetry_silence:.0f}s; forcing reconnect.")
                    self.connection_event.set()
                    return

                idle_time = time.time() - self.machine.last_command_time
                if (
                    idle_time > HEARTBEAT_IDLE_THRESHOLD_SECONDS
                    # Without a recent reading the fan value is a guess, 0 at
                    # first, and sending it could stop the fan on a hot roaster.
                    and self.machine.has_fresh_reading
                    and self.client is not None
                    and self.client.is_connected
                ):
                    # Re-sending the current fan value is a write the roaster
                    # treats as a no-op, which is enough to keep the link alive.
                    logger.debug("Sending heartbeat to keep connection alive")
                    await self.machine.set_fan(self.client, self.machine.get_fan_value())
        except asyncio.CancelledError:
            logger.debug("Heartbeat task cancelled")
        except Exception as e:
            logger.error(f"Error in heartbeat: {e}")
            self.connection_event.set()

    async def execute_command(self, command_name: str, *args: Any, **kwargs: Any) -> bool:
        """Execute a machine method by name using the active client."""
        if not (self.client is not None and self.client.is_connected):
            logger.debug("Not connected to BLE device")
            return False

        try:
            method = getattr(self.machine, command_name)
            if asyncio.iscoroutinefunction(method):
                return await method(self.client, *args, **kwargs)
            return method(*args, **kwargs)
        except AttributeError:
            logger.error(f"Unknown command: {command_name}")
            return False
        except Exception as e:
            logger.error(f"Error executing command {command_name}: {e}")
            return False

    async def turn_heater_off(self) -> bool:
        """Turn the heater off and wait for the roaster to report it. The fan keeps running."""
        for _ in range(HEATER_OFF_ATTEMPTS):
            client = self.client
            if client is None or not client.is_connected:
                return False
            if not await self.machine.heater_off(client):
                continue
            sent_at = time.time()
            while client.is_connected and time.time() - sent_at < HEATER_OFF_CONFIRM_SECONDS:
                if self.machine.last_reading_time > sent_at and self.heater_value == 0:
                    return True
                await asyncio.sleep(0.1)
        return False

    @property
    def has_fresh_reading(self) -> bool:
        return self.status == "Connected" and self.machine.has_fresh_reading

    @property
    def last_reading_time(self) -> float:
        return self.machine.last_reading_time

    @property
    def heater_may_be_on(self) -> bool:
        return self.machine.heater_may_be_on

    @property
    def pid_on_sent(self) -> bool | None:
        return self.machine.pid_on_sent

    @property
    def bean_temperature(self) -> float:
        return self.machine.get_bean_temperature()

    @property
    def environment_temperature(self) -> float:
        return self.machine.get_environment_temperature()

    @property
    def heater_value(self) -> int:
        return self.machine.get_heater_value()

    @property
    def fan_value(self) -> int:
        return self.machine.get_fan_value()
