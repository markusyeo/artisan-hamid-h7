import asyncio
import logging
import time
from collections import deque
from collections.abc import Callable
from typing import Any

from src.ble_client import BLEClient
from src.machine import PLAUSIBLE_CELSIUS

logger = logging.getLogger(__name__)

# With PID on, the firmware appears to heat at any fan speed. With PID off, it
# cuts the heater below this fan speed by itself.
MIN_FAN_WITH_PID = 30
# Above any roast. Mostly catches Artisan running in Fahrenheit, which sends its
# background curve in Fahrenheit to a roaster that only understands Celsius.
MAX_PID_CELSIUS = 250

SIMPLE_COMMANDS: dict[str, str] = {
    "fanUp": "fan_up",
    "fanDown": "fan_down",
    "heaterUp": "heater_up",
    "heaterDown": "heater_down",
    "pidOn": "pid_on",
    "pidOff": "pid_off",
}

VALUE_COMMANDS: dict[str, tuple[str, Callable[[Any], float], Callable[[float], bool]]] = {
    "setFan": ("set_fan", int, lambda v: 0 <= v <= 100),
    "setHeater": ("set_heater", int, lambda v: 0 <= v <= 100),
    "setPID": ("set_pid", float, lambda v: 0 < v <= MAX_PID_CELSIUS),
}

# Telemetry echoes heater and fan values in use by the machine so
# these commands can be verified. The PID target is not echoed and
# directional step commands have no absolute target so neither is confirmable.
# The roaster can also miss a command without the Bluetooth write failing.
CONFIRMABLE_COMMANDS: dict[str, str] = {
    "setFan": "fan_value",
    "setHeater": "heater_value",
    "pidOff": "heater_value",  # Turning PID off also sets the heater to 0.
}

# Relative steps of any size. Artisan built-in step buttons use fixed
# increments. Each step resolves to an absolute set command so it
# flows through the confirmation pipeline.
STEP_COMMANDS: dict[str, str] = {
    "fanStep": "setFan",
    "heaterStep": "setHeater",
}
CONFIRMATION_TIMEOUT_SECONDS = 5.0
CONFIRMATION_POLL_SECONDS = 0.25
MAX_SEND_ATTEMPTS = 2

# Commands that could turn the heater back on behind a request to turn it off.
HEATING_COMMANDS = ("pidOn", "setPID", "setHeater", "heaterUp", "heaterDown")

# How many of the latest heater readings Artisan may still send back as commands.
RECENT_READINGS = 3

# Readings in a row with heat and too little air before the bridge steps in.
LOW_AIR_READINGS = 2


class CommandHandler:
    """Process incoming commands and coordinate execution with the BLE client."""

    def __init__(self, ble_client: BLEClient) -> None:
        self.ble_client = ble_client
        self._refusal: str | None = None
        self._pending_commands: dict[str, asyncio.Task[None]] = {}
        self._pending_targets: dict[str, tuple[str, int]] = {}
        # Whether the last request about the heater was to turn it off.
        self._heater_off_requested = False
        self._heater_readings_sent: deque[int] = deque(maxlen=RECENT_READINGS)
        self._low_air_readings = 0
        self._has_pid_target = False

    async def process_command(self, command: str, value: Any = None) -> dict[str, Any]:
        if command == "getData":
            return self._latest_reading()

        if self._refusal:
            return {"status": "error", "message": self._refusal}

        if self.ble_client.status != "Connected":
            return {
                "status": "error",
                "message": f"Cannot execute '{command}': BLE client is {self.ble_client.status}",
            }

        if command in VALUE_COMMANDS:
            if value is None:
                return {"status": "error", "message": f"Command '{command}' requires a value"}
            method_name, convert, is_valid = VALUE_COMMANDS[command]
            try:
                converted_value = convert(value)
            except (ValueError, TypeError, OverflowError) as e:
                return {
                    "status": "error",
                    "message": f"Invalid {command.removeprefix('set').lower()} value: {e}",
                }
            if not is_valid(converted_value):
                if command == "setPID" and self._has_pid_target and self.ble_client.pid_on_sent:
                    logger.warning(
                        "Artisan has no PID target, for example because the curve ended. The heater"
                        " stays as it is, now"
                        f" {self.ble_client.heater_value}%, until you change it or press DROP."
                    )
                    self._has_pid_target = False
                return {
                    "status": "error",
                    "message": f"Value {converted_value} out of range for '{command}'",
                }
            if refusal := self._refuse_low_fan(command, converted_value):
                return refusal
            # Artisan keeps sending targets after DROP and after Stop. If the roaster
            # missed the command to turn PID off, one of them would turn the heater on.
            if command == "setPID" and self.ble_client.pid_on_sent is False and not self._pid_on:
                return {"status": "error", "message": "PID is off"}
            if command == "setHeater" and (refusal := self._refuse_old_reading(converted_value)):
                return refusal
            if command == "setPID":
                self._has_pid_target = True
            if command == "setHeater" and converted_value == 0:
                self._schedule_heater_off()
            else:
                self._schedule(command, method_name, converted_value)
            return {"status": "accepted"}

        if command in STEP_COMMANDS:
            if value is None:
                return {"status": "error", "message": f"Command '{command}' requires a value"}
            try:
                delta = int(value)
            except (ValueError, TypeError, OverflowError) as e:
                return {"status": "error", "message": f"Invalid step value: {e}"}
            if delta == 0:
                return {"status": "error", "message": "Step value must be non-zero"}

            if not self.ble_client.has_fresh_reading:
                return {"status": "error", "message": "No recent reading to step from"}

            set_command = STEP_COMMANDS[command]
            method_name = VALUE_COMMANDS[set_command][0]
            # Base the step on the target of an in-flight set because telemetry lags
            # roughly one second. Rapid presses would otherwise step from the same
            # stale value. Falls back to the telemetry echo when idle.
            pending = self._pending_targets.get(set_command)
            base = (
                pending[1]
                if pending
                else getattr(self.ble_client, CONFIRMABLE_COMMANDS[set_command])
            )
            target = max(0, min(100, base + delta))
            if refusal := self._refuse_low_fan(set_command, target):
                return refusal
            if set_command == "setHeater" and target == 0:
                self._schedule_heater_off()
            else:
                self._schedule(set_command, method_name, target)
            return {"status": "accepted", "target": target}

        if command in SIMPLE_COMMANDS:
            if refusal := self._refuse_low_fan(command, None):
                return refusal
            if command == "pidOn":
                self._has_pid_target = False
            if command == "pidOff":  # The roaster also sets the heater to 0.
                self._cancel_waiting_heat()
                self._heater_off_requested = True
                self._schedule(command, "pid_off", expected=0)
            else:
                self._schedule(command, SIMPLE_COMMANDS[command])
            return {
                "status": "accepted",
                "message": f"Command {command} accepted for execution",
            }

        logger.warning(f"Unknown command received: {command}")
        return {"status": "error", "message": f"Unknown command: {command}"}

    def _latest_reading(self) -> dict[str, Any]:
        """Answer Artisan's request for data.

        Artisan keeps showing its previous values when a reply has no data field,
        and shows a missing value when the field is there but empty. An outage
        must look like one, because the heater may still be on.
        """
        if not self.ble_client.has_fresh_reading:
            return {"status": "error", "message": "No reading from the roaster", "data": {}}
        data: dict[str, Any] = {
            "heater": self.ble_client.heater_value,
            "fan": self.ble_client.fan_value,
        }
        self._heater_readings_sent.append(self.ble_client.heater_value)
        low, high = PLAUSIBLE_CELSIUS
        for name, celsius in (
            ("BT", self.ble_client.bean_temperature),
            ("ET", self.ble_client.environment_temperature),
        ):
            if low <= celsius <= high:
                data[name] = f"{celsius:.2f}"
        return {"status": "success", "data": data}

    def _refuse_low_fan(self, command: str, value: float | None) -> dict[str, Any] | None:
        """Refuse a command that would leave PID heating with too little air."""
        pending = self._pending_targets.get("setFan")
        fan = pending[1] if pending else self.ble_client.fan_value

        if command in ("pidOn", "setPID") and fan < MIN_FAN_WITH_PID:
            message = f"PID needs the fan at {MIN_FAN_WITH_PID}% or more. It is at {fan}%."
        elif self._pid_on and (
            (command == "setFan" and value is not None and value < MIN_FAN_WITH_PID)
            # The firmware's own step is 2, and its result is not known in advance.
            or (command == "fanDown" and fan - 2 < MIN_FAN_WITH_PID)
        ):
            message = f"The fan must stay at {MIN_FAN_WITH_PID}% or more while PID is on."
        else:
            return None
        if command != "setPID":  # Artisan repeats setPID every second.
            logger.warning(f"Refused {command}. {message}")
        return {"status": "error", "message": message}

    def check_airflow(self) -> None:
        """Turn the heater off if the roaster reports heat with too little air.

        Without PID, the firmware does this by itself. So PID is on here, even if
        the roaster missed a command to turn it off or something else turned it on.
        """
        if self.ble_client.heater_value == 0 or self.ble_client.fan_value >= MIN_FAN_WITH_PID:
            self._low_air_readings = 0
            return
        self._low_air_readings += 1
        if self._low_air_readings < LOW_AIR_READINGS or self._turning_heater_off or self._refusal:
            return
        logger.warning(
            f"The heater is at {self.ble_client.heater_value}% with the fan at only"
            f" {self.ble_client.fan_value}%, so the bridge is turning the heater and PID off."
        )
        self._schedule_heater_off()

    def _refuse_old_reading(self, value: float) -> dict[str, Any] | None:
        """Refuse to turn the heater back on because of a reading from before it was off.

        The Artisan settings files from before 30 December 2026 could make Artisan send each new heater
        reading back as a command. After a request to turn the heater off, that
        turned it on again, because the readings lag behind.
        """
        if value == 0 or not self._heater_off_requested or value not in self._heater_readings_sent:
            return None
        message = (
            f"Ignored heater {value}%, which Artisan seems to repeat from before the heater was"
            " turned off. Load the newest Hamid H7.aset in Artisan to stop this. If you pressed"
            " the button yourself, press it again in a few seconds."
        )
        logger.warning(message)
        return {"status": "error", "message": message}

    @property
    def _pid_on(self) -> bool:
        """Whether the bridge turned PID on, or is about to."""
        waiting = any(tid.startswith("pidOn_") for tid in self._pending_commands)
        return bool(self.ble_client.pid_on_sent) or waiting

    def _cancel_pending(self, command: str) -> None:
        stale = [tid for tid in self._pending_commands if tid.startswith(f"{command}_")]
        for tid in stale:
            self._pending_commands[tid].cancel()
            del self._pending_commands[tid]
        # A task cancelled before it started never clears its own target.
        self._pending_targets.pop(command, None)

    @property
    def _turning_heater_off(self) -> bool:
        pending = self._pending_targets.get("setHeater")
        return pending is not None and pending[1] == 0

    def _cancel_waiting_heat(self) -> None:
        for command in HEATING_COMMANDS:
            if command != "setHeater" or not self._turning_heater_off:
                self._cancel_pending(command)

    def _schedule_heater_off(self) -> None:
        self._cancel_waiting_heat()
        self._heater_off_requested = True
        self._schedule("setHeater", "heater_off", expected=0)

    def _schedule(
        self, command: str, method_name: str, *args: Any, expected: int | None = None
    ) -> None:
        """Schedule a BLE write command and supersede any pending write of the same type."""
        self._cancel_pending(command)
        if command in ("pidOn", "heaterUp") or (command == "setHeater" and expected is None):
            self._heater_off_requested = False
        if expected is None and command in CONFIRMABLE_COMMANDS:
            expected = int(args[0])

        task_id = f"{command}_{asyncio.get_running_loop().time()}"
        if expected is not None:
            self._pending_targets[command] = (task_id, expected)
        self._pending_commands[task_id] = asyncio.create_task(
            self._execute_command_async(task_id, command, method_name, args, expected)
        )

    async def _execute_command_async(
        self,
        task_id: str,
        command: str,
        method_name: str,
        args: tuple[Any, ...],
        expected: int | None,
    ) -> None:
        try:
            for attempt in range(1, MAX_SEND_ATTEMPTS + 1):
                success = await self.ble_client.execute_command(method_name, *args)
                if not success:
                    logger.warning(f"{command}: send attempt {attempt} failed")
                    continue

                if expected is None:
                    logger.debug(f"{command} sent (not confirmable via telemetry)")
                    return

                if await self._await_confirmation(CONFIRMABLE_COMMANDS[command], expected):
                    logger.debug(f"{command}={expected} confirmed by telemetry")
                    return
                if command == "pidOff" and not self._heater_off_requested:
                    return  # The heater has been turned on again since.
                logger.warning(
                    f"{command}={expected} not confirmed by telemetry (attempt {attempt})"
                )

            target = "" if expected is None or command == "pidOff" else f"={expected}"
            message = f"The roaster did not confirm {command}{target}."
            if expected == 0 and CONFIRMABLE_COMMANDS[command] == "heater_value":
                message += (
                    " If the heater does not read 0, switch the roaster off at its power switch."
                    " This also stops the fan."
                )
            else:
                message += " Check its screen."
                if command == "setHeater" and self.ble_client.fan_value < MIN_FAN_WITH_PID:
                    message += f" It does not heat while the fan is below {MIN_FAN_WITH_PID}%."
            logger.error(message)
        except Exception as e:
            logger.error(f"Error executing async command {method_name}: {e}")
        finally:
            self._pending_commands.pop(task_id, None)
            # Only the task that recorded the target may clear it. A superseded
            # task cleanup runs after its successor has already claimed the slot.
            pending = self._pending_targets.get(command)
            if pending and pending[0] == task_id:
                del self._pending_targets[command]

    async def _await_confirmation(self, telemetry_attr: str, expected: float) -> bool:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + CONFIRMATION_TIMEOUT_SECONDS
        sent_at = time.time()
        while loop.time() < deadline:
            # An older reading can hold the same value by chance.
            if (
                self.ble_client.last_reading_time > sent_at
                and getattr(self.ble_client, telemetry_attr) == expected
            ):
                return True
            await asyncio.sleep(CONFIRMATION_POLL_SECONDS)
        return False

    def refuse_commands(self, reason: str) -> None:
        """Drop waiting commands and refuse new ones. Readings keep flowing."""
        self._refusal = reason
        for task in self._pending_commands.values():
            task.cancel()
        self._pending_commands.clear()
        self._pending_targets.clear()

    def accept_commands(self) -> None:
        """Take commands again, but none that Artisan repeats from before the pause."""
        self._refusal = None
        self._heater_off_requested = True
