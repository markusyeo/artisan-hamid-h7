import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from math import floor, inf

from bleak import BleakClient
from bleak.backends.characteristic import BleakGATTCharacteristic

logger = logging.getLogger(__name__)

# The roaster cannot absorb back-to-back BLE writes. Pacing is derived from the
# timestamp of the previous write rather than a sleep held across the lock, so a
# command cancelled mid-flight can never let its successor fire early.
WRITE_INTERVAL_SECONDS = 1.0

# The roaster reports about once per second. Older readings no longer describe it.
FRESH_TELEMETRY_SECONDS = 5.0

# A reading that arrives sooner than this after a command may not include its effect.
COMMAND_EFFECT_SECONDS = 0.5

# Outside this range a probe is broken or unplugged. The firmware reports an open
# probe as roughly 4000 and a shorted one as roughly -260, without flagging either.
PLAUSIBLE_CELSIUS = (-30.0, 400.0)


class SerialCommands:
    """Serial command string templates for machine communication."""

    FAN_DOWN = "IO3,down"
    FAN_UP = "IO3,up"
    FIRE_DOWN = "OT1,down"
    FIRE_UP = "OT1,up"
    PID_ON = "PID,on"
    PID_OFF = "PID,off"
    FAN_VAL = "IO3,{n}"
    HEATER_VAL = "OT1,{n}"
    PID_VAL = "PID,SV,{n}"


class Machine:
    """Manage hardware state and characteristic communication for the roaster."""

    def __init__(self) -> None:
        self.notify_characteristic_uuid: str | None = None
        self.write_characteristic_uuid: str | None = None
        self.bean_temperature: float = 0.0
        self.environment_temperature: float = 0.0
        self.heater_value: int = 0
        self.fan_value: int = 0
        self.last_command_time: float = 0.0
        self.last_telemetry_time: float = 0.0
        self.last_reading_time: float = 0.0
        self.last_heat_time: float = -inf
        # The roaster does not report whether PID is on, so this only knows what
        # this bridge sent. None means nothing has been sent yet.
        self.pid_on_sent: bool | None = None
        self.command_lock = asyncio.Lock()

    async def discover_characteristics(self, client: BleakClient) -> bool:
        for service in client.services:
            for char in service.characteristics:
                if "notify" in char.properties and not self.notify_characteristic_uuid:
                    self.notify_characteristic_uuid = char.uuid
                if "write" in char.properties and not self.write_characteristic_uuid:
                    self.write_characteristic_uuid = char.uuid
        return (
            self.notify_characteristic_uuid is not None
            and self.write_characteristic_uuid is not None
        )

    async def subscribe_to_notifications(
        self,
        client: BleakClient,
        callback: Callable[[BleakGATTCharacteristic, bytearray], Awaitable[None]],
    ) -> bool:
        if not self.notify_characteristic_uuid:
            logger.error("No notification characteristic discovered.")
            return False
        await client.start_notify(self.notify_characteristic_uuid, callback)
        return True

    async def unsubscribe_from_notifications(self, client: BleakClient) -> bool:
        if client.is_connected and self.notify_characteristic_uuid:
            try:
                await client.stop_notify(self.notify_characteristic_uuid)
                return True
            except Exception as e:
                logger.error(f"Error stopping notifications: {e}")
                return False
        return False

    @property
    def has_fresh_reading(self) -> bool:
        return time.time() - self.last_reading_time < FRESH_TELEMETRY_SECONDS

    @property
    def heater_may_be_on(self) -> bool:
        """Whether the roaster could be heating.

        A reading of 0 proves nothing if it is older than the last heat command,
        and PID can turn the heater on at any moment.
        """
        return (
            self.heater_value > 0
            or bool(self.pid_on_sent)
            or self.last_reading_time < self.last_heat_time + COMMAND_EFFECT_SECONDS
        )

    def decode_message(self, data: bytes | bytearray) -> bool:
        """Decode incoming telemetry notification data into machine state fields."""
        try:
            data_str = data.decode("utf-8").strip().replace("\x00", "").strip()
            if data_str[-1:] not in (";", "]"):
                # A Bluetooth link with a small packet size cuts the end off, which
                # would turn a fan value of 75 into 7.
                raise ValueError("incomplete reading")
            parsed_data = data_str[1:-1]
            environment_temp_str, bean_temp_str, heater_value_str, fan_value_str = (
                parsed_data.split(",")
            )
            self.bean_temperature = float(bean_temp_str)
            self.environment_temperature = float(environment_temp_str)
            self.heater_value = int(heater_value_str)
            self.fan_value = int(fan_value_str)
            self.last_telemetry_time = self.last_reading_time = time.time()
            return True
        except Exception as e:
            logger.error(f"Error decoding message: {e}, Data: {data!r}")
            return False

    async def send_command(self, client: BleakClient, command: str, *, heats: bool = False) -> bool:
        if not self.write_characteristic_uuid:
            logger.error("No write characteristic discovered.")
            return False
        async with self.command_lock:
            try:
                wait = self.last_command_time + WRITE_INTERVAL_SECONDS - time.time()
                if wait > 0:
                    await asyncio.sleep(wait)

                command_bytes = bytearray((command + "\n").encode("ascii"))
                if not client.is_connected:
                    logger.error("Cannot send command: BLE client is disconnected")
                    return False
                # Stamped before the write because a write cancelled mid-flight may still
                # have reached the device, so the next one must wait either way.
                self.last_command_time = time.time()
                if heats:
                    self.last_heat_time = self.last_command_time
                await client.write_gatt_char(
                    self.write_characteristic_uuid, command_bytes, response=True
                )
                return True
            except Exception as e:
                logger.error(f"Error sending command: {e}")
                if client.is_connected:
                    await asyncio.sleep(2.0)
                return False

    async def set_fan(self, client: BleakClient, value: int) -> bool:
        if not (0 <= value <= 100):
            return False
        return await self.send_command(client, SerialCommands.FAN_VAL.format(n=value))

    async def fan_up(self, client: BleakClient) -> bool:
        return await self.send_command(client, SerialCommands.FAN_UP)

    async def fan_down(self, client: BleakClient) -> bool:
        return await self.send_command(client, SerialCommands.FAN_DOWN)

    async def set_heater(self, client: BleakClient, value: int) -> bool:
        if not (0 <= value <= 100):
            return False
        return await self.send_command(
            client, SerialCommands.HEATER_VAL.format(n=value), heats=value > 0
        )

    async def heater_up(self, client: BleakClient) -> bool:
        return await self.send_command(client, SerialCommands.FIRE_UP, heats=True)

    async def heater_down(self, client: BleakClient) -> bool:
        return await self.send_command(client, SerialCommands.FIRE_DOWN)

    async def set_pid(self, client: BleakClient, value: float) -> bool:
        if value <= 0:
            return False
        return await self.send_command(client, SerialCommands.PID_VAL.format(n=floor(value)))

    async def pid_on(self, client: BleakClient) -> bool:
        # Recorded before the write because a write that reports failure may still
        # have reached the roaster, and assuming PID is on is the cautious side.
        self.pid_on_sent = True
        return await self.send_command(client, SerialCommands.PID_ON)

    async def pid_off(self, client: BleakClient) -> bool:
        sent = await self.send_command(client, SerialCommands.PID_OFF)
        if sent:
            self.pid_on_sent = False
        return sent

    async def heater_off(self, client: BleakClient) -> bool:
        """Turn PID off, then set the heater to 0.

        While PID is on, the next PID target overwrites a heater value of 0, and
        Artisan sends a new target every second.
        """
        pid_is_off = await self.pid_off(client)
        return await self.set_heater(client, 0) and pid_is_off

    def get_bean_temperature(self) -> float:
        return self.bean_temperature

    def get_environment_temperature(self) -> float:
        return self.environment_temperature

    def get_heater_value(self) -> int:
        return self.heater_value

    def get_fan_value(self) -> int:
        return self.fan_value
